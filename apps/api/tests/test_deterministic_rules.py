import pytest
from app.rules.deterministic_engine import evaluate_deterministic_rules
from app.models.all_models import RuleStatus, RuleCategory

def test_cibil_high_score_pass():
    app_data = {"incorporation_date": "2018-05-12", "gstin": "27AAACA1234F1Z5"}
    extracted = {"cibil_score": 750, "gstin": "27AAACA1234F1Z5"}
    results = evaluate_deterministic_rules(app_data, extracted, [])
    
    cibil_rule = next(r for r in results if r.rule_id == "DET-CIBIL-001")
    assert cibil_rule.status == RuleStatus.PASS
    assert "satisfies NBFC prime risk threshold" in cibil_rule.reasoning

def test_cibil_borderline_needs_review():
    app_data = {"incorporation_date": "2018-05-12"}
    extracted = {"cibil_score": 670}
    results = evaluate_deterministic_rules(app_data, extracted, [])
    
    cibil_rule = next(r for r in results if r.rule_id == "DET-CIBIL-001")
    assert cibil_rule.status == RuleStatus.NEEDS_REVIEW
    assert "borderline" in cibil_rule.reasoning

def test_cibil_low_score_fail():
    app_data = {"incorporation_date": "2018-05-12"}
    extracted = {"cibil_score": 580}
    results = evaluate_deterministic_rules(app_data, extracted, [])
    
    cibil_rule = next(r for r in results if r.rule_id == "DET-CIBIL-001")
    assert cibil_rule.status == RuleStatus.FAIL
    assert "below the minimum" in cibil_rule.reasoning

def test_business_vintage_pass():
    app_data = {"incorporation_date": "2015-01-01"}
    extracted = {}
    results = evaluate_deterministic_rules(app_data, extracted, [])
    
    vintage_rule = next(r for r in results if r.rule_id == "DET-VINTAGE-002")
    assert vintage_rule.status == RuleStatus.PASS

def test_gstin_validity():
    # Valid GSTIN with 'Z' as 14th char
    results_valid = evaluate_deterministic_rules({}, {"gstin": "27AAACA1234F1Z5"}, [])
    gst_rule_valid = next(r for r in results_valid if r.rule_id == "DET-GST-003")
    assert gst_rule_valid.status == RuleStatus.PASS

    # Invalid GSTIN without 'Z'
    results_invalid = evaluate_deterministic_rules({}, {"gstin": "27AAACA1234F1A5"}, [])
    gst_rule_invalid = next(r for r in results_invalid if r.rule_id == "DET-GST-003")
    assert gst_rule_invalid.status == RuleStatus.FAIL

def test_tampering_detection():
    # Clean document
    clean_results = evaluate_deterministic_rules({}, {}, [])
    tamper_clean = next(r for r in clean_results if r.rule_id == "DET-TAMPER-004")
    assert tamper_clean.status == RuleStatus.PASS

    # Tampered flags present
    flagged_results = evaluate_deterministic_rules({}, {}, ["PDF modified by iLovePDF", "Font mismatch"])
    tamper_flagged = next(r for r in flagged_results if r.rule_id == "DET-TAMPER-004")
    assert tamper_flagged.status == RuleStatus.FAIL
