import re
from typing import Dict, Any, List, Tuple
from difflib import SequenceMatcher

def validate_pan_format(pan: str) -> Tuple[bool, str]:
    if not pan:
        return False, "PAN is missing"
    pan_clean = pan.strip().upper()
    if not re.match(r"^[A-Z]{5}[0-9]{4}[A-Z]$", pan_clean):
        return False, f"PAN '{pan_clean}' does not match standard 10-character Indian PAN format."
    
    # Check 4th character entity type
    entity_code = pan_clean[3]
    valid_entity_codes = {
        'C': 'Company',
        'P': 'Individual / Proprietorship',
        'F': 'Partnership Firm / LLP',
        'H': 'Hindu Undivided Family (HUF)',
        'A': 'Association of Persons (AOP)',
        'T': 'Trust',
        'B': 'Body of Individuals',
        'L': 'Local Authority',
        'J': 'Artificial Juridical Person',
        'G': 'Government Agency'
    }
    if entity_code not in valid_entity_codes:
        return False, f"Invalid PAN 4th character '{entity_code}'. Must denote a registered legal entity type."
    
    return True, f"Valid PAN for {valid_entity_codes[entity_code]}"

def validate_gstin_checksum(gstin: str) -> Tuple[bool, str]:
    """Validates 15-character GSTIN structure and 14th char 'Z' rule."""
    if not gstin:
        return False, "GSTIN is missing"
    clean = gstin.strip().upper()
    if len(clean) != 15:
        return False, f"GSTIN length is {len(clean)}, expected 15 characters."
    
    # State code: 01-38 or 97,99
    if not clean[:2].isdigit():
        return False, "GSTIN first 2 characters must be numerical state code."
    
    # Characters 3 to 12 must be a valid PAN
    pan_part = clean[2:12]
    is_pan_valid, pan_msg = validate_pan_format(pan_part)
    if not is_pan_valid:
        return False, f"Embedded PAN '{pan_part}' in GSTIN is invalid: {pan_msg}"

    # 14th character is standardized as 'Z' by GST Council
    if clean[13] != 'Z':
        return False, f"GSTIN 14th character '{clean[13]}' is invalid; standard format mandates 'Z'."

    return True, f"Valid GSTIN with embedded PAN {pan_part}"

def check_pdf_tamper_heuristics(metadata: Dict[str, Any]) -> List[str]:
    """Inspects PDF producer and metadata for evidence of image editing / tampering."""
    flags = []
    if not metadata:
        return flags

    suspicious_software = [
        "photoshop", "gimp", "canva", "illustrator", "paint",
        "inkscape", "coreldraw", "pdf editor", "sejda", "ilovepdf"
    ]
    producer = metadata.get("producer", "").lower()
    creator = metadata.get("creator", "").lower()

    for sw in suspicious_software:
        if sw in producer or sw in creator:
            flags.append(f"Tamper Warning: Document generated or modified using image manipulation tool '{sw}'.")

    # Creation vs modification date anomaly
    c_date = metadata.get("creation_date", "")
    m_date = metadata.get("modification_date", "")
    if c_date and m_date and c_date != m_date:
        flags.append("Metadata Notice: PDF modification timestamp differs from original creation date.")

    return flags

def check_name_similarity(name1: str, name2: str) -> float:
    """Computes similarity ratio between two company names (ignoring Ltd/Pvt/LLP noise)."""
    if not name1 or not name2:
        return 0.0
    clean1 = re.sub(r"\b(pvt|ltd|private|limited|llp|inc|corp|co)\b", "", name1.lower()).strip()
    clean2 = re.sub(r"\b(pvt|ltd|private|limited|llp|inc|corp|co)\b", "", name2.lower()).strip()
    return SequenceMatcher(None, clean1, clean2).ratio()

def perform_cross_document_checks(extracted_data: Dict[str, Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    Cross-checks entity details across all 5 uploaded documents:
    - PAN consistency across PAN, ITR, GST, Bank statement
    - Entity Name consistency across ITR, GST, Bank statement
    """
    mismatches = []
    
    # 1. PAN cross-check
    pans_found = {}
    for doc_type, fields in extracted_data.items():
        pan_val = fields.get("pan_number")
        if pan_val:
            pans_found[doc_type] = pan_val.strip().upper()

    unique_pans = set(pans_found.values())
    if len(unique_pans) > 1:
        mismatches.append({
            "check": "PAN_CROSS_DOCUMENT_CONSISTENCY",
            "passed": False,
            "severity": "CRITICAL",
            "details": f"Conflicting PAN numbers found across documents: {pans_found}"
        })
    elif len(unique_pans) == 1:
        mismatches.append({
            "check": "PAN_CROSS_DOCUMENT_CONSISTENCY",
            "passed": True,
            "severity": "INFO",
            "details": f"PAN consistent across {list(pans_found.keys())}: {list(unique_pans)[0]}"
        })

    # 2. Entity Name cross-check
    names_found = {}
    for doc_type in ["PAN", "GST", "ITR", "BANK_STATEMENT"]:
        if doc_type in extracted_data and "entity_name" in extracted_data[doc_type]:
            names_found[doc_type] = extracted_data[doc_type]["entity_name"]

    name_items = list(names_found.items())
    for i in range(len(name_items)):
        for j in range(i + 1, len(name_items)):
            type1, n1 = name_items[i]
            type2, n2 = name_items[j]
            ratio = check_name_similarity(n1, n2)
            if ratio < 0.70:
                mismatches.append({
                    "check": "ENTITY_NAME_CROSS_CONSISTENCY",
                    "passed": False,
                    "severity": "HIGH",
                    "details": f"Entity name mismatch between {type1} ('{n1}') and {type2} ('{n2}'). Similarity: {ratio*100:.1f}%."
                })
            else:
                mismatches.append({
                    "check": "ENTITY_NAME_CROSS_CONSISTENCY",
                    "passed": True,
                    "severity": "INFO",
                    "details": f"Name match verified between {type1} and {type2} ({ratio*100:.1f}% match)."
                })

    return mismatches
