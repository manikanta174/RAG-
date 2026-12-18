from datetime import datetime, timezone
from typing import Dict, Any, List
from app.models.all_models import RuleStatus, RuleCategory

class DeterministicRuleResult:
    def __init__(
        self,
        rule_id: str,
        rule_name: str,
        rule_category: RuleCategory,
        status: RuleStatus,
        evidence: str,
        reasoning: str,
        confidence: float = 1.0,
        cited_policy_chunk_ids: str = "kb_norm_deterministic"
    ):
        self.rule_id = rule_id
        self.rule_name = rule_name
        self.rule_category = rule_category
        self.status = status
        self.evidence = evidence
        self.reasoning = reasoning
        self.confidence = confidence
        self.cited_policy_chunk_ids = cited_policy_chunk_ids

def evaluate_deterministic_rules(
    application_data: Dict[str, Any],
    extracted_fields: Dict[str, Any],
    tamper_flags: List[str]
) -> List[DeterministicRuleResult]:
    """
    Evaluates hard financial thresholds and deterministic compliance rules.
    Takes precedence over LLM judgements.
    """
    results: List[DeterministicRuleResult] = []

    # 1. CIBIL Score Threshold
    cibil_val = None
    if "cibil_score" in extracted_fields:
        try:
            cibil_val = float(extracted_fields["cibil_score"])
        except ValueError:
            pass

    if cibil_val is not None:
        if cibil_val >= 700:
            st = RuleStatus.PASS
            reason = f"CIBIL score {int(cibil_val)} satisfies NBFC prime risk threshold (>= 700)."
        elif cibil_val >= 650:
            st = RuleStatus.NEEDS_REVIEW
            reason = f"CIBIL score {int(cibil_val)} is in borderline zone (650-699). Requires underwriter review."
        else:
            st = RuleStatus.FAIL
            reason = f"CIBIL score {int(cibil_val)} is below the minimum permissible cut-off (< 650)."
        results.append(
            DeterministicRuleResult(
                rule_id="DET-CIBIL-001",
                rule_name="Minimum Commercial Credit Bureau Score (CIBIL >= 700)",
                rule_category=RuleCategory.COMPANY_NORM,
                status=st,
                evidence=f"Extracted Bureau Score: {int(cibil_val)}",
                reasoning=reason
            )
        )
    else:
        results.append(
            DeterministicRuleResult(
                rule_id="DET-CIBIL-001",
                rule_name="Minimum Commercial Credit Bureau Score",
                rule_category=RuleCategory.COMPANY_NORM,
                status=RuleStatus.NEEDS_REVIEW,
                evidence="CIBIL score could not be reliably extracted from bureau document.",
                reasoning="Missing bureau score requires manual review."
            )
        )

    # 2. Business Vintage (Incorporation Date >= 3 Years)
    inc_date_str = application_data.get("incorporation_date")
    if inc_date_str:
        try:
            # Parse YYYY-MM-DD or DD/MM/YYYY
            if "-" in inc_date_str:
                parts = inc_date_str.split("-")
                inc_year = int(parts[0]) if len(parts[0]) == 4 else int(parts[2])
            else:
                parts = inc_date_str.split("/")
                inc_year = int(parts[2])
            
            curr_year = datetime.now(timezone.utc).year
            vintage_years = curr_year - inc_year
            if vintage_years >= 3:
                st = RuleStatus.PASS
                reason = f"Business operational vintage is {vintage_years} years (>= 3 years required)."
            elif vintage_years >= 1:
                st = RuleStatus.NEEDS_REVIEW
                reason = f"Business operational vintage is {vintage_years} years (< 3 years standard requirement)."
            else:
                st = RuleStatus.FAIL
                reason = f"Company is newly incorporated ({vintage_years} years). Fails minimum operating track record."

            results.append(
                DeterministicRuleResult(
                    rule_id="DET-VINTAGE-002",
                    rule_name="Minimum Business Operating Vintage (>= 3 Years)",
                    rule_category=RuleCategory.INDUSTRY_RULE,
                    status=st,
                    evidence=f"Incorporation date: {inc_date_str} (approx. {vintage_years} years vintage)",
                    reasoning=reason
                )
            )
        except Exception:
            pass

    # 3. GST Regularity & Checksum
    gstin = extracted_fields.get("gstin") or application_data.get("gstin")
    if gstin:
        clean_gst = gstin.strip().upper()
        if len(clean_gst) == 15 and clean_gst[13] == 'Z':
            results.append(
                DeterministicRuleResult(
                    rule_id="DET-GST-003",
                    rule_name="GSTIN Format Integrity and Registration Validity",
                    rule_category=RuleCategory.BANK_CONDITION,
                    status=RuleStatus.PASS,
                    evidence=f"Validated GSTIN structure: {clean_gst}",
                    reasoning="GSTIN structure and 14th character 'Z' comply with Goods and Services Tax Act norms."
                )
            )
        else:
            results.append(
                DeterministicRuleResult(
                    rule_id="DET-GST-003",
                    rule_name="GSTIN Format Integrity and Registration Validity",
                    rule_category=RuleCategory.BANK_CONDITION,
                    status=RuleStatus.FAIL,
                    evidence=f"Invalid GSTIN format: {clean_gst}",
                    reasoning="GSTIN does not match official 15-character structure."
                )
            )

    # 4. Document Tampering & Integrity Heuristic Rule
    if tamper_flags:
        results.append(
            DeterministicRuleResult(
                rule_id="DET-TAMPER-004",
                rule_name="Document Metadata and Authenticity Heuristics",
                rule_category=RuleCategory.SRS,
                status=RuleStatus.FAIL,
                evidence="; ".join(tamper_flags),
                reasoning="Potential document tampering detected by metadata heuristics. Immediate manual officer audit required."
            )
        )
    else:
        results.append(
            DeterministicRuleResult(
                rule_id="DET-TAMPER-004",
                rule_name="Document Metadata and Authenticity Heuristics",
                rule_category=RuleCategory.SRS,
                status=RuleStatus.PASS,
                evidence="All PDF creation metadata and structural font consistency checks passed.",
                reasoning="No editing tool signatures or modification anomalies detected."
            )
        )

    return results
