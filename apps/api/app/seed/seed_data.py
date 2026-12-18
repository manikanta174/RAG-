import os
import sys
import io

# Ensure apps/api is in sys.path
api_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if api_dir not in sys.path:
    sys.path.insert(0, api_dir)

from datetime import datetime, timezone
from sqlalchemy.orm import Session
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas

from app.core.database import SessionLocal, engine, Base
from app.core.security import get_password_hash, encrypt_field
from app.models.all_models import (
    User, UserRole, Branch, Company, Application,
    ApplicationStatus, Document, DocumentType, DocumentStatus,
    VerificationPath, KBSource, KBChunk, LoanHistoryRecord
)
from app.interfaces.file_storage import get_file_storage
from app.rag.kb_service import ingest_knowledge_document
from app.pipeline.pipeline_runner import run_document_scan_pipeline

def generate_synthetic_pdf(title: str, lines: list[str]) -> bytes:
    buffer = io.BytesIO()
    p = canvas.Canvas(buffer, pagesize=letter)
    p.setFont("Helvetica-Bold", 16)
    p.drawString(50, 750, title)
    p.setFont("Helvetica-Bold", 10)
    p.drawString(50, 730, "GOVERNMENT / REGULATORY VERIFICATION SAMPLE (SYNTHETIC FICTIONAL DATA)")
    
    y = 700
    p.setFont("Helvetica", 10)
    for line in lines:
        if line.startswith("## "):
            p.setFont("Helvetica-Bold", 12)
            y -= 15
            p.drawString(50, y, line.replace("## ", ""))
            p.setFont("Helvetica", 10)
            y -= 15
        else:
            p.drawString(50, y, line)
            y -= 15
        if y < 60:
            p.showPage()
            y = 750

    p.showPage()
    p.save()
    val = buffer.getvalue()
    buffer.close()
    return val

