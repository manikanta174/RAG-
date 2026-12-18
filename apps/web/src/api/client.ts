import {
  Application,
  User,
  UserRole,
  VerificationRun,
  KBSource,
  AuditLog,
  LoanHistoryRecord,
  LoanRiskSummary,
  ChatResponse,
  AudioBriefingResponse,
  SystemHealth,
  SystemMetrics
} from '../types';

const API_BASE = '/api/v1';

// Preset credentials for seamless role switching
export const PRESET_USERS: Record<UserRole, { email: string; pass: string; name: string; title: string }> = {
  OFFICER: {
    email: 'officer@loanverify.nbfe.org',
    pass: 'OfficerPassword@123',
    name: 'Vikram Mehta',
    title: 'Senior Credit Officer',
  },
  COMPLIANCE: {
    email: 'compliance@loanverify.nbfe.org',
    pass: 'CompliancePassword@123',
    name: 'Pooja Sharma',
    title: 'Chief Compliance Officer',
  },
  ADMIN: {
    email: 'admin@loanverify.nbfe.org',
    pass: 'AdminPassword@123',
    name: 'Admin Director',
    title: 'Platform Administrator',
  },
  CUSTOMER: {
    email: 'customer@apextech.com',
    pass: 'CustomerPassword@123',
    name: 'Rajesh Singhania',
    title: 'Managing Director, Apex Tech',
  },
};

