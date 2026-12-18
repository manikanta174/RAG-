import re
from typing import Dict, Any, List, Optional
from app.models.all_models import DocumentType
from app.core.security import mask_pan, mask_account_number, mask_gstin
from app.pipeline.authenticity import validate_pan_format, validate_gstin_checksum

PAN_REGEX = re.compile(r"\b([A-Z]{5}[0-9]{4}[A-Z])\b")
GSTIN_REGEX = re.compile(r"\b([0-9]{2}[A-Z]{5}[0-9]{4}[A-Z]{1}[1-9A-Z]{1}Z[0-9A-Z]{1})\b")
DATE_REGEX = re.compile(r"\b(\d{2}[/-]\d{2}[/-]\d{4})\b")

def classify_document(text: str) -> DocumentType:
    """Classifies document type based on structural headers and domain keywords."""
    upper = text.upper()
    
    if "GOODS AND SERVICES TAX" in upper or "GSTR-3B" in upper or "FORM GST" in upper:
        return DocumentType.GST
    if "INCOME TAX DEPARTMENT" in upper and ("ACKNOWLEDGEMENT" in upper or "ITR-" in upper or "ASSESSMENT YEAR" in upper):
        return DocumentType.ITR
    if "PERMANENT ACCOUNT NUMBER" in upper or ("INCOME TAX DEPARTMENT" in upper and "GOVT. OF INDIA" in upper and "FATHER" in upper):
        return DocumentType.PAN
    if "CREDIT INFORMATION BUREAU" in upper or "CIBIL SCORE" in upper or "TRANSUNION CIBIL" in upper or "CONSUMER CREDIT REPORT" in upper:
        return DocumentType.CIBIL
    if "STATEMENT OF ACCOUNT" in upper or "TRANSACTION DETAILS" in upper or "ACCOUNT NUMBER" in upper or "AVERAGE MONTHLY BALANCE" in upper:
        return DocumentType.BANK_STATEMENT

    # Fallback keyword ranking
    scores = {
        DocumentType.GST: sum(1 for k in ["GST", "GSTIN", "TURNOVER", "TAX INVOICE"] if k in upper),
        DocumentType.ITR: sum(1 for k in ["ITR", "GROSS INCOME", "ASSESSMENT YEAR", "TAX PAID"] if k in upper),
        DocumentType.PAN: sum(1 for k in ["PAN", "PERMANENT ACCOUNT NUMBER", "INCORPORATION"] if k in upper),
        DocumentType.CIBIL: sum(1 for k in ["CIBIL", "CREDIT SCORE", "OVERDUE", "DPD"] if k in upper),
        DocumentType.BANK_STATEMENT: sum(1 for k in ["BANK", "STATEMENT", "BALANCE", "CREDIT", "DEBIT"] if k in upper),
    }
    best_match = max(scores.items(), key=lambda x: x[1])
    return best_match[0] if best_match[1] > 0 else DocumentType.PAN

