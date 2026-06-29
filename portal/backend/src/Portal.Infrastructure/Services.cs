using System.Net.Http.Json;
using Azure;
using Azure.AI.FormRecognizer.DocumentAnalysis;
using Microsoft.EntityFrameworkCore;
using Microsoft.Extensions.Logging;
using Portal.Domain;

namespace Portal.Infrastructure;

public interface IPortalContractService
{
    Task<PortalContractResult> SubmitAndAnalyzeAsync(PortalContractUploadRequest request);
    Task<PortalContractResult?> GetAnalysisAsync(string contractId);
    Task<IReadOnlyCollection<PortalContractSummary>> ListContractsAsync();
}

public class PortalDbContext : DbContext
{
    public PortalDbContext(DbContextOptions<PortalDbContext> options)
        : base(options) { }

    public DbSet<PortalContractEntity> Contracts => Set<PortalContractEntity>();
    public DbSet<PortalRiskFindingEntity> RiskFindings => Set<PortalRiskFindingEntity>();

    protected override void OnModelCreating(ModelBuilder modelBuilder)
    {
        modelBuilder.Entity<PortalRiskFindingEntity>()
            .HasOne<PortalContractEntity>()
            .WithMany(c => c.Findings)
            .HasForeignKey(f => f.ContractId)
            .OnDelete(DeleteBehavior.Cascade);
    }
}

public class PortalContractService : IPortalContractService
{
    private readonly HttpClient _coreClient;
    private readonly PortalDbContext _db;
    private readonly ILogger<PortalContractService> _logger;
    private readonly DocumentAnalysisClient? _documentAnalysisClient;

    public PortalContractService(
        HttpClient coreClient,
        PortalDbContext db,
        ILogger<PortalContractService> logger,
        DocumentAnalysisClient? documentAnalysisClient = null)
    {
        _coreClient = coreClient;
        _db = db;
        _logger = logger;
        _documentAnalysisClient = documentAnalysisClient;
    }

    public async Task<PortalContractResult> SubmitAndAnalyzeAsync(
        PortalContractUploadRequest request)
    {
        var contractId = Guid.NewGuid().ToString();
        _logger.LogInformation("Starting analysis for contract {ContractId}, file {FileName}",
            contractId, request.FileName);

        string rawText;
        try
        {
            rawText = await DecodeDocumentAsync(request.Base64Content);
        }
        catch (Exception ex)
        {
            _logger.LogWarning(ex, "Document extraction failed for {ContractId}, falling back to raw text", contractId);
            rawText = System.Text.Encoding.UTF8.GetString(Convert.FromBase64String(request.Base64Content));
        }

        var portalResult = await TryCoreApiAnalysisAsync(contractId, request.FileName, rawText)
            ?? ContractAnalyzer.Analyze(contractId, request.FileName, rawText);

        var entity = new PortalContractEntity
        {
            ContractId = contractId,
            FileName = request.FileName,
            BusinessOwner = request.BusinessOwner,
            Department = request.Department,
            HighestRiskLevel = portalResult.OverallRisk,
            Status = portalResult.Status,
            Summary = portalResult.Summary,
            CreatedAt = portalResult.SubmittedAt,
            Findings = portalResult.Findings.Select(f => new PortalRiskFindingEntity
            {
                ContractId = contractId,
                ClauseReference = f.ClauseReference,
                Description = f.Description,
                Level = f.Level,
                Recommendation = f.Recommendation
            }).ToList()
        };

        portalResult.ContractId = contractId;

        _db.Contracts.Add(entity);
        await _db.SaveChangesAsync();
        _logger.LogInformation("Persisted contract {ContractId} with {FindingCount} findings",
            contractId, entity.Findings.Count);

        return portalResult;
    }

    public async Task<PortalContractResult?> GetAnalysisAsync(string contractId)
    {
        var entity = await _db.Contracts
            .Include(c => c.Findings)
            .FirstOrDefaultAsync(c => c.ContractId == contractId);

        if (entity is null)
        {
            _logger.LogWarning("Contract {ContractId} not found", contractId);
            return null;
        }

        return MapEntity(entity);
    }