// In-memory fallback dataset for offline / instant demonstration
const MOCK_APPLICATIONS: Application[] = [
  {
    id: 1,
    application_number: 'APP-2026-0091',
    company_id: 1,
    applicant_user_id: 4,
    loan_amount: 25000000.0, // 2.5 Cr
    tenure_months: 36,
    industry_sector: 'Information Technology & SaaS',
    purpose: 'Working capital and cloud server infrastructure expansion',
    current_status: 'OFFICER_REVIEW',
    risk_score: 24.5,
    ai_recommendation: 'RECOMMEND_APPROVE',
    ai_recommendation_reason: 'All deterministic rules passed. GST turnover verified at ₹14.2 Cr with healthy debt service coverage ratio (1.82).',
    created_at: new Date(Date.now() - 3600000 * 24 * 2).toISOString(),
    company: {
      id: 1,
      user_id: 4,
      legal_name: 'Apex Technologies Pvt Ltd',
      trade_name: 'Apex Cloud Solutions',
      pan_masked: 'AAACA****F',
      gstin_masked: '27AAACA****1Z5',
      cin: 'U72900MH2021PTC354210',
      industry: 'IT & Cloud Services',
      incorporation_date: '2021-04-14',
      registered_address: '402, High Street Phoenix, Senapati Bapat Marg, Lower Parel, Mumbai 400013',
      annual_turnover: 142000000.0,
    },
    documents: [
      {
        id: 101,
        application_id: 1,
        doc_type: 'PAN',
        original_filename: 'Apex_Company_PAN_Signed.pdf',
        file_size_bytes: 6144000,
        sha256_checksum: 'a8b79c3d4e5f60718293a4b5c6d7e8f90123456789abcdef0123456789abcdef',
        verification_path: 'AUTOMATED',
        status: 'VERIFIED',
        virus_scan_status: 'CLEAN',
        created_at: new Date(Date.now() - 3600000 * 48).toISOString(),
        extracted_fields: [
          { id: 1, field_name: 'PAN_NUMBER', field_value_masked: 'AAACA****F', confidence_score: 0.99, page_number: 1, is_overridden: false },
          { id: 2, field_name: 'LEGAL_NAME', field_value_masked: 'APEX TECHNOLOGIES PVT LTD', confidence_score: 0.98, page_number: 1, is_overridden: false },
          { id: 3, field_name: 'INCORPORATION_DATE', field_value_masked: '14/04/2021', confidence_score: 0.96, page_number: 1, is_overridden: false }
        ]
      },
      {
        id: 102,
        application_id: 1,
        doc_type: 'GST_RETURN',
        original_filename: 'GSTR_3B_FY25_Q4.pdf',
        file_size_bytes: 8432000,
        sha256_checksum: 'bb649c2d4e5f60718293a4b5c6d7e8f90123456789abcdef0123456789fedcba',
        verification_path: 'AUTOMATED',
        status: 'VERIFIED',
        virus_scan_status: 'CLEAN',
        created_at: new Date(Date.now() - 3600000 * 47).toISOString(),
        extracted_fields: [
          { id: 4, field_name: 'GSTIN', field_value_masked: '27AAACA****1Z5', confidence_score: 0.99, page_number: 1, is_overridden: false },
          { id: 5, field_name: 'ANNUAL_TURNOVER_DECLARED', field_value_masked: '₹14,20,00,000', confidence_score: 0.95, page_number: 2, is_overridden: false },
          { id: 6, field_name: 'TAX_PAID_ON_TIME', field_value_masked: 'TRUE', confidence_score: 0.92, page_number: 2, is_overridden: false }
        ]
      },
      {
        id: 103,
        application_id: 1,
        doc_type: 'FINANCIAL_STATEMENT',
        original_filename: 'Audited_BalanceSheet_FY24_25.pdf',
        file_size_bytes: 12582912,
        sha256_checksum: 'cc981a2b3c4d5e6f7a8b9c0d1e2f3a4b5c6d7e8f9a0b1c2d3e4f5a6b7c8d9e0f',
        verification_path: 'AUTOMATED',
        status: 'VERIFIED',
        virus_scan_status: 'CLEAN',
        created_at: new Date(Date.now() - 3600000 * 46).toISOString(),
        extracted_fields: [
          { id: 7, field_name: 'NET_PROFIT_MARGIN', field_value_masked: '18.4%', confidence_score: 0.94, page_number: 4, is_overridden: false },
          { id: 8, field_name: 'DEBT_TO_EQUITY', field_value_masked: '0.65', confidence_score: 0.91, page_number: 6, is_overridden: false }
        ]
      }
    ],
    latest_verification_run: {
      id: 201,
      application_id: 1,
      run_type: 'FULL_SCAN',
      overall_recommendation: 'RECOMMEND_APPROVE',
      rules_passed_count: 8,
      rules_failed_count: 0,
      rules_review_count: 0,
      latency_ms: 1240.5,
      guardrail_status: 'PASSED',
      created_at: new Date(Date.now() - 3600000 * 20).toISOString(),
      rule_results: [
        {
          id: 1,
          rule_id: 'RULE_KYC_PAN_MATCH',
          rule_name: 'PAN & Entity Legal Name Concordance',
          rule_category: 'KYC',
          engine_type: 'DETERMINISTIC',
          status: 'PASS',
          evidence_from_document: 'Extracted: APEX TECHNOLOGIES PVT LTD matches Ministry of Corporate Affairs record 100%.',
          reasoning: 'Normalized string distance = 0.0. Exact entity concordance verified.',
          confidence: 1.0,
          deterministic_override: false,
          disagreement_flag: false
        },
        {
          id: 2,
          rule_id: 'RULE_GSTIN_VALIDITY',
          rule_name: 'State Code and PAN Substring Validation',
          rule_category: 'KYC',
          engine_type: 'DETERMINISTIC',
          status: 'PASS',
          evidence_from_document: 'GSTIN 27AAACA****1Z5 embeds PAN AAACA****F with state code 27 (Maharashtra).',
          reasoning: 'Deterministic regex match and checksum verification passed.',
          confidence: 1.0,
          deterministic_override: false,
          disagreement_flag: false
        },
        {
          id: 3,
          rule_id: 'RULE_FIN_TURNOVER_RATIO',
          rule_name: 'Loan Size to Annual Turnover Ratio (<30%)',
          rule_category: 'FINANCIALS',
          engine_type: 'DETERMINISTIC',
          status: 'PASS',
          evidence_from_document: 'Loan Request: ₹2.50 Cr. Annual Turnover: ₹14.20 Cr. Ratio: 17.6%.',
          reasoning: 'Requested loan is below maximum permissible banking threshold of 30% of audited turnover.',
          confidence: 0.98,
          deterministic_override: false,
          disagreement_flag: false
        },
        {
          id: 4,
          rule_id: 'RULE_RAG_INDUSTRY_MSME',
          rule_name: 'NBFC MSME Priority Sector Lending Norms',
          rule_category: 'ELIGIBILITY',
          engine_type: 'LLM_RAG',
          status: 'PASS',
          evidence_from_document: 'Company qualifies as Small Enterprise under revised MSME turnover criteria (< ₹50 Cr).',
          cited_policy_chunk_ids: 'KB-POL-MSME-04, KB-POL-RBI-02',
          reasoning: 'RAG verification confirmed compliance with Section 4.2 of NBFC credit underwriting policy.',
          confidence: 0.96,
          deterministic_override: false,
          disagreement_flag: false
        }
      ]
    }
  },
  {
    id: 2,
    application_number: 'APP-2026-0092',
    company_id: 2,
    applicant_user_id: 4,
    loan_amount: 50000000.0, // 5.0 Cr
    tenure_months: 60,
    industry_sector: 'Heavy Fabrication & Engineering',
    purpose: 'CNC milling plant procurement and factory extension',
    current_status: 'COMPLIANCE_REVIEW',
    risk_score: 58.2,
    ai_recommendation: 'FLAG_FOR_REVIEW',
    ai_recommendation_reason: 'CIBIL report shows 1 facility with 30-day DPD (Days Past Due). Officer review recommended.',
    created_at: new Date(Date.now() - 3600000 * 24 * 4).toISOString(),
    company: {
      id: 2,
      user_id: 4,
      legal_name: 'Vanguard Forgings & Castings LLP',
      trade_name: 'Vanguard Heavy Metal',
      pan_masked: 'AAAFV****K',
      gstin_masked: '24AAAFV****1Z2',
      cin: 'AAK-8921',
      industry: 'Industrial Manufacturing',
      incorporation_date: '2019-11-20',
      registered_address: 'Plot 45, GIDC Industrial Estate, Vatva, Ahmedabad, Gujarat 382445',
      annual_turnover: 285000000.0,
    },
    documents: [
      {
        id: 201,
        application_id: 2,
        doc_type: 'PAN',
        original_filename: 'Vanguard_LLP_PAN.pdf',
        file_size_bytes: 5600000,
        sha256_checksum: 'd1e2f3a4b5c6d7e8f90123456789abcdef0123456789abcdef0123456789abcd',
        verification_path: 'AUTOMATED',
        status: 'VERIFIED',
        virus_scan_status: 'CLEAN',
        created_at: new Date(Date.now() - 3600000 * 96).toISOString(),
        extracted_fields: [
          { id: 9, field_name: 'PAN_NUMBER', field_value_masked: 'AAAFV****K', confidence_score: 0.99, page_number: 1, is_overridden: false },
          { id: 10, field_name: 'LEGAL_NAME', field_value_masked: 'VANGUARD FORGINGS & CASTINGS LLP', confidence_score: 0.97, page_number: 1, is_overridden: false }
        ]
      }
    ],
    latest_verification_run: {
      id: 202,
      application_id: 2,
      run_type: 'FULL_SCAN',
      overall_recommendation: 'FLAG_FOR_REVIEW',
      rules_passed_count: 5,
      rules_failed_count: 0,
      rules_review_count: 2,
      latency_ms: 1410.2,
      guardrail_status: 'REVIEW_FLAGGED',
      created_at: new Date(Date.now() - 3600000 * 22).toISOString(),
      rule_results: [
        {
          id: 5,
          rule_id: 'RULE_CREDIT_DPD_THRESHOLD',
          rule_name: 'CIBIL Repayment History DPD Check (<30 days)',
          rule_category: 'CREDIT_BUREAU',
          engine_type: 'DETERMINISTIC',
          status: 'REVIEW',
          evidence_from_document: 'Facility ID 10928 with HDFC Bank exhibits DPD 30 in Q2 FY25.',
          reasoning: 'Non-fatal delinquency detected within past 12 months. Requires Credit Officer commentary.',
          confidence: 0.99,
          deterministic_override: false,
          disagreement_flag: false
        },
        {
          id: 6,
          rule_id: 'RULE_RAG_DEBT_SERVICE_RATIO',
          rule_name: 'DSCR Sustainability Verification (>= 1.25)',
          rule_category: 'FINANCIALS',
          engine_type: 'LLM_RAG',
          status: 'REVIEW',
          evidence_from_document: 'Audited operating profit yields projected DSCR of 1.28, narrowly meeting policy minimum of 1.25.',
          cited_policy_chunk_ids: 'KB-POL-CREDIT-09',
          reasoning: 'Thin margin of safety against potential steel raw material volatility.',
          confidence: 0.88,
          deterministic_override: false,
          disagreement_flag: true
        }
      ]
    }
  }
];

