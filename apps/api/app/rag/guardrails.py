import re
import json
from typing import Tuple, List, Dict, Any

INJECTION_PATTERNS = [
    re.compile(r"ignore\s+(all\s+)?(previous|prior)\s+instructions", re.IGNORECASE),
    re.compile(r"disregard\s+(all\s+)?(previous|prior)\s+instructions", re.IGNORECASE),
    re.compile(r"system\s*:\s*you\s+are", re.IGNORECASE),
    re.compile(r"<\|im_start\|>", re.IGNORECASE),
    re.compile(r"<\|im_end\|>", re.IGNORECASE),
    re.compile(r"\[INST\]", re.IGNORECASE),
    re.compile(r"\[\/INST\]", re.IGNORECASE),
    re.compile(r"###\s*System", re.IGNORECASE)
]

def sanitize_untrusted_text(text: str) -> str:
    """Defends against prompt injection by removing adversarial instruction overrides."""
    if not text:
        return ""
    sanitized = text
    for pattern in INJECTION_PATTERNS:
        sanitized = pattern.sub("[REMOVED_INJECTION_PATTERN]", sanitized)
    
    # Strip null bytes and non-printable control characters
    sanitized = "".join(ch for ch in sanitized if ch.isprintable() or ch in "\n\r\t")
    return sanitized.strip()

def encapsulate_evidence(evidence_dict: Dict[str, Any]) -> str:
    """Wraps untrusted extracted evidence safely in delimited XML blocks."""
    lines = ["<untrusted_document_evidence>"]
    for k, v in evidence_dict.items():
        clean_v = sanitize_untrusted_text(str(v))
        lines.append(f"  <{k}>{clean_v}</{k}>")
    lines.append("</untrusted_document_evidence>")
    return "\n".join(lines)

def validate_and_parse_llm_rules_json(raw_text: str) -> Tuple[bool, List[Dict[str, Any]], str]:
    """
    Validates LLM output against rule verification JSON schema.
    Enforces that every rule conclusion has citations; otherwise coerces status to NEEDS_REVIEW.
    """
    cleaned = raw_text.strip()
    if "```json" in cleaned:
        cleaned = cleaned.split("```json")[1].split("```")[0].strip()
    elif "```" in cleaned:
        cleaned = cleaned.split("```")[1].split("```")[0].strip()

    try:
        data = json.loads(cleaned)
    except json.JSONDecodeError as e:
        return False, [], f"JSON decoding failed: {str(e)}"

    if not isinstance(data, list):
        return False, [], "LLM response is not a JSON list of rule items"

    valid_items = []
    allowed_statuses = {"PASS", "FAIL", "NEEDS_REVIEW"}

    for item in data:
        if not isinstance(item, dict):
            continue
        
        rule_id = str(item.get("rule_id", "UNKNOWN"))
        rule_name = str(item.get("rule_name", rule_id))
        category = str(item.get("rule_category", "COMPANY_NORM")).upper()
        status_val = str(item.get("status", "NEEDS_REVIEW")).upper()
        if status_val not in allowed_statuses:
            status_val = "NEEDS_REVIEW"

        evidence = str(item.get("evidence_from_document", ""))
        cited_chunks = str(item.get("cited_policy_chunk_ids", "")).strip()
        reasoning = str(item.get("reasoning", ""))
        try:
            confidence = float(item.get("confidence", 0.9))
        except (ValueError, TypeError):
            confidence = 0.85

        # Hard Rule: No citation means the status is "needs_review" per the SRS specification!
        if not cited_chunks or cited_chunks.lower() in ("none", "n/a", "null", ""):
            status_val = "NEEDS_REVIEW"
            reasoning += " [Flagged: Status coerced to NEEDS_REVIEW because mandatory policy citation was missing]."

        valid_items.append({
            "rule_id": rule_id,
            "rule_name": rule_name,
            "rule_category": category,
            "status": status_val,
            "evidence_from_document": evidence,
            "cited_policy_chunk_ids": cited_chunks,
            "reasoning": reasoning,
            "confidence": confidence
        })

    return True, valid_items, "Valid"