    public async Task<IReadOnlyCollection<PortalContractSummary>> ListContractsAsync()
    {
        var entities = await _db.Contracts
            .Include(c => c.Findings)
            .OrderByDescending(c => c.CreatedAt)
            .ToListAsync();

        return entities.Select(e => new PortalContractSummary
        {
            ContractId = e.ContractId,
            FileName = e.FileName,
            BusinessOwner = e.BusinessOwner,
            Department = e.Department,
            Status = e.Status,
            OverallRisk = e.HighestRiskLevel,
            FindingsCount = e.Findings.Count,
            SubmittedAt = e.CreatedAt
        }).ToList();
    }

    private async Task<PortalContractResult?> TryCoreApiAnalysisAsync(
        string contractId, string fileName, string rawText)
    {
        var coreRequest = new
        {
            id = contractId,
            title = fileName,
            rawText,
            sourceSystem = "Portal"
        };

        try
        {
            var response = await _coreClient.PostAsJsonAsync("/contracts/analyze", coreRequest);
            response.EnsureSuccessStatusCode();
            var coreResult = await response.Content.ReadFromJsonAsync<CoreContractAnalysisResult>();
            if (coreResult is null) return null;

            _logger.LogInformation("Core API analysis succeeded for {ContractId}", contractId);
            return MapCoreResult(coreResult, fileName);
        }
        catch (Exception ex)
        {
            _logger.LogWarning(ex, "Core API unavailable for {ContractId}, using local analyzer", contractId);
            return null;
        }
    }

    private async Task<string> DecodeDocumentAsync(string base64Content)
    {
        if (_documentAnalysisClient is null)
        {
            return System.Text.Encoding.UTF8.GetString(Convert.FromBase64String(base64Content));
        }

        var bytes = Convert.FromBase64String(base64Content);
        using var stream = new MemoryStream(bytes);

        _logger.LogInformation("Sending document to Azure Document Intelligence");
        var operation = await _documentAnalysisClient.AnalyzeDocumentAsync(
            WaitUntil.Completed, "prebuilt-read", stream);

        var result = operation.Value;
        var text = string.Join("\n", result.Pages.SelectMany(p => p.Lines).Select(l => l.Content));
        _logger.LogInformation("Extracted {CharCount} characters from document", text.Length);
        return text;
    }

    private static PortalContractResult MapCoreResult(CoreContractAnalysisResult r, string fileName)
    {
        var findings = r.Findings.Select(f => new RiskFinding
        {
            ClauseReference = f.ClauseReference,
            Description = f.Description,
            Level = f.Level,
            Recommendation = f.Recommendation
        }).ToList();

        var overallRisk = findings
            .Select(f => f.Level)
            .DefaultIfEmpty("Low")
            .OrderByDescending(l => l switch
            {
                "Critical" => 4,
                "High" => 3,
                "Medium" => 2,
                _ => 1
            })
            .First();

        return new PortalContractResult
        {
            ContractId = r.ContractId,
            FileName = fileName,
            Status = "Analyzed",
            OverallRisk = overallRisk,
            SubmittedAt = DateTime.UtcNow,
            Summary = r.Summary,
            Findings = findings
        };
    }

    private static PortalContractResult MapEntity(PortalContractEntity entity) => new()
    {
        ContractId = entity.ContractId,
        FileName = entity.FileName,
        Status = entity.Status,
        OverallRisk = entity.HighestRiskLevel,
        SubmittedAt = entity.CreatedAt,
        Summary = entity.Summary,
        Findings = entity.Findings.Select(f => new RiskFinding
        {
            ClauseReference = f.ClauseReference,
            Description = f.Description,
            Level = f.Level,
            Recommendation = f.Recommendation
        }).ToList()
    };

    private class CoreContractAnalysisResult
    {
        public string ContractId { get; set; } = default!;
        public string Summary { get; set; } = default!;
        public List<CoreRiskFinding> Findings { get; set; } = new();
    }

    private class CoreRiskFinding
    {
        public string ClauseReference { get; set; } = default!;
        public string Description { get; set; } = default!;
        public string Level { get; set; } = default!;
        public string Recommendation { get; set; } = default!;
    }
}