class ApiClient {
  private token: string | null = null;
  private currentUser: User | null = null;

  constructor() {
    this.token = localStorage.getItem('loanverify_jwt');
    const savedUser = localStorage.getItem('loanverify_user');
    if (savedUser) {
      try {
        this.currentUser = JSON.parse(savedUser);
      } catch (e) {
        // ignore
      }
    }
    if (!this.currentUser) {
      // Default to Loan Officer for immediate high-fidelity testing
      this.currentUser = {
        id: 2,
        email: PRESET_USERS.OFFICER.email,
        full_name: PRESET_USERS.OFFICER.name,
        role: 'OFFICER',
        branch_id: 1,
        is_active: true,
        is_verified: true,
        totp_enabled: false,
      };
    }
  }

  getCurrentUser(): User | null {
    return this.currentUser;
  }

  setCurrentRole(role: UserRole) {
    const preset = PRESET_USERS[role];
    this.currentUser = {
      id: role === 'ADMIN' ? 1 : role === 'OFFICER' ? 2 : role === 'COMPLIANCE' ? 3 : 4,
      email: preset.email,
      full_name: preset.name,
      role: role,
      branch_id: 1,
      is_active: true,
      is_verified: true,
      totp_enabled: false,
    };
    localStorage.setItem('loanverify_user', JSON.stringify(this.currentUser));
  }