def seed_database():
    from app.core.config import settings
    # Determine which DB we're connecting to
    is_postgres = "postgresql" in settings.DATABASE_URL or "postgres" in settings.DATABASE_URL
    db_label = "Supabase (PostgreSQL)" if is_postgres else "SQLite (local dev)"
    print(f"[Seed] Database backend: {db_label}")

    # Ensure tables exist
    Base.metadata.create_all(bind=engine)

    db = SessionLocal()
    try:
        # Check if already seeded
        if db.query(User).count() > 0:
            print("Database already seeded with users. Skipping.")
            return

        print("Seeding LoanVerify RAG database...")

        # 1. Branches
        b_mum = Branch(name="Mumbai Corporate Banking", code="MUM-01", city="Mumbai", state="Maharashtra")
        b_blr = Branch(name="Bengaluru Tech Branch", code="BLR-02", city="Bengaluru", state="Karnataka")
        b_del = Branch(name="New Delhi Regional Office", code="DEL-03", city="New Delhi", state="Delhi")
        db.add_all([b_mum, b_blr, b_del])
        db.flush()

        # 2. Users
        admin_user = User(
            email="admin@loanverify.nbfe.org",
            hashed_password=get_password_hash("AdminPassword@123"),
            full_name="Admin Director",
            role=UserRole.ADMIN,
            branch_id=b_mum.id
        )
        officer_user = User(
            email="officer@loanverify.nbfe.org",
            hashed_password=get_password_hash("OfficerPassword@123"),
            full_name="Vikram Mehta (Loan Officer)",
            role=UserRole.OFFICER,
            branch_id=b_mum.id
        )
        compliance_user = User(
            email="compliance@loanverify.nbfe.org",
            hashed_password=get_password_hash("CompliancePassword@123"),
            full_name="Pooja Sharma (Chief Compliance Officer)",
            role=UserRole.COMPLIANCE,
            branch_id=b_mum.id
        )
        customer_user = User(
            email="customer@apextech.com",
            hashed_password=get_password_hash("CustomerPassword@123"),
            full_name="Rajesh Verma (Managing Director)",
            role=UserRole.CUSTOMER,
            branch_id=b_mum.id
        )
        db.add_all([admin_user, officer_user, compliance_user, customer_user])
        db.flush()

        # 3. Sample Companies
        c1 = Company(
            user_id=customer_user.id,
            legal_name="Apex Industrial Technologies Pvt Ltd",
            trade_name="Apex Industries",
            pan_encrypted=encrypt_field("AAACA1234F"),
            gstin="27AAACA1234F1Z5",
            cin="U29253MH2018PTC123456",
            industry="MANUFACTURING",
            incorporation_date="2018-05-12",
            registered_address="Plot 45, MIDC Industrial Area, Andheri East, Mumbai, Maharashtra 400093",
            annual_turnover=45000000.0
        )
        c2 = Company(
            user_id=customer_user.id,
            legal_name="CloudScale Solutions LLP",
            trade_name="CloudScale",
            pan_encrypted=encrypt_field("AAACF5678K"),
            gstin="29AAACF5678K1Z3",
            cin="AAB-1234",
            industry="IT_SERVICES",
            incorporation_date="2020-11-20",
            registered_address="Outer Ring Road, Bellandur, Bengaluru, Karnataka 560103",
            annual_turnover=28000000.0
        )
        c3 = Company(
            user_id=customer_user.id,
            legal_name="Zenith BioPharma Labs Limited",
            trade_name="Zenith Pharma",
            pan_encrypted=encrypt_field("AAACZ9012M"),
            gstin="24AAACZ9012M1Z8",
            cin="L24231GJ2016PLC098765",
            industry="TEXTILE_PHARMA",
            incorporation_date="2016-02-14",
            registered_address="GIDC Estate, Ankleshwar, Gujarat 393002",
            annual_turnover=85000000.0
        )
        db.add_all([c1, c2, c3])
        db.flush()

        # 4. Previous Loan History (Mock CIBIL facilities)
        hist1 = LoanHistoryRecord(
            company_id=c1.id,
            lender_name="State Bank of India",
            loan_type="Cash Credit Working Capital",
            sanctioned_amount=2500000.0,
            current_balance=1850000.0,
            emi_amount=35000.0,
            status="ACTIVE",
            dpd_status="0",
            overdue_amount=0.0,
            opened_date="2023-04-10"
        )
        hist2 = LoanHistoryRecord(
            company_id=c1.id,
            lender_name="HDFC Bank",
            loan_type="Commercial Term Loan",
            sanctioned_amount=5000000.0,
            current_balance=0.0,
            emi_amount=0.0,
            status="CLOSED",
            dpd_status="0",
            overdue_amount=0.0,
            opened_date="2020-08-01",
            closed_date="2025-08-10"
        )
        db.add_all([hist1, hist2])
        db.flush()

        # 5. Application 1 (Apex Industrial - Manufacturing)
        app1 = Application(
            application_number="LV-2026-0001",
            company_id=c1.id,
            applicant_user_id=customer_user.id,
            loan_amount=7500000.0,
            tenure_months=36,
            industry_sector="MANUFACTURING",
            purpose="Expansion of automated precision machining line and working capital reserves.",
            current_status=ApplicationStatus.SUBMITTED
        )
        db.add(app1)
        db.flush()

        # 6. Generate Synthetic PDFs & Ingest for Application 1
        storage = get_file_storage()
        
        # Synthetic PAN PDF
        pan_bytes = generate_synthetic_pdf(
            "INCOME TAX DEPARTMENT - GOVT. OF INDIA",
            [
                "## PERMANENT ACCOUNT NUMBER CARD",
                "PAN Number: AAACA1234F",
                "Company Name: Apex Industrial Technologies Pvt Ltd",
                "Date of Incorporation: 12/05/2018",
                "Category: Company (C)",
                "Official Verification Code: ITD-VER-98214"
            ]
        )
        pan_key = f"applications/{app1.id}/pan_synthetic.pdf"
        storage.save_file(pan_bytes, pan_key)
        doc_pan = Document(
            application_id=app1.id,
            doc_type=DocumentType.PAN,
            original_filename="Company_PAN_Apex.pdf",
            storage_key=pan_key,
            mime_type="application/pdf",
            file_size_bytes=len(pan_bytes),
            sha256_checksum="pan_sample_sha256",
            verification_path=VerificationPath.AUTOMATED,
            status=DocumentStatus.UPLOADED
        )

        # Synthetic GST PDF
        gst_bytes = generate_synthetic_pdf(
            "GOODS AND SERVICES TAX SYSTEM - FORM GSTR-3B",
            [
                "## RETURN DETAILS FOR TAX PERIOD",
                "GSTIN: 27AAACA1234F1Z5",
                "Legal Name: Apex Industrial Technologies Pvt Ltd",
                "Trade Name: Apex Industries",
                "Filing Period: March 2026",
                "Turnover: INR 45,000,000",
                "Tax Payable: INR 8,100,000",
                "Tax Paid Status: VERIFIED & CLEARED"
            ]
        )
        gst_key = f"applications/{app1.id}/gst_synthetic.pdf"
        storage.save_file(gst_bytes, gst_key)
        doc_gst = Document(
            application_id=app1.id,
            doc_type=DocumentType.GST,
            original_filename="GSTR3B_March2026_Apex.pdf",
            storage_key=gst_key,
            mime_type="application/pdf",
            file_size_bytes=len(gst_bytes),
            sha256_checksum="gst_sample_sha256",
            verification_path=VerificationPath.AUTOMATED,
            status=DocumentStatus.UPLOADED
        )

        # Synthetic ITR PDF
        itr_bytes = generate_synthetic_pdf(
            "INCOME TAX DEPARTMENT - INDIAN INCOME TAX RETURN ACKNOWLEDGEMENT",
            [
                "## ITR-6 VERIFICATION RECEIPT",
                "Assessee Name: Apex Industrial Technologies Pvt Ltd",
                "PAN: AAACA1234F",
                "Assessment Year: 2025-26",
                "Gross Total Income: INR 5,200,000",
                "Total Tax Paid: INR 1,350,000",
                "Filing Date: 30/10/2025",
                "Acknowledgement Number: 8492049182390"
            ]
        )
        itr_key = f"applications/{app1.id}/itr_synthetic.pdf"
        storage.save_file(itr_bytes, itr_key)
        doc_itr = Document(
            application_id=app1.id,
            doc_type=DocumentType.ITR,
            original_filename="ITR_AY2025-26_Apex.pdf",
            storage_key=itr_key,
            mime_type="application/pdf",
            file_size_bytes=len(itr_bytes),
            sha256_checksum="itr_sample_sha256",
            verification_path=VerificationPath.AUTOMATED,
            status=DocumentStatus.UPLOADED
        )

        # Synthetic CIBIL PDF
        cibil_bytes = generate_synthetic_pdf(
            "TRANSUNION CIBIL COMMERCIAL CREDIT REPORT",
            [
                "## COMMERCIAL ENTITY CREDIT REPORT",
                "Entity Name: Apex Industrial Technologies Pvt Ltd",
                "CIBIL Score: 748",
                "Risk Classification: Prime / Low Probability of Default",
                "Report Date: 15/03/2026",
                "Total Accounts: 3",
                "Overdue Accounts: 0",
                "Overdue Amount: INR 0"
            ]
        )
        cibil_key = f"applications/{app1.id}/cibil_synthetic.pdf"
        storage.save_file(cibil_bytes, cibil_key)
        doc_cibil = Document(
            application_id=app1.id,
            doc_type=DocumentType.CIBIL,
            original_filename="CIBIL_Commercial_Apex.pdf",
            storage_key=cibil_key,
            mime_type="application/pdf",
            file_size_bytes=len(cibil_bytes),
            sha256_checksum="cibil_sample_sha256",
            verification_path=VerificationPath.AUTOMATED,
            status=DocumentStatus.UPLOADED
        )

        # Synthetic Bank Statement PDF
        bank_bytes = generate_synthetic_pdf(
            "STATE BANK OF INDIA - STATEMENT OF ACCOUNT",
            [
                "## COMMERCIAL CURRENT ACCOUNT STATEMENT",
                "Account Name: Apex Industrial Technologies Pvt Ltd",
                "Account Number: 394820194829",
                "IFSC: SBIN0001234",
                "Average Monthly Balance: INR 1,420,000",
                "Total Monthly Credits: INR 4,800,000",
                "Total Monthly Debits: INR 4,100,000",
                "Active EMI Obligation: INR 35,000",
                "Cheque Returns / Bounces: 0"
            ]
        )
        bank_key = f"applications/{app1.id}/bank_synthetic.pdf"
        storage.save_file(bank_bytes, bank_key)
        doc_bank = Document(
            application_id=app1.id,
            doc_type=DocumentType.BANK_STATEMENT,
            original_filename="SBI_CurrentAccount_Statement.pdf",
            storage_key=bank_key,
            mime_type="application/pdf",
            file_size_bytes=len(bank_bytes),
            sha256_checksum="bank_sample_sha256",
            verification_path=VerificationPath.AUTOMATED,
            status=DocumentStatus.UPLOADED
        )

        db.add_all([doc_pan, doc_gst, doc_itr, doc_cibil, doc_bank])
        db.commit()

        # Run document scan pipelines for the 5 seeded docs
        for doc in [doc_pan, doc_gst, doc_itr, doc_cibil, doc_bank]:
            run_document_scan_pipeline(db, doc.id)

        # 7. Starter Knowledge Base Ingestion
        # Policy 1: Company Norms
        norm_text = """# NBFC Master Credit Policy Norms 2026
## Minimum Credit Bureau Score Requirements
All corporate and industrial borrowers must possess a CIBIL Commercial score of not less than 700. Applicants scoring between 650 and 699 are placed in conditional review and require senior underwriter sign-off. Scores below 650 are disqualified.

## Operational Track Record and Vintage
The borrowing entity must have a minimum operational history of 3 continuous financial years backed by verified audited returns.

## Debt-Service Coverage Ratio (DSCR)
A minimum DSCR of 1.25x across the proposed tenure is mandatory for all industrial loan facilities.

## Personal and Corporate Guarantees
Promoters holding 10% or more equity must provide unconditional personal guarantees."""

        ingest_knowledge_document(
            db=db,
            title="NBFC Master Credit Policy Norms 2026",
            category="company_norm",
            industry="ALL",
            version="2026.1",
            effective_date="2026-01-01",
            filename="master_credit_policy_2026.md",
            storage_key="kb/company_norm/master_credit_policy_2026.md",
            raw_text=norm_text
        )

        # Policy 2: Industry Rules (Manufacturing)
        mfg_text = """# Manufacturing Sector Lending Guidelines
## Working Capital & Equipment Finance
Industrial manufacturers operating in precision machining, fabrication, and machinery must maintain an average bank balance of at least 5% of sanctioned facility.

## GST Compliance & Return Verification
The borrower must file GSTR-3B and GSTR-1 returns with zero unrectified tax defaults in the preceding 12 months. Turnover reported in GST returns must reconcile within 10% of Income Tax gross business turnover."""

        ingest_knowledge_document(
            db=db,
            title="Manufacturing Sector Lending Guidelines",
            category="industry_rule",
            industry="MANUFACTURING",
            version="2026.1",
            effective_date="2026-01-01",
            filename="mfg_lending_guidelines.md",
            storage_key="kb/industry_rule/mfg_lending_guidelines.md",
            raw_text=mfg_text
        )

        # Policy 3: Bank Conditions
        bank_cond_text = """# Bank Consortium General Loan Conditions
## Negative List Restrictions
Borrowers with existing non-performing assets (NPA) or active Days Past Due (DPD) exceeding 30 days in the last 12 months are ineligible for fresh term loans.

## Cross-Document Entity Integrity
Entity names, PAN, and corporate identifiers across tax filings, bank statements, and bureau records must demonstrate 100% legal identity concordance."""

        ingest_knowledge_document(
            db=db,
            title="Bank Consortium Loan Conditions",
            category="bank_condition",
            industry="ALL",
            version="2026.1",
            effective_date="2026-01-01",
            filename="bank_consortium_conditions.md",
            storage_key="kb/bank_condition/bank_consortium_conditions.md",
            raw_text=bank_cond_text
        )

        # Policy 4: SRS Document Verification Standards
        srs_text = """# LoanVerify RAG System Requirements Specification (SRS)
## Mandatory Document Verification
All applications must contain 5 mandatory documents: Company PAN, ITR, GST filing, Credit Bureau Report, and Bank Statement. Applications lacking any mandatory document cannot be verified.

## Hard Regulatory Boundary
The AI RAG verification system functions strictly in an advisory recommendation capacity. AI output NEVER approves or disburses loans. Final verification sign-off is restricted to authorized human Loan Officers and Compliance Reviewers."""

        ingest_knowledge_document(
            db=db,
            title="LoanVerify RAG SRS Specification",
            category="srs",
            industry="ALL",
            version="1.0",
            effective_date="2026-01-01",
            filename="loanverify_srs_spec.md",
            storage_key="kb/srs/loanverify_srs_spec.md",
            raw_text=srs_text
        )

        print("Seeding completed successfully!")

    finally:
        db.close()

if __name__ == "__main__":
    seed_database()
