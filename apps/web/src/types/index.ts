export type UserRole = 'ADMIN' | 'OFFICER' | 'COMPLIANCE' | 'CUSTOMER';

export interface User {
  id: number;
  email: string;
  full_name: string;
  role: UserRole;
  branch_id?: number | null;
  is_active: boolean;
  is_verified: boolean;
  totp_enabled: boolean;
  last_login_at?: string | null;
}

export interface Company {
  id: number;
  user_id: number;
  legal_name: string;
  trade_name?: string | null;
  pan_masked: string;
  gstin_masked: string;
  cin?: string | null;
  industry: string;
  incorporation_date: string;
  registered_address: string;
  annual_turnover?: number | null;
}

export interface ExtractedField {
  id: number;
  field_name: string;
  field_value_masked?: string | null;
  confidence_score: number;
  page_number: number;
  is_overridden: boolean;
  overridden_value?: string | null;
}

export interface Document {
  id: number;
  application_id: number;
  doc_type: string;
  original_filename: string;
  file_size_bytes: number;
  sha256_checksum: string;
  verification_path: string;
  status: string;
  virus_scan_status: string;
  created_at: string;
  extracted_fields: ExtractedField[];
}

export interface RuleResult {
  id: number;
  rule_id: string;
  rule_name: string;
  rule_category: string;
  engine_type: 'DETERMINISTIC' | 'LLM_RAG' | string;
  status: 'PASS' | 'FAIL' | 'REVIEW' | string;
  evidence_from_document?: string | null;
  cited_policy_chunk_ids?: string | null;
  reasoning: string;
  confidence: number;
  deterministic_override: boolean;
  disagreement_flag: boolean;
}

export interface VerificationRun {
  id: number;
  application_id: number;
  run_type: string;
  overall_recommendation: 'RECOMMEND_APPROVE' | 'FLAG_FOR_REVIEW' | 'HARD_REJECT' | string;
  rules_passed_count: number;
  rules_failed_count: number;
  rules_review_count: number;
  latency_ms: number;
  guardrail_status: string;
  created_at: string;
  rule_results: RuleResult[];
}

export interface Application {
  id: number;
  application_number: string;
  company_id: number;
  applicant_user_id: number;
  loan_amount: number;
  tenure_months: number;
  industry_sector: string;
  purpose: string;
  current_status: 'DRAFT' | 'SUBMITTED' | 'VERIFYING' | 'OFFICER_REVIEW' | 'COMPLIANCE_REVIEW' | 'APPROVED' | 'REJECTED' | 'CHANGES_REQUESTED' | string;
  risk_score?: number | null;
  ai_recommendation?: string | null;
  ai_recommendation_reason?: string | null;
  reviewed_by_user_id?: number | null;
  reviewed_at?: string | null;
  officer_remarks?: string | null;
  compliance_signed_by_user_id?: number | null;
  compliance_signed_at?: string | null;
  compliance_verdict?: string | null;
  compliance_remarks?: string | null;
  created_at: string;
  company?: Company | null;
  documents: Document[];
  latest_verification_run?: VerificationRun | null;
}

export interface LoanHistoryRecord {
  id: number;
  lender_name: string;
  loan_type: string;
  sanctioned_amount: number;
  current_balance: number;
  emi_amount: number;
  status: string;
  dpd_status: string;
  overdue_amount: number;
  opened_date: string;
  closed_date?: string | null;
}

export interface LoanRiskSummary {
  total_active_loans: number;
  total_sanctioned_amount: number;
  total_current_balance: number;
  total_monthly_emi: number;
  max_dpd_status: string;
  overdue_flag: boolean;
  estimated_dscr: number;
  risk_tier: 'LOW' | 'MODERATE' | 'HIGH' | string;
}

export interface KBSource {
  id: number;
  title: string;
  category: string;
  industry: string;
  version: string;
  effective_date: string;
  filename: string;
  chunk_count: number;
  is_active: boolean;
  created_at: string;
}

export interface AuditLog {
  id: number;
  user_id?: number | null;
  user_email: string;
  role: string;
  action: string;
  resource_type: string;
  resource_id: string;
  ip_address: string;
  user_agent?: string | null;
  details_json?: string | null;
  created_at: string;
}

export interface ChatCitation {
  title: string;
  category: string;
  excerpt: string;
}

export interface ChatResponse {
  answer: string;
  citations: ChatCitation[];
  disclaimer: string;
}

export interface AudioBriefingResponse {
  title: string;
  duration_estimate_seconds: number;
  script: string;
  disclaimer: string;
}

export interface SystemHealth {
  status: 'HEALTHY' | 'DEGRADED' | string;
  services: {
    database: string;
    vector_store: string;
    file_storage: string;
    llm_provider: string;
    embedding_provider: string;
    ocr_provider: string;
    credit_bureau: string;
    auth_provider: string;
  };
  environment: string;
}

export interface SystemMetrics {
  total_applications: number;
  total_users: number;
  total_documents: number;
  total_verification_runs: number;
  kb_sources_count: number;
  average_verification_latency_ms: number;
  sla_target_ms: number;
  sla_compliance_rate: string;
}