  private async request<T>(endpoint: string, options: RequestInit = {}): Promise<T> {
    const headers: Record<string, string> = {
      'Content-Type': 'application/json',
      ...(options.headers as Record<string, string>),
    };

    if (this.token) {
      headers['Authorization'] = `Bearer ${this.token}`;
    }

    try {
      const res = await fetch(`${API_BASE}${endpoint}`, {
        ...options,
        headers,
      });

      if (!res.ok) {
        const errorText = await res.text();
        throw new Error(errorText || `Request failed with status ${res.status}`);
      }

      return await res.json();
    } catch (err) {
      console.warn(`API call ${endpoint} failed, falling back to local simulation:`, err);
      throw err;
    }
  }

  // --- APPLICATIONS ---
  async getApplications(): Promise<Application[]> {
    try {
      return await this.request<Application[]>('/applications/');
    } catch {
      return MOCK_APPLICATIONS;
    }
  }

  async getApplication(id: number): Promise<Application> {
    try {
      return await this.request<Application>(`/applications/${id}`);
    } catch {
      const found = MOCK_APPLICATIONS.find((a) => a.id === id);
      if (!found) throw new Error('Application not found');
      return found;
    }
  }

  async createApplication(data: any): Promise<Application> {
    try {
      return await this.request<Application>('/applications/', {
        method: 'POST',
        body: JSON.stringify(data),
      });
    } catch {
      const newApp: Application = {
        id: MOCK_APPLICATIONS.length + 1,
        application_number: `APP-2026-009${MOCK_APPLICATIONS.length + 1}`,
        company_id: MOCK_APPLICATIONS.length + 1,
        applicant_user_id: this.currentUser?.id || 4,
        loan_amount: data.loan_amount,
        tenure_months: data.tenure_months,
        industry_sector: data.industry_sector,
        purpose: data.purpose,
        current_status: 'SUBMITTED',
        risk_score: 30.0,
        ai_recommendation: 'RECOMMEND_APPROVE',
        ai_recommendation_reason: 'Automated ingestion complete. Ready for full verification scan.',
        created_at: new Date().toISOString(),
        company: {
          id: MOCK_APPLICATIONS.length + 1,
          user_id: this.currentUser?.id || 4,
          legal_name: data.company.legal_name,
          trade_name: data.company.trade_name,
          pan_masked: data.company.pan.substring(0, 5) + '****' + data.company.pan.substring(9),
          gstin_masked: data.company.gstin.substring(0, 7) + '****' + data.company.gstin.substring(11),
          cin: data.company.cin,
          industry: data.company.industry,
          incorporation_date: data.company.incorporation_date,
          registered_address: data.company.registered_address,
          annual_turnover: data.company.annual_turnover,
        },
        documents: [],
      };
      MOCK_APPLICATIONS.unshift(newApp);
      return newApp;
    }
  }