def extract_structured_fields(doc_type: DocumentType, text: str) -> Dict[str, Dict[str, Any]]:
    """
    Extracts structured fields with confidence scores and masking.
    Returns: {field_name: {raw: val, masked: val, confidence: 0.0-1.0, page: 1}}
    """
    fields = {}

    if doc_type == DocumentType.PAN:
        pan_match = PAN_REGEX.search(text)
        if pan_match:
            pan_val = pan_match.group(1)
            is_valid, _ = validate_pan_format(pan_val)
            fields["pan_number"] = {
                "raw": pan_val,
                "masked": mask_pan(pan_val),
                "confidence": 0.98 if is_valid else 0.50,
                "page": 1
            }

        # Extract Entity / Company Name
        name_match = re.search(r"(?:Name|Company Name|Entity Name)[:\s]+([^\n\r]+)", text, re.IGNORECASE)
        if name_match:
            name_val = name_match.group(1).strip()
            fields["entity_name"] = {
                "raw": name_val,
                "masked": name_val,
                "confidence": 0.92,
                "page": 1
            }

        # Date of incorporation
        date_match = DATE_REGEX.search(text)
        if date_match:
            fields["incorporation_date"] = {
                "raw": date_match.group(1),
                "masked": date_match.group(1),
                "confidence": 0.88,
                "page": 1
            }

    elif doc_type == DocumentType.GST:
        gstin_match = GSTIN_REGEX.search(text)
        if gstin_match:
            gstin_val = gstin_match.group(1)
            is_valid, _ = validate_gstin_checksum(gstin_val)
            fields["gstin"] = {
                "raw": gstin_val,
                "masked": mask_gstin(gstin_val),
                "confidence": 0.96 if is_valid else 0.55,
                "page": 1
            }
            # Embedded PAN
            pan_from_gst = gstin_val[2:12]
            fields["pan_number"] = {
                "raw": pan_from_gst,
                "masked": mask_pan(pan_from_gst),
                "confidence": 0.95,
                "page": 1
            }

        name_match = re.search(r"(?:Legal Name|Trade Name)[:\s]+([^\n\r]+)", text, re.IGNORECASE)
        if name_match:
            fields["entity_name"] = {
                "raw": name_match.group(1).strip(),
                "masked": name_match.group(1).strip(),
                "confidence": 0.90,
                "page": 1
            }

        # Turnover
        turnover_match = re.search(r"(?:Turnover|Aggregate Turnover|Taxable Value)[:\s]+(?:INR|Rs\.?)?\s*([0-9,.]+)", text, re.IGNORECASE)
        if turnover_match:
            raw_t = turnover_match.group(1).replace(",", "")
            fields["turnover"] = {
                "raw": raw_t,
                "masked": f"INR {float(raw_t):,.2f}" if raw_t.replace('.', '', 1).isdigit() else raw_t,
                "confidence": 0.89,
                "page": 1
            }

        # Filing Period
        period_match = re.search(r"(?:Return Period|Filing Period|Month)[:\s]+([^\n\r]+)", text, re.IGNORECASE)
        if period_match:
            fields["filing_period"] = {
                "raw": period_match.group(1).strip(),
                "masked": period_match.group(1).strip(),
                "confidence": 0.85,
                "page": 1
            }

    elif doc_type == DocumentType.ITR:
        pan_match = PAN_REGEX.search(text)
        if pan_match:
            pan_val = pan_match.group(1)
            fields["pan_number"] = {
                "raw": pan_val,
                "masked": mask_pan(pan_val),
                "confidence": 0.98,
                "page": 1
            }

        name_match = re.search(r"(?:Assessee Name|Name of Assessee|Name)[:\s]+([^\n\r]+)", text, re.IGNORECASE)
        if name_match:
            fields["entity_name"] = {
                "raw": name_match.group(1).strip(),
                "masked": name_match.group(1).strip(),
                "confidence": 0.91,
                "page": 1
            }

        ay_match = re.search(r"(?:Assessment Year|AY)[:\s]+([0-9]{4}-[0-9]{2,4})", text, re.IGNORECASE)
        if ay_match:
            fields["assessment_year"] = {
                "raw": ay_match.group(1),
                "masked": ay_match.group(1),
                "confidence": 0.95,
                "page": 1
            }

        income_match = re.search(r"(?:Gross Total Income|Total Income)[:\s]+(?:INR|Rs\.?)?\s*([0-9,.]+)", text, re.IGNORECASE)
        if income_match:
            raw_inc = income_match.group(1).replace(",", "")
            fields["gross_total_income"] = {
                "raw": raw_inc,
                "masked": f"INR {float(raw_inc):,.2f}" if raw_inc.replace('.', '', 1).isdigit() else raw_inc,
                "confidence": 0.90,
                "page": 1
            }

        tax_match = re.search(r"(?:Total Tax Paid|Tax Payable)[:\s]+(?:INR|Rs\.?)?\s*([0-9,.]+)", text, re.IGNORECASE)
        if tax_match:
            raw_tax = tax_match.group(1).replace(",", "")
            fields["tax_paid"] = {
                "raw": raw_tax,
                "masked": f"INR {float(raw_tax):,.2f}" if raw_tax.replace('.', '', 1).isdigit() else raw_tax,
                "confidence": 0.88,
                "page": 1
            }

    elif doc_type == DocumentType.CIBIL:
        score_match = re.search(r"(?:CIBIL Score|Commercial Score|Score)[:\s]+([3-9][0-9]{2})", text, re.IGNORECASE)
        if score_match:
            score_val = score_match.group(1)
            fields["cibil_score"] = {
                "raw": score_val,
                "masked": score_val,
                "confidence": 0.97,
                "page": 1
            }

        overdue_match = re.search(r"(?:Overdue Accounts|Overdue Amount)[:\s]+([0-9,.]+)", text, re.IGNORECASE)
        if overdue_match:
            fields["overdue_count"] = {
                "raw": overdue_match.group(1),
                "masked": overdue_match.group(1),
                "confidence": 0.89,
                "page": 1
            }

        loans_match = re.search(r"(?:Total Accounts|Active Loan Accounts)[:\s]+([0-9]+)", text, re.IGNORECASE)
        if loans_match:
            fields["total_loan_accounts"] = {
                "raw": loans_match.group(1),
                "masked": loans_match.group(1),
                "confidence": 0.92,
                "page": 1
            }

    elif doc_type == DocumentType.BANK_STATEMENT:
        acc_match = re.search(r"(?:Account Number|A/C No)[:\s]+([0-9]{9,18})", text, re.IGNORECASE)
        if acc_match:
            acc_val = acc_match.group(1)
            fields["account_number"] = {
                "raw": acc_val,
                "masked": mask_account_number(acc_val),
                "confidence": 0.96,
                "page": 1
            }

        name_match = re.search(r"(?:Account Name|Customer Name)[:\s]+([^\n\r]+)", text, re.IGNORECASE)
        if name_match:
            fields["entity_name"] = {
                "raw": name_match.group(1).strip(),
                "masked": name_match.group(1).strip(),
                "confidence": 0.90,
                "page": 1
            }

        amb_match = re.search(r"(?:Average Monthly Balance|AMB|Average Balance)[:\s]+(?:INR|Rs\.?)?\s*([0-9,.]+)", text, re.IGNORECASE)
        if amb_match:
            raw_amb = amb_match.group(1).replace(",", "")
            fields["average_bank_balance"] = {
                "raw": raw_amb,
                "masked": f"INR {float(raw_amb):,.2f}" if raw_amb.replace('.', '', 1).isdigit() else raw_amb,
                "confidence": 0.91,
                "page": 1
            }

        emi_match = re.search(r"(?:Total EMIs|Active EMI Obligation)[:\s]+(?:INR|Rs\.?)?\s*([0-9,.]+)", text, re.IGNORECASE)
        if emi_match:
            raw_emi = emi_match.group(1).replace(",", "")
            fields["monthly_emi_obligations"] = {
                "raw": raw_emi,
                "masked": f"INR {float(raw_emi):,.2f}" if raw_emi.replace('.', '', 1).isdigit() else raw_emi,
                "confidence": 0.86,
                "page": 1
            }

    return fields
