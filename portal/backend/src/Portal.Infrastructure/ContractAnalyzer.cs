using Portal.Domain;

namespace Portal.Infrastructure;

public static class ContractAnalyzer
{
    private static readonly (string Pattern, string Clause, string Level, string Description, string Recommendation)[] Rules =
    [
        ("unlimited liability", "Liability", "Critical",
            "Contract may expose the organization to uncapped financial liability.",
            "Negotiate a liability cap tied to contract value or insurance coverage."),
        ("indemnif", "Indemnification", "High",
            "Broad indemnification language shifts risk to your organization.",
            "Limit indemnification to third-party claims arising from your negligence."),
        ("terminate at any time", "Termination", "High",
            "Counterparty may terminate without adequate notice or cause.",
            "Require minimum notice period and termination-for-cause protections."),
        ("automatic renewal", "Renewal", "Medium",
            "Auto-renewal clause may lock the organization into unfavorable terms.",
            "Add opt-out notice window and annual review checkpoint."),
        ("non-compete", "Restrictive Covenant", "Medium",
            "Non-compete restrictions may limit future business activities.",
            "Narrow scope to reasonable geography, duration, and role."),
        ("confidential", "Confidentiality", "Low",
            "Confidentiality obligations require careful data handling.",
            "Confirm internal retention and disclosure policies align with clause."),
        ("data processing", "Data Protection", "High",
            "Personal or sensitive data processing obligations detected.",
            "Verify GDPR/CCPA compliance and execute a DPA if required."),
        ("governing law", "Jurisdiction", "Medium",
            "Governing law clause may create unfavorable legal jurisdiction.",
            "Prefer jurisdiction aligned with your primary place of business."),
        ("penalty", "Penalties", "High",
            "Penalty or liquidated damages language may create unexpected costs.",
            "Cap penalties and tie them to demonstrable harm."),
        ("intellectual property", "IP Rights", "Medium",
            "IP assignment or license terms may affect ownership of deliverables.",
            "Retain background IP and limit assignment to project-specific work product."),
    ];

    public static PortalContractResult Analyze(string contractId, string fileName, string rawText)
    {
        var findings = new List<RiskFinding>();

        foreach (var rule in Rules)
        {
            if (rawText.Contains(rule.Pattern, StringComparison.OrdinalIgnoreCase))
            {
                findings.Add(new RiskFinding
                {
                    ClauseReference = rule.Clause,
                    Description = rule.Description,
                    Level = rule.Level,
                    Recommendation = rule.Recommendation
                });
            }
        }

        if (findings.Count == 0)
        {
            findings.Add(new RiskFinding
            {
                ClauseReference = "General Review",
                Description = "No high-risk clause patterns were detected in the submitted text.",
                Level = "Low",
                Recommendation = "Perform a manual legal review before execution."
            });
        }

        var overallRisk = findings
            .Select(f => f.Level)
            .OrderByDescending(RiskRank)
            .First();

        var criticalCount = findings.Count(f => f.Level is "Critical" or "High");

        return new PortalContractResult
        {
            ContractId = contractId,
            FileName = fileName,
            Status = "Analyzed",
            OverallRisk = overallRisk,
            SubmittedAt = DateTime.UtcNow,
            Summary = criticalCount > 0
                ? $"Identified {findings.Count} compliance finding(s), including {criticalCount} high-severity item(s) requiring attention."
                : $"Contract reviewed with {findings.Count} low-to-medium finding(s). No critical risks detected.",
            Findings = findings
        };
    }

    private static int RiskRank(string level) => level switch
    {
        "Critical" => 4,
        "High" => 3,
        "Medium" => 2,
        _ => 1
    };
}