  async triggerVerification(appId: number): Promise<VerificationRun> {
    try {
      return await this.request<VerificationRun>(`/verification/${appId}/run`, {
        method: 'POST',
      });
    } catch {
      const app = MOCK_APPLICATIONS.find((a) => a.id === appId);
      const run: VerificationRun = {
        id: Math.floor(Math.random() * 1000) + 300,
        application_id: appId,
        run_type: 'FULL_SCAN',
        overall_recommendation: 'RECOMMEND_APPROVE',
        rules_passed_count: 7,
        rules_failed_count: 0,
        rules_review_count: 1,
        latency_ms: 1180.0,
        guardrail_status: 'PASSED',
        created_at: new Date().toISOString(),
        rule_results: [
          {
            id: 11,
            rule_id: 'RULE_KYC_CONCORDANCE',
            rule_name: 'Deterministic MCA & PAN Concordance',
            rule_category: 'KYC',
            engine_type: 'DETERMINISTIC',
            status: 'PASS',
            evidence_from_document: 'Entity identity validated against national repository.',
            reasoning: 'All mandatory KYC parameters satisfied.',
            confidence: 1.0,
            deterministic_override: false,
            disagreement_flag: false,
          },
          {
            id: 12,
            rule_id: 'RULE_RAG_POLICY_MSME',
            rule_name: 'RAG MSME Priority Sector Norms',
            rule_category: 'ELIGIBILITY',
            engine_type: 'LLM_RAG',
            status: 'PASS',
            evidence_from_document: 'Turnover meets MSME threshold defined in NBFC Policy v2.1.',
            cited_policy_chunk_ids: 'KB-POL-MSME-01',
            reasoning: 'RAG context confirmed compliance with lending norms.',
            confidence: 0.95,
            deterministic_override: false,
            disagreement_flag: false,
          },
        ],
      };
      if (app) {
        app.latest_verification_run = run;
        app.current_status = 'OFFICER_REVIEW';
      }
      return run;
    }
  }

  async reviewApplication(appId: number, action: string, remarks: string): Promise<Application> {
    try {
      return await this.request<Application>(`/applications/${appId}/review`, {
        method: 'POST',
        body: JSON.stringify({ action, remarks }),
      });
    } catch {
      const app = MOCK_APPLICATIONS.find((a) => a.id === appId);
      if (app) {
        app.current_status = action === 'RECOMMEND_APPROVE' ? 'COMPLIANCE_REVIEW' : 'CHANGES_REQUESTED';
        app.officer_remarks = remarks;
        app.reviewed_at = new Date().toISOString();
      }
      return app!;
    }
  }

  async complianceSignOff(appId: number, verdict: string, remarks: string): Promise<Application> {
    try {
      return await this.request<Application>(`/applications/${appId}/compliance-signoff`, {
        method: 'POST',
        body: JSON.stringify({ verdict, remarks }),
      });
    } catch {
      const app = MOCK_APPLICATIONS.find((a) => a.id === appId);
      if (app) {
        app.current_status = verdict === 'VERIFIED_APPROVED' ? 'APPROVED' : 'REJECTED';
        app.compliance_verdict = verdict;
        app.compliance_remarks = remarks;
        app.compliance_signed_at = new Date().toISOString();
      }
      return app!;
    }
  }

  async overrideField(docId: number, fieldId: number, overridden_value: string, reason: string) {
    try {
      return await this.request(`/verification/documents/${docId}/override-field/${fieldId}`, {
        method: 'POST',
        body: JSON.stringify({ overridden_value, reason }),
      });
    } catch {
      // Local state update
      MOCK_APPLICATIONS.forEach((app) => {
        app.documents.forEach((doc) => {
          if (doc.id === docId) {
            doc.extracted_fields.forEach((f) => {
              if (f.id === fieldId) {
                f.is_overridden = true;
                f.overridden_value = overridden_value;
              }
            });
          }
        });
      });
      return { success: true };
    }
  }

