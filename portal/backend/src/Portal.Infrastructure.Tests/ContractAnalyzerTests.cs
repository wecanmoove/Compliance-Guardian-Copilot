using Portal.Infrastructure;
using Xunit;

namespace Portal.Infrastructure.Tests;

public class ContractAnalyzerTests
{
    [Fact]
    public void Analyze_detects_high_risk_liability_clause()
    {
        var text = "The vendor accepts unlimited liability for all damages arising from this agreement.";

        var result = ContractAnalyzer.Analyze("test-id", "vendor-agreement.txt", text);

        Assert.Equal("test-id", result.ContractId);
        Assert.Equal("Critical", result.OverallRisk);
        Assert.Contains(result.Findings, f => f.ClauseReference == "Liability");
    }

    [Fact]
    public void Analyze_returns_low_risk_when_no_patterns_match()
    {
        var text = "This is a simple services agreement with standard payment terms.";

        var result = ContractAnalyzer.Analyze("safe-id", "simple.txt", text);

        Assert.Equal("Low", result.OverallRisk);
        Assert.Single(result.Findings);
        Assert.Equal("General Review", result.Findings[0].ClauseReference);
    }

    [Fact]
    public void Analyze_detects_multiple_findings()
    {
        var text = """
            This agreement includes automatic renewal and a broad indemnification clause.
            Data processing activities are described in Section 8.
            """;

        var result = ContractAnalyzer.Analyze("multi-id", "complex.txt", text);

        Assert.True(result.Findings.Count >= 3);
        Assert.NotEqual("Low", result.OverallRisk);
    }
}
