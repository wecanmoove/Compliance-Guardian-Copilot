using System.Text.Json.Serialization;

var builder = WebApplication.CreateBuilder(args);
builder.Services.AddEndpointsApiExplorer();
builder.Services.AddSwaggerGen();

var app = builder.Build();

if (app.Environment.IsDevelopment())
{
    app.UseSwagger();
    app.UseSwaggerUI();
}

app.MapGet("/health", () => Results.Ok(new { service = "ComplianceGuardian.Core", status = "healthy" }));

app.MapPost("/contracts/analyze", (CoreAnalyzeRequest request) =>
{
    var contractId = string.IsNullOrWhiteSpace(request.Id)
        ? Guid.NewGuid().ToString()
        : request.Id;

    var text = request.RawText ?? string.Empty;
    var findings = AnalyzeText(text);
    var overallRisk = findings
        .Select(f => f.Level)
        .OrderByDescending(RiskRank)
        .FirstOrDefault() ?? "Low";

    var highSeverity = findings.Count(f => f.Level is "Critical" or "High");

    return Results.Ok(new CoreAnalyzeResponse
    {
        ContractId = contractId,
        Summary = highSeverity > 0
            ? $"Core engine found {findings.Count} issue(s), including {highSeverity} high-severity finding(s)."
            : $"Core engine completed review with {findings.Count} finding(s).",
        Findings = findings,
        OverallRisk = overallRisk
    });
}).WithName("AnalyzeContract").WithOpenApi();

app.Run("http://localhost:5005");

static List<CoreFinding> AnalyzeText(string text)
{
    var rules = new (string Pattern, string Clause, string Level, string Description, string Recommendation)[]
    {
        ("unlimited liability", "Liability", "Critical",
            "Uncapped liability exposure detected.",
            "Cap liability at 12 months of fees or contract value."),
        ("indemnif", "Indemnification", "High",
            "Broad indemnification language detected.",
            "Limit indemnity to direct damages caused by negligence."),
        ("terminate at any time", "Termination", "High",
            "Termination without cause or notice detected.",
            "Require 30–90 day notice and material breach triggers."),
        ("automatic renewal", "Renewal", "Medium",
            "Auto-renewal clause detected.",
            "Add 60-day cancellation window before renewal."),
        ("data processing", "Data Protection", "High",
            "Data processing obligations detected.",
            "Execute a DPA and verify subprocessors."),
    };

    var findings = rules
        .Where(r => text.Contains(r.Pattern, StringComparison.OrdinalIgnoreCase))
        .Select(r => new CoreFinding
        {
            ClauseReference = r.Clause,
            Description = r.Description,
            Level = r.Level,
            Recommendation = r.Recommendation
        })
        .ToList();

    if (findings.Count == 0)
    {
        findings.Add(new CoreFinding
        {
            ClauseReference = "General Review",
            Description = "No critical patterns detected by the core engine.",
            Level = "Low",
            Recommendation = "Proceed with standard legal review."
        });
    }

    return findings;
}

static int RiskRank(string level) => level switch
{
    "Critical" => 4,
    "High" => 3,
    "Medium" => 2,
    _ => 1
};

public sealed class CoreAnalyzeRequest
{
    [JsonPropertyName("id")]
    public string? Id { get; init; }

    [JsonPropertyName("title")]
    public string? Title { get; init; }

    [JsonPropertyName("rawText")]
    public string? RawText { get; init; }

    [JsonPropertyName("sourceSystem")]
    public string? SourceSystem { get; init; }
}

public sealed class CoreAnalyzeResponse
{
    public string ContractId { get; init; } = default!;
    public string Summary { get; init; } = default!;
    public string OverallRisk { get; init; } = "Low";
    public List<CoreFinding> Findings { get; init; } = new();
}

public sealed class CoreFinding
{
    public string ClauseReference { get; init; } = default!;
    public string Description { get; init; } = default!;
    public string Level { get; init; } = default!;
    public string Recommendation { get; init; } = default!;
}