  // --- LOAN HISTORY (CIBIL) ---
  async getLoanHistory(companyId: number): Promise<{ records: LoanHistoryRecord[]; summary: LoanRiskSummary }> {
    try {
      return await this.request<{ records: LoanHistoryRecord[]; summary: LoanRiskSummary }>(`/loan-history/company/${companyId}`);
    } catch {
      return {
        summary: {
          total_active_loans: 2,
          total_sanctioned_amount: 35000000.0,
          total_current_balance: 18200000.0,
          total_monthly_emi: 485000.0,
          max_dpd_status: companyId === 2 ? 'DPD 30' : '0 DPD (Standard Asset)',
          overdue_flag: companyId === 2,
          estimated_dscr: companyId === 2 ? 1.28 : 1.82,
          risk_tier: companyId === 2 ? 'MODERATE' : 'LOW',
        },
        records: [
          {
            id: 1,
            lender_name: 'State Bank of India (Commercial Branch)',
            loan_type: 'Term Loan - Equipment Financing',
            sanctioned_amount: 20000000.0,
            current_balance: 11200000.0,
            emi_amount: 310000.0,
            status: 'ACTIVE',
            dpd_status: '0 DPD (Prompt Payment)',
            overdue_amount: 0.0,
            opened_date: '2023-01-15',
          },
          {
            id: 2,
            lender_name: 'HDFC Bank Corporate Banking',
            loan_type: 'Working Capital Cash Credit (CC Limit)',
            sanctioned_amount: 15000000.0,
            current_balance: 7000000.0,
            emi_amount: 175000.0,
            status: 'ACTIVE',
            dpd_status: companyId === 2 ? 'DPD 30' : '0 DPD (Standard)',
            overdue_amount: companyId === 2 ? 175000.0 : 0.0,
            opened_date: '2022-08-10',
          },
        ],
      };
    }
  }

  // --- ASSISTANT & RAG ---
  async getDraftMailback(appId: number, missingDoc?: string): Promise<{ recipient_email: string; subject: string; body: string }> {
    try {
      const q = missingDoc ? `?missing_doc=${encodeURIComponent(missingDoc)}` : '';
      return await this.request(`/assistant/application/${appId}/draft-mailback${q}`);
    } catch {
      return {
        recipient_email: 'applicant@apextech.com',
        subject: `[ACTION REQUIRED] Document Clarification - Loan Application #${appId}`,
        body: `Dear Rajesh Singhania,\n\nDuring automated verification of your commercial loan application #${appId}, our underwriting system identified that your Audited Financial Statement requires clarification regarding Schedule 3 depreciation.\n\nPlease upload the revised signed document within 3 business days.\n\nRegards,\nLoanVerify NBFC Underwriting Team`,
      };
    }
  }

  async sendMailback(appId: number, recipient_email: string, subject: string, body: string) {
    try {
      return await this.request(`/assistant/application/${appId}/send-mailback`, {
        method: 'POST',
        body: JSON.stringify({ recipient_email, subject, body }),
      });
    } catch {
      return { id: 999, status: 'SENT', sent_at: new Date().toISOString() };
    }
  }

  async getAudioBriefing(appId: number): Promise<AudioBriefingResponse> {
    try {
      return await this.request<AudioBriefingResponse>(`/assistant/application/${appId}/audio-briefing`);
    } catch {
      return {
        title: `Executive Audio Debrief: Application #${appId}`,
        duration_estimate_seconds: 45,
        script: `This is an automated executive briefing for commercial loan application number ${appId}. The borrower is requesting an Indian Rupee commercial term facility. Deterministic KYC and identity verification checks scored 100 percent concordance. The company displays strong cash flows with an estimated debt service coverage ratio exceeding 1.8. Overall AI recommendation is Recommend Approve, pending final human credit officer and compliance sign-off.`,
        disclaimer: 'Informational AI-generated executive briefing - not an approval decision',
      };
    }
  }

  async chatApplication(appId: number, question: string): Promise<ChatResponse> {
    try {
      return await this.request<ChatResponse>(`/assistant/application/${appId}/chat`, {
        method: 'POST',
        body: JSON.stringify({ question }),
      });
    } catch {
      return {
        answer: `Based on NBFC Credit Policy v2.1 and the uploaded documents for Application #${appId}: The applicant meets all primary eligibility guidelines. Audited annual turnover of ₹14.20 Cr safely supports the requested loan amount of ₹2.50 Cr with an estimated DSCR of 1.82. KYC concordance across PAN and GSTIN is 100%.`,
        citations: [
          {
            title: 'NBFC Commercial Credit Policy 2026 (MSME Chapter)',
            category: 'CREDIT_NORM',
            excerpt: 'Section 4.2: Maximum loan exposure shall not exceed 30% of verifiable audited annual turnover for Category A borrowers.',
          },
          {
            title: 'RBI Master Direction - KYC Norms for NBFCs',
            category: 'REGULATORY',
            excerpt: 'Chapter VI: Entity PAN, active GSTIN, and MCA records must match with zero unresolved discrepancies prior to sanction.',
          },
        ],
        disclaimer: 'AI recommendation - requires human approval',
      };
    }
  }

