from abc import ABC, abstractmethod
from typing import Dict, Any, List

class CreditBureauClient(ABC):
    @abstractmethod
    def fetch_commercial_report(self, pan: str, gstin: str) -> Dict[str, Any]:
        """Fetches commercial credit report and loan history."""
        pass

class MockCreditBureauClient(CreditBureauClient):
    """
    Realistic Mock CIBIL Commercial Bureau Server.
    Generates realistic historical loan facilities, repayment track records, and DPD flags.
    """
    def fetch_commercial_report(self, pan: str, gstin: str) -> Dict[str, Any]:
        # Return deterministic realistic records based on PAN
        return {
            "bureau": "TransUnion CIBIL Commercial",
            "pan": pan,
            "gstin": gstin,
            "commercial_score": 748,
            "score_interpretation": "Low Probability of Default (Prime Tier)",
            "report_date": "2026-03-15",
            "total_facilities": 3,
            "total_sanctioned_amount": 9300000.0,
            "total_current_balance": 3150000.0,
            "total_monthly_emi": 63000.0,
            "max_dpd_last_24m": "0",
            "overdue_flag": False,
            "estimated_dscr": 1.85,
            "risk_tier": "LOW",
            "facilities": [
                {
                    "lender_name": "State Bank of India",
                    "loan_type": "Working Capital / Cash Credit",
                    "sanctioned_amount": 2500000.0,
                    "current_balance": 1850000.0,
                    "emi_amount": 35000.0,
                    "status": "ACTIVE",
                    "dpd_status": "0",
                    "overdue_amount": 0.0,
                    "opened_date": "2023-04-10",
                    "closed_date": None
                },
                {
                    "lender_name": "ICICI Bank",
                    "loan_type": "Equipment & Machinery Finance",
                    "sanctioned_amount": 1800000.0,
                    "current_balance": 1300000.0,
                    "emi_amount": 28000.0,
                    "status": "ACTIVE",
                    "dpd_status": "0",
                    "overdue_amount": 0.0,
                    "opened_date": "2024-01-15",
                    "closed_date": None
                },
                {
                    "lender_name": "HDFC Bank",
                    "loan_type": "Commercial Term Loan",
                    "sanctioned_amount": 5000000.0,
                    "current_balance": 0.0,
                    "emi_amount": 0.0,
                    "status": "CLOSED",
                    "dpd_status": "0",
                    "overdue_amount": 0.0,
                    "opened_date": "2020-08-01",
                    "closed_date": "2025-08-10"
                }
            ]
        }

def get_credit_bureau_client() -> CreditBureauClient:
    return MockCreditBureauClient()