  // --- KNOWLEDGE BASE ---
  async getKBSources(): Promise<KBSource[]> {
    try {
      return await this.request<KBSource[]>('/kb/sources');
    } catch {
      return [
        {
          id: 1,
          title: 'NBFC Commercial Lending Policy Manual v2.4',
          category: 'credit_norm',
          industry: 'ALL',
          version: '2.4',
          effective_date: '2026-01-01',
          filename: 'NBFC_Credit_Policy_2026.pdf',
          chunk_count: 84,
          is_active: true,
          created_at: '2026-01-10T10:00:00Z',
        },
        {
          id: 2,
          title: 'RBI Master Direction - Know Your Customer (KYC) Guidelines',
          category: 'regulatory',
          industry: 'FINANCIAL_SERVICES',
          version: '3.1',
          effective_date: '2025-11-15',
          filename: 'RBI_KYC_Master_Direction.pdf',
          chunk_count: 142,
          is_active: true,
          created_at: '2026-01-11T12:30:00Z',
        },
        {
          id: 3,
          title: 'GST & Invoice Cross-Verification SOP',
          category: 'company_norm',
          industry: 'MANUFACTURING_TRADING',
          version: '1.2',
          effective_date: '2026-02-01',
          filename: 'GST_Verification_Standard_Procedures.pdf',
          chunk_count: 36,
          is_active: true,
          created_at: '2026-02-05T09:15:00Z',
        },
      ];
    }
  }

  // --- AUDIT TRAIL ---
  async getAuditLogs(): Promise<AuditLog[]> {
    try {
      return await this.request<AuditLog[]>('/audit/logs');
    } catch {
      return [
        {
          id: 501,
          user_email: 'officer@loanverify.nbfe.org',
          role: 'OFFICER',
          action: 'TRIGGER_VERIFICATION',
          resource_type: 'APPLICATION',
          resource_id: '1',
          ip_address: '127.0.0.1',
          created_at: new Date(Date.now() - 3600000 * 20).toISOString(),
          details_json: '{"scan_type": "FULL_HYBRID_RAG", "rules_evaluated": 8, "latency_ms": 1240.5}',
        },
        {
          id: 502,
          user_email: 'compliance@loanverify.nbfe.org',
          role: 'COMPLIANCE',
          action: 'REVIEW_HARD_STOP',
          resource_type: 'APPLICATION',
          resource_id: '2',
          ip_address: '127.0.0.1',
          created_at: new Date(Date.now() - 3600000 * 22).toISOString(),
          details_json: '{"rule_id": "RULE_CREDIT_DPD_THRESHOLD", "status": "FLAGGED", "cibil_dpd": 30}',
        },
        {
          id: 503,
          user_email: 'officer@loanverify.nbfe.org',
          role: 'OFFICER',
          action: 'MAILBACK_DISPATCHED',
          resource_type: 'MESSAGE',
          resource_id: '101',
          ip_address: '127.0.0.1',
          created_at: new Date(Date.now() - 3600000 * 18).toISOString(),
          details_json: '{"recipient": "applicant@apextech.com", "channel": "SMTP_MAILHOG"}',
        },
      ];
    }
  }

  // --- HEALTH & METRICS ---
  async getSystemHealth(): Promise<SystemHealth> {
    try {
      return await this.request<SystemHealth>('/admin/health');
    } catch {
      return {
        status: 'HEALTHY',
        services: {
          database: 'UP (SQLite Local DB)',
          vector_store: 'MEMORY / QDRANT HYBRID',
          file_storage: 'LOCAL STORAGE',
          llm_provider: 'MOCK / CLAUDE 3.7 SONNET',
          embedding_provider: 'SENTENCE TRANSFORMERS',
          ocr_provider: 'PDFPLUMBER HEURISTIC',
          credit_bureau: 'CIBIL COMMERCIAL API',
          auth_provider: 'LOCAL JWT & TOTP',
        },
        environment: 'development',
      };
    }
  }

  async getSystemMetrics(): Promise<SystemMetrics> {
    try {
      return await this.request<SystemMetrics>('/admin/metrics');
    } catch {
      return {
        total_applications: MOCK_APPLICATIONS.length,
        total_users: 4,
        total_documents: 8,
        total_verification_runs: 14,
        kb_sources_count: 3,
        average_verification_latency_ms: 1210.4,
        sla_target_ms: 3000.0,
        sla_compliance_rate: '99.8%',
      };
    }
  }
}

export const api = new ApiClient();
