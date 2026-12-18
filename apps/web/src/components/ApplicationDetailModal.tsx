import React, { useState, useEffect } from 'react';
import { Application, User, ExtractedField, LoanHistoryRecord, LoanRiskSummary, ChatCitation } from '../types';
import { api } from '../api/client';
import {
  ShieldCheckIcon,
  SparklesIcon,
  FileTextIcon,
  CheckCircleIcon,
  AlertTriangleIcon,
  XCircleIcon,
  Volume2Icon,
  VolumeXIcon,
  SendIcon,
  RefreshCwIcon,
  LayersIcon,
  ClockIcon,
  EyeIcon,
  ChevronRightIcon
} from './Icons';

interface ApplicationDetailModalProps {
  application: Application;
  currentUser: User | null;
  onClose: () => void;
  onRefresh: () => void;
}

export const ApplicationDetailModal: React.FC<ApplicationDetailModalProps> = ({
  application: initialApp,
  currentUser,
  onClose,
  onRefresh,
}) => {
  const [app, setApp] = useState<Application>(initialApp);
  const [activeSubTab, setActiveSubTab] = useState<'rules' | 'documents' | 'cibil' | 'copilot'>('rules');
  const [isScanning, setIsScanning] = useState(false);
  const [ruleCategoryFilter, setRuleCategoryFilter] = useState<string>('ALL');

  // Override field state
  const [overrideModal, setOverrideModal] = useState<{ docId: number; field: ExtractedField } | null>(null);
  const [overrideValue, setOverrideValue] = useState('');
  const [overrideReason, setOverrideReason] = useState('');

  // Credit Bureau state
  const [loanHistory, setLoanHistory] = useState<{ records: LoanHistoryRecord[]; summary: LoanRiskSummary } | null>(null);

  // Copilot Chat state
  const [chatQuestion, setChatQuestion] = useState('');
  const [chatMessages, setChatMessages] = useState<Array<{ sender: 'user' | 'assistant'; text: string; citations?: ChatCitation[] }>>([
    {
      sender: 'assistant',
      text: `Hello! I am your AI Underwriting Copilot for Application #${initialApp.application_number}. I have indexed the applicant's MCA data, GST filings, and the NBFC Credit Policy KB. Ask me anything about policy compliance, ratios, or document anomalies.`,
    }
  ]);
  const [chatLoading, setChatLoading] = useState(false);

  // Mailback state
  const [mailbackRecipient, setMailbackRecipient] = useState('applicant@apextech.com');
  const [mailbackSubject, setMailbackSubject] = useState('');
  const [mailbackBody, setMailbackBody] = useState('');
  const [mailbackSent, setMailbackSent] = useState(false);

  // Audio Briefing state
  const [audioScript, setAudioScript] = useState<string | null>(null);
  const [isPlayingAudio, setIsPlayingAudio] = useState(false);
  const [audioLoading, setAudioLoading] = useState(false);

  // Decision Remarks
  const [officerRemarks, setOfficerRemarks] = useState('');
  const [complianceRemarks, setComplianceRemarks] = useState('');

  // Fetch initial extra data
  useEffect(() => {
    if (app.company_id) {
      api.getLoanHistory(app.company_id).then(setLoanHistory).catch(console.error);
    }
    // Load default mailback draft
    api.getDraftMailback(app.id).then((draft) => {
      setMailbackRecipient(draft.recipient_email);
      setMailbackSubject(draft.subject);
      setMailbackBody(draft.body);
    }).catch(console.error);
  }, [app.id, app.company_id]);

  // Trigger full verification run
  const handleTriggerScan = async () => {
    setIsScanning(true);
    try {
      const run = await api.triggerVerification(app.id);
      setApp((prev) => ({
        ...prev,
        latest_verification_run: run,
        current_status: 'OFFICER_REVIEW',
      }));
      onRefresh();
    } catch (err) {
      console.error('Scan error:', err);
    } finally {
      setIsScanning(false);
    }
  };

  // Submit Field Override
  const handleSaveOverride = async () => {
    if (!overrideModal || !overrideValue || !overrideReason) return;
    try {
      await api.overrideField(overrideModal.docId, overrideModal.field.id, overrideValue, overrideReason);
      setApp((prev) => {
        const nextDocs = prev.documents.map((doc) => {
          if (doc.id === overrideModal.docId) {
            return {
              ...doc,
              extracted_fields: doc.extracted_fields.map((f) => {
                if (f.id === overrideModal.field.id) {
                  return { ...f, is_overridden: true, overridden_value: overrideValue };
                }
                return f;
              }),
            };
          }
          return doc;
        });
        return { ...prev, documents: nextDocs };
      });
      setOverrideModal(null);
      setOverrideValue('');
      setOverrideReason('');
      onRefresh();
    } catch (e) {
      console.error(e);
    }
  };

  // Chat message submit
  const handleSendMessage = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!chatQuestion.trim() || chatLoading) return;
    const q = chatQuestion.trim();
    setChatQuestion('');
    setChatMessages((prev) => [...prev, { sender: 'user', text: q }]);
    setChatLoading(true);

    try {
      const resp = await api.chatApplication(app.id, q);
      setChatMessages((prev) => [
        ...prev,
        { sender: 'assistant', text: resp.answer, citations: resp.citations }
      ]);
    } catch (err) {
      setChatMessages((prev) => [
        ...prev,
        { sender: 'assistant', text: 'Error contacting AI assistant. Please ensure the backend is running.' }
      ]);
    } finally {
      setChatLoading(false);
    }
  };

  // Handle Mailback Dispatch
  const handleSendMailback = async () => {
    if (!mailbackBody) return;
    try {
      await api.sendMailback(app.id, mailbackRecipient, mailbackSubject, mailbackBody);
      setMailbackSent(true);
      setTimeout(() => setMailbackSent(false), 4000);
    } catch (err) {
      console.error(err);
    }
  };

  // Audio Speech Synthesis
  const handlePlayAudioBriefing = async () => {
    if (isPlayingAudio) {
      window.speechSynthesis.cancel();
      setIsPlayingAudio(false);
      return;
    }

    if (!audioScript) {
      setAudioLoading(true);
      try {
        const res = await api.getAudioBriefing(app.id);
        setAudioScript(res.script);
        playSpeech(res.script);
      } catch (err) {
        console.error(err);
      } finally {
        setAudioLoading(false);
      }
    } else {
      playSpeech(audioScript);
    }
  };

  const playSpeech = (text: string) => {
    window.speechSynthesis.cancel();
    const utterance = new SpeechSynthesisUtterance(text);
    utterance.rate = 1.0;
    utterance.pitch = 1.0;
    utterance.onend = () => setIsPlayingAudio(false);
    utterance.onerror = () => setIsPlayingAudio(false);
    window.speechSynthesis.speak(utterance);
    setIsPlayingAudio(true);
  };

  // Officer Review action
  const handleOfficerReview = async (action: string) => {
    try {
      const updated = await api.reviewApplication(app.id, action, officerRemarks || 'Officer verification completed.');
      setApp(updated);
      onRefresh();
    } catch (e) {
      console.error(e);
    }
  };

  // Compliance Sign-off action
  const handleComplianceSignoff = async (verdict: string) => {
    try {
      const updated = await api.complianceSignOff(app.id, verdict, complianceRemarks || 'Compliance review verified and signed.');
      setApp(updated);
      onRefresh();
    } catch (e) {
      console.error(e);
    }
  };

  const run = app.latest_verification_run;
  const filteredRules = (run?.rule_results || []).filter((r) => {
    if (ruleCategoryFilter === 'ALL') return true;
    return r.rule_category.toUpperCase() === ruleCategoryFilter;
  });

  return (
    <div style={{
      position: 'fixed',
      top: 0,
      left: 0,
      right: 0,
      bottom: 0,
      backgroundColor: 'rgba(7, 10, 19, 0.85)',
      backdropFilter: 'blur(12px)',
      zIndex: 200,
      display: 'flex',
      alignItems: 'center',
      justifyContent: 'center',
      padding: '24px'
    }}>
      <div className="glass-panel animate-fade-in" style={{
        width: '100%',
        maxWidth: '1280px',
        maxHeight: '92vh',
        display: 'flex',
        flexDirection: 'column',
        overflow: 'hidden',
        boxShadow: 'var(--shadow-lg)'
      }}>
        {/* Header Bar */}
        <div style={{
          padding: '20px 28px',
          borderBottom: '1px solid var(--border-subtle)',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          background: 'rgba(15, 23, 42, 0.6)'
        }}>
          <div>
            <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
              <span style={{ fontSize: '1.4rem', fontWeight: 800, fontFamily: 'var(--font-heading)' }}>
                {app.application_number}
              </span>
              <span className="badge badge-indigo">
                {app.industry_sector}
              </span>
              <span className={`badge ${
                app.current_status === 'APPROVED' ? 'badge-success' :
                app.current_status === 'COMPLIANCE_REVIEW' ? 'badge-warning' :
                app.current_status === 'OFFICER_REVIEW' ? 'badge-info' : 'badge-neutral'
              }`}>
                {app.current_status.replace('_', ' ')}
              </span>
            </div>
            <p style={{ margin: '4px 0 0 0', color: 'var(--text-secondary)', fontSize: '0.85rem' }}>
              <strong style={{ color: 'var(--text-primary)' }}>{app.company?.legal_name}</strong> &bull; PAN: {app.company?.pan_masked} &bull; GSTIN: {app.company?.gstin_masked}
            </p>
          </div>

          <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
            <button
              id="btn-trigger-scan"
              className="btn btn-outline-primary"
              onClick={handleTriggerScan}
              disabled={isScanning}
              style={{ fontSize: '0.8rem', padding: '6px 14px' }}
            >
              <RefreshCwIcon size={14} className={isScanning ? 'pulse-indicator' : ''} />
              {isScanning ? 'Running Hybrid RAG Scan...' : 'Trigger Re-Scan'}
            </button>

            <button
              id="btn-close-modal"
              className="btn btn-secondary"
              onClick={onClose}
              style={{ padding: '6px 12px', fontSize: '1rem', border: 'none', background: 'rgba(255, 255, 255, 0.05)' }}
            >
              ✕
            </button>
          </div>
        </div>

        {/* Regulatory Hard Boundary Banner */}
        <div style={{
          padding: '10px 28px',
          background: 'linear-gradient(90deg, rgba(99, 102, 241, 0.12) 0%, rgba(6, 182, 212, 0.08) 100%)',
          borderBottom: '1px solid var(--border-subtle)',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          fontSize: '0.8rem'
        }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px', color: '#cbd5e1' }}>
            <SparklesIcon size={16} className="text-accent" />
            <span>
              <strong>Regulatory AI Governance Notice:</strong> AI output is an automated recommendation only. Final sanction and disbursement legally require authorized human officer sign-off.
            </span>
          </div>

          <div style={{ display: 'flex', alignItems: 'center', gap: '16px' }}>
            {run && (
              <span style={{ color: 'var(--text-muted)' }}>
                RAG Engine Latency: <strong style={{ color: '#38bdf8' }}>{run.latency_ms.toFixed(1)} ms</strong>
              </span>
            )}
            <span className={`badge ${
              run?.overall_recommendation === 'RECOMMEND_APPROVE' ? 'badge-success' :
              run?.overall_recommendation === 'FLAG_FOR_REVIEW' ? 'badge-warning' : 'badge-danger'
            }`} style={{ fontSize: '0.7rem' }}>
              {run?.overall_recommendation?.replace(/_/g, ' ') || 'AWAITING SCAN'}
            </span>
          </div>
        </div>

        {/* Navigation Tabs */}
        <div style={{
          padding: '0 28px',
          display: 'flex',
          gap: '24px',
          borderBottom: '1px solid var(--border-subtle)',
          background: 'rgba(0, 0, 0, 0.2)'
        }}>
          {[
            { id: 'rules', label: '1. Policy Rules Matrix', icon: ShieldCheckIcon, count: run?.rule_results?.length || 0 },
            { id: 'documents', label: '2. Documents & OCR Scrutiny', icon: FileTextIcon, count: app.documents?.length || 0 },
            { id: 'cibil', label: '3. Credit Bureau (CIBIL)', icon: LayersIcon, count: loanHistory?.records?.length || 0 },
            { id: 'copilot', label: '4. AI Copilot & Mailback', icon: SparklesIcon, count: null },
          ].map((tab) => {
            const Icon = tab.icon;
            const active = activeSubTab === tab.id;
            return (
              <button
                key={tab.id}
                id={`modal-tab-${tab.id}`}
                onClick={() => setActiveSubTab(tab.id as any)}
                style={{
                  padding: '14px 4px',
                  background: 'none',
                  border: 'none',
                  borderBottom: active ? '2px solid var(--accent-primary)' : '2px solid transparent',
                  color: active ? 'var(--text-primary)' : 'var(--text-muted)',
                  fontWeight: active ? 600 : 500,
                  fontSize: '0.875rem',
                  display: 'flex',
                  alignItems: 'center',
                  gap: '8px',
                  cursor: 'pointer',
                  transition: 'all 0.2s ease'
                }}
              >
                <Icon size={16} />
                {tab.label}
                {tab.count !== null && (
                  <span style={{
                    fontSize: '0.7rem',
                    background: active ? 'rgba(99, 102, 241, 0.25)' : 'rgba(255, 255, 255, 0.05)',
                    padding: '2px 6px',
                    borderRadius: '999px',
                    color: active ? 'var(--text-accent)' : 'var(--text-muted)'
                  }}>
                    {tab.count}
                  </span>
                )}
              </button>
            );
          })}
        </div>

        {/* Modal Body / Tab Content */}
        <div style={{ flex: 1, overflowY: 'auto', padding: '24px 28px' }}>
          {/* TAB 1: RULES MATRIX */}
          {activeSubTab === 'rules' && (
            <div>
              {/* Category Filter Pills */}
              <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '16px' }}>
                <div style={{ display: 'flex', gap: '8px' }}>
                  {['ALL', 'KYC', 'FINANCIALS', 'CREDIT_BUREAU', 'ELIGIBILITY'].map((cat) => (
                    <button
                      key={cat}
                      onClick={() => setRuleCategoryFilter(cat)}
                      style={{
                        padding: '4px 12px',
                        borderRadius: '20px',
                        border: '1px solid',
                        borderColor: ruleCategoryFilter === cat ? 'var(--accent-primary)' : 'var(--border-subtle)',
                        background: ruleCategoryFilter === cat ? 'rgba(99, 102, 241, 0.2)' : 'transparent',
                        color: ruleCategoryFilter === cat ? 'var(--text-primary)' : 'var(--text-muted)',
                        fontSize: '0.75rem',
                        cursor: 'pointer',
                        fontWeight: 600
                      }}
                    >
                      {cat.replace('_', ' ')}
                    </button>
                  ))}
                </div>

                <div style={{ fontSize: '0.8rem', color: 'var(--text-muted)' }}>
                  Total Evaluated: <strong>{filteredRules.length}</strong> rules
                </div>
              </div>

              {/* Rules Cards List */}
              <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
                {filteredRules.map((rule) => (
                  <div
                    key={rule.id}
                    className="glass-card"
                    style={{
                      padding: '16px 20px',
                      borderLeft: `4px solid ${
                        rule.status === 'PASS' ? '#10b981' :
                        rule.status === 'REVIEW' ? '#f59e0b' : '#f43f5e'
                      }`,
                    }}
                  >
                    <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '8px' }}>
                      <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
                        <span style={{ fontSize: '0.95rem', fontWeight: 700, color: 'var(--text-primary)' }}>
                          {rule.rule_name}
                        </span>
                        <span style={{ fontSize: '0.75rem', color: 'var(--text-muted)', fontFamily: 'monospace' }}>
                          [{rule.rule_id}]
                        </span>
                        <span className={`badge ${rule.engine_type === 'DETERMINISTIC' ? 'badge-neutral' : 'badge-indigo'}`} style={{ fontSize: '0.65rem' }}>
                          {rule.engine_type}
                        </span>
                      </div>

                      <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
                        <span style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>
                          Confidence: <strong>{(rule.confidence * 100).toFixed(0)}%</strong>
                        </span>
                        <span className={`badge ${
                          rule.status === 'PASS' ? 'badge-success' :
                          rule.status === 'REVIEW' ? 'badge-warning' : 'badge-danger'
                        }`}>
                          {rule.status}
                        </span>
                      </div>
                    </div>

                    <p style={{ margin: '0 0 8px 0', fontSize: '0.85rem', color: 'var(--text-secondary)' }}>
                      <strong>Evidence:</strong> {rule.evidence_from_document || 'Evaluated against primary application parameters.'}
                    </p>

                    <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', fontSize: '0.78rem', color: 'var(--text-muted)', background: 'rgba(0, 0, 0, 0.25)', padding: '6px 12px', borderRadius: '6px' }}>
                      <div>
                        <strong>Reasoning:</strong> {rule.reasoning}
                      </div>
                      {rule.cited_policy_chunk_ids && (
                        <div style={{ color: '#38bdf8' }}>
                          Policy Source: <strong>{rule.cited_policy_chunk_ids}</strong>
                        </div>
                      )}
                    </div>
                  </div>
                ))}

                {filteredRules.length === 0 && (
                  <div style={{ textAlign: 'center', padding: '40px', color: 'var(--text-muted)' }}>
                    No rule evaluations match this category.
                  </div>
                )}
              </div>
            </div>
          )}

          {/* TAB 2: DOCUMENTS & OCR EXTRACTION */}
          {activeSubTab === 'documents' && (
            <div>
              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(360px, 1fr))', gap: '16px' }}>
                {app.documents.map((doc) => (
                  <div key={doc.id} className="glass-card" style={{ padding: '18px' }}>
                    <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '12px' }}>
                      <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                        <FileTextIcon size={18} className="text-accent" />
                        <div>
                          <div style={{ fontWeight: 700, fontSize: '0.9rem' }}>{doc.doc_type}</div>
                          <div style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>{doc.original_filename}</div>
                        </div>
                      </div>
                      <span className="badge badge-success" style={{ fontSize: '0.65rem' }}>
                        {doc.virus_scan_status}
                      </span>
                    </div>

                    <div style={{ fontSize: '0.75rem', color: 'var(--text-muted)', marginBottom: '14px', background: 'rgba(0, 0, 0, 0.2)', padding: '6px 10px', borderRadius: '4px' }}>
                      <div>Size: {(doc.file_size_bytes / (1024 * 1024)).toFixed(2)} MB &bull; SHA-256: {doc.sha256_checksum.substring(0, 16)}...</div>
                    </div>

                    {/* Extracted Fields */}
                    <div style={{ borderTop: '1px solid var(--border-subtle)', paddingTop: '10px' }}>
                      <div style={{ fontSize: '0.75rem', color: 'var(--text-muted)', fontWeight: 600, textTransform: 'uppercase', marginBottom: '8px' }}>
                        Extracted Data Points:
                      </div>
                      <div style={{ display: 'flex', flexDirection: 'column', gap: '6px' }}>
                        {doc.extracted_fields.map((f) => (
                          <div
                            key={f.id}
                            style={{
                              display: 'flex',
                              alignItems: 'center',
                              justifyContent: 'space-between',
                              fontSize: '0.8rem',
                              padding: '6px 8px',
                              background: f.is_overridden ? 'rgba(245, 158, 11, 0.1)' : 'rgba(255, 255, 255, 0.02)',
                              borderRadius: '4px',
                              border: f.is_overridden ? '1px solid rgba(245, 158, 11, 0.3)' : '1px solid transparent'
                            }}
                          >
                            <div>
                              <div style={{ fontWeight: 600, color: 'var(--text-secondary)' }}>{f.field_name}</div>
                              <div style={{ color: 'var(--text-primary)', fontWeight: 500 }}>
                                {f.is_overridden ? f.overridden_value : f.field_value_masked}
                                {f.is_overridden && <span style={{ fontSize: '0.7rem', color: '#fbbf24', marginLeft: '6px' }}>(Overridden)</span>}
                              </div>
                            </div>

                            <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                              <span style={{ fontSize: '0.7rem', color: 'var(--text-muted)' }}>
                                {(f.confidence_score * 100).toFixed(0)}% (p.{f.page_number})
                              </span>
                              <button
                                onClick={() => {
                                  setOverrideModal({ docId: doc.id, field: f });
                                  setOverrideValue(f.field_value_masked || '');
                                }}
                                style={{
                                  background: 'none',
                                  border: 'none',
                                  color: 'var(--text-accent)',
                                  cursor: 'pointer',
                                  fontSize: '0.75rem',
                                  textDecoration: 'underline'
                                }}
                              >
                                Override
                              </button>
                            </div>
                          </div>
                        ))}
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* TAB 3: CIBIL & PREVIOUS LOAN HISTORY */}
          {activeSubTab === 'cibil' && loanHistory && (
            <div>
              {/* Summary Cards */}
              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: '16px', marginBottom: '24px' }}>
                <div className="glass-card" style={{ padding: '16px' }}>
                  <div style={{ fontSize: '0.75rem', color: 'var(--text-muted)', textTransform: 'uppercase' }}>Active Facilities</div>
                  <div style={{ fontSize: '1.4rem', fontWeight: 800, marginTop: '4px', color: 'var(--text-primary)' }}>
                    {loanHistory.summary.total_active_loans}
                  </div>
                </div>

                <div className="glass-card" style={{ padding: '16px' }}>
                  <div style={{ fontSize: '0.75rem', color: 'var(--text-muted)', textTransform: 'uppercase' }}>Outstanding Balance</div>
                  <div style={{ fontSize: '1.4rem', fontWeight: 800, marginTop: '4px', color: '#38bdf8' }}>
                    ₹{(loanHistory.summary.total_current_balance / 10000000).toFixed(2)} Cr
                  </div>
                </div>

                <div className="glass-card" style={{ padding: '16px' }}>
                  <div style={{ fontSize: '0.75rem', color: 'var(--text-muted)', textTransform: 'uppercase' }}>Delinquency / Max DPD</div>
                  <div style={{ fontSize: '1.4rem', fontWeight: 800, marginTop: '4px', color: loanHistory.summary.overdue_flag ? '#fb7185' : '#34d399' }}>
                    {loanHistory.summary.max_dpd_status}
                  </div>
                </div>

                <div className="glass-card" style={{ padding: '16px' }}>
                  <div style={{ fontSize: '0.75rem', color: 'var(--text-muted)', textTransform: 'uppercase' }}>Estimated DSCR</div>
                  <div style={{ fontSize: '1.4rem', fontWeight: 800, marginTop: '4px', color: loanHistory.summary.estimated_dscr >= 1.5 ? '#34d399' : '#fbbf24' }}>
                    {loanHistory.summary.estimated_dscr.toFixed(2)}x
                  </div>
                </div>
              </div>

              {/* Records Table */}
              <div className="glass-card" style={{ overflow: 'hidden' }}>
                <table style={{ width: '100%', borderCollapse: 'collapse', textAlign: 'left', fontSize: '0.85rem' }}>
                  <thead>
                    <tr style={{ background: 'rgba(0, 0, 0, 0.3)', borderBottom: '1px solid var(--border-subtle)', color: 'var(--text-muted)', fontSize: '0.75rem', textTransform: 'uppercase' }}>
                      <th style={{ padding: '12px 16px' }}>Lender</th>
                      <th style={{ padding: '12px 16px' }}>Loan Facility</th>
                      <th style={{ padding: '12px 16px' }}>Sanctioned</th>
                      <th style={{ padding: '12px 16px' }}>Balance</th>
                      <th style={{ padding: '12px 16px' }}>Monthly EMI</th>
                      <th style={{ padding: '12px 16px' }}>Repayment DPD</th>
                    </tr>
                  </thead>
                  <tbody>
                    {loanHistory.records.map((rec) => (
                      <tr key={rec.id} style={{ borderBottom: '1px solid var(--border-subtle)' }}>
                        <td style={{ padding: '12px 16px', fontWeight: 600 }}>{rec.lender_name}</td>
                        <td style={{ padding: '12px 16px', color: 'var(--text-secondary)' }}>{rec.loan_type}</td>
                        <td style={{ padding: '12px 16px' }}>₹{(rec.sanctioned_amount / 100000).toFixed(2)} Lakh</td>
                        <td style={{ padding: '12px 16px', color: '#38bdf8' }}>₹{(rec.current_balance / 100000).toFixed(2)} Lakh</td>
                        <td style={{ padding: '12px 16px' }}>₹{rec.emi_amount.toLocaleString()}</td>
                        <td style={{ padding: '12px 16px' }}>
                          <span className={`badge ${rec.dpd_status.includes('0') ? 'badge-success' : 'badge-warning'}`}>
                            {rec.dpd_status}
                          </span>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}

          {/* TAB 4: AI COPILOT, AUDIO DEBRIEF & MAILBACK */}
          {activeSubTab === 'copilot' && (
            <div style={{ display: 'grid', gridTemplateColumns: '1.2fr 1fr', gap: '24px' }}>
              {/* Left Column: Interactive RAG Chat */}
              <div className="glass-card" style={{ display: 'flex', flexDirection: 'column', height: '480px', padding: '16px' }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '8px', paddingBottom: '12px', borderBottom: '1px solid var(--border-subtle)' }}>
                  <SparklesIcon size={18} className="text-accent" />
                  <span style={{ fontWeight: 700, fontSize: '0.9rem' }}>Underwriting Policy & Dossier Copilot</span>
                </div>

                <div style={{ flex: 1, overflowY: 'auto', padding: '12px 0', display: 'flex', flexDirection: 'column', gap: '12px' }}>
                  {chatMessages.map((m, idx) => (
                    <div
                      key={idx}
                      style={{
                        alignSelf: m.sender === 'user' ? 'flex-end' : 'flex-start',
                        maxWidth: '85%',
                        background: m.sender === 'user' ? 'var(--accent-primary)' : 'rgba(255, 255, 255, 0.05)',
                        color: '#ffffff',
                        padding: '10px 14px',
                        borderRadius: '12px',
                        fontSize: '0.85rem',
                        lineHeight: 1.4
                      }}
                    >
                      <div>{m.text}</div>
                      {m.citations && m.citations.length > 0 && (
                        <div style={{ marginTop: '8px', paddingTop: '8px', borderTop: '1px solid rgba(255, 255, 255, 0.1)', fontSize: '0.75rem' }}>
                          <strong style={{ color: '#38bdf8' }}>Cited Guidelines:</strong>
                          {m.citations.map((c, cIdx) => (
                            <div key={cIdx} style={{ marginTop: '4px', color: '#cbd5e1' }}>
                              &bull; <em>{c.title}</em>: "{c.excerpt}"
                            </div>
                          ))}
                        </div>
                      )}
                    </div>
                  ))}
                  {chatLoading && (
                    <div style={{ alignSelf: 'flex-start', color: 'var(--text-muted)', fontSize: '0.8rem', padding: '6px' }}>
                      AI Copilot is retrieving policy chunks...
                    </div>
                  )}
                </div>

                <form onSubmit={handleSendMessage} style={{ display: 'flex', gap: '8px', paddingTop: '10px', borderTop: '1px solid var(--border-subtle)' }}>
                  <input
                    type="text"
                    placeholder="Ask about DSCR, MSME norms, PAN mismatch..."
                    value={chatQuestion}
                    onChange={(e) => setChatQuestion(e.target.value)}
                    style={{
                      flex: 1,
                      padding: '8px 12px',
                      background: 'rgba(0, 0, 0, 0.3)',
                      border: '1px solid var(--border-subtle)',
                      borderRadius: '6px',
                      color: 'var(--text-primary)',
                      fontSize: '0.85rem'
                    }}
                  />
                  <button type="submit" className="btn btn-primary" style={{ padding: '8px 14px' }}>
                    <SendIcon size={14} />
                  </button>
                </form>
              </div>

              {/* Right Column: Audio Debrief & Mailback Assistant */}
              <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
                {/* Audio Debrief Card */}
                <div className="glass-card" style={{ padding: '16px' }}>
                  <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '8px' }}>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                      <Volume2Icon size={18} className="text-accent" />
                      <span style={{ fontWeight: 700, fontSize: '0.9rem' }}>Executive Audio Debrief</span>
                    </div>

                    <button
                      id="btn-play-audio"
                      className={`btn ${isPlayingAudio ? 'btn-danger' : 'btn-outline-primary'}`}
                      onClick={handlePlayAudioBriefing}
                      disabled={audioLoading}
                      style={{ fontSize: '0.75rem', padding: '4px 10px' }}
                    >
                      {isPlayingAudio ? (
                        <>
                          <VolumeXIcon size={14} /> Stop Speech
                        </>
                      ) : (
                        <>
                          <Volume2Icon size={14} /> {audioLoading ? 'Generating...' : 'Listen to Briefing'}
                        </>
                      )}
                    </button>
                  </div>
                  <p style={{ margin: 0, fontSize: '0.78rem', color: 'var(--text-muted)' }}>
                    Synthesizes a 45-second high-level audio summary of financial health, identity verification, and loan parameters for rapid executive review.
                  </p>
                </div>

                {/* Mailback Draft Card */}
                <div className="glass-card" style={{ padding: '16px', flex: 1, display: 'flex', flexDirection: 'column' }}>
                  <div style={{ fontWeight: 700, fontSize: '0.9rem', marginBottom: '10px' }}>
                    One-Click Mailback Clarification
                  </div>

                  <div style={{ display: 'flex', flexDirection: 'column', gap: '8px', flex: 1 }}>
                    <input
                      type="text"
                      value={mailbackSubject}
                      onChange={(e) => setMailbackSubject(e.target.value)}
                      placeholder="Email Subject"
                      style={{
                        padding: '6px 10px',
                        background: 'rgba(0, 0, 0, 0.3)',
                        border: '1px solid var(--border-subtle)',
                        borderRadius: '4px',
                        color: 'var(--text-primary)',
                        fontSize: '0.8rem'
                      }}
                    />

                    <textarea
                      value={mailbackBody}
                      onChange={(e) => setMailbackBody(e.target.value)}
                      rows={5}
                      style={{
                        flex: 1,
                        padding: '8px 10px',
                        background: 'rgba(0, 0, 0, 0.3)',
                        border: '1px solid var(--border-subtle)',
                        borderRadius: '4px',
                        color: 'var(--text-primary)',
                        fontSize: '0.8rem',
                        resize: 'none'
                      }}
                    />

                    <button
                      id="btn-send-mailback"
                      className="btn btn-primary"
                      onClick={handleSendMailback}
                      style={{ padding: '6px 12px', fontSize: '0.8rem' }}
                    >
                      <SendIcon size={14} />
                      {mailbackSent ? 'Sent to Borrower Mailbox!' : 'Dispatch Notice via MailHog'}
                    </button>
                  </div>
                </div>
              </div>
            </div>
          )}
        </div>

        {/* Action Decision Footer Bar */}
        <div style={{
          padding: '16px 28px',
          borderTop: '1px solid var(--border-subtle)',
          background: 'rgba(15, 23, 42, 0.8)',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between'
        }}>
          {currentUser?.role === 'OFFICER' && (
            <div style={{ display: 'flex', alignItems: 'center', gap: '12px', width: '100%' }}>
              <input
                type="text"
                placeholder="Credit Officer remarks / rationale..."
                value={officerRemarks}
                onChange={(e) => setOfficerRemarks(e.target.value)}
                style={{
                  flex: 1,
                  padding: '8px 12px',
                  background: 'rgba(0, 0, 0, 0.3)',
                  border: '1px solid var(--border-subtle)',
                  borderRadius: '6px',
                  color: 'var(--text-primary)',
                  fontSize: '0.85rem'
                }}
              />
              <button
                className="btn btn-success"
                onClick={() => handleOfficerReview('RECOMMEND_APPROVE')}
              >
                Recommend Approve
              </button>
              <button
                className="btn btn-danger"
                onClick={() => handleOfficerReview('FLAG')}
              >
                Flag for Scrutiny
              </button>
            </div>
          )}

          {currentUser?.role === 'COMPLIANCE' && (
            <div style={{ display: 'flex', alignItems: 'center', gap: '12px', width: '100%' }}>
              <input
                type="text"
                placeholder="Compliance Officer digital remarks & authorization token..."
                value={complianceRemarks}
                onChange={(e) => setComplianceRemarks(e.target.value)}
                style={{
                  flex: 1,
                  padding: '8px 12px',
                  background: 'rgba(0, 0, 0, 0.3)',
                  border: '1px solid var(--border-subtle)',
                  borderRadius: '6px',
                  color: 'var(--text-primary)',
                  fontSize: '0.85rem'
                }}
              />
              <button
                className="btn btn-success"
                onClick={() => handleComplianceSignoff('VERIFIED_APPROVED')}
              >
                Final Sign-Off (Approve)
              </button>
              <button
                className="btn btn-danger"
                onClick={() => handleComplianceSignoff('VERIFIED_REJECTED')}
              >
                Hard Reject
              </button>
            </div>
          )}

          {(currentUser?.role === 'ADMIN' || currentUser?.role === 'CUSTOMER') && (
            <div style={{ display: 'flex', justifyContent: 'flex-end', width: '100%' }}>
              <button className="btn btn-secondary" onClick={onClose}>
                Close Dossier
              </button>
            </div>
          )}
        </div>
      </div>

      {/* Field Override Modal */}
      {overrideModal && (
        <div style={{
          position: 'fixed',
          top: 0,
          left: 0,
          right: 0,
          bottom: 0,
          backgroundColor: 'rgba(0,0,0,0.6)',
          zIndex: 300,
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center'
        }}>
          <div className="glass-panel" style={{ width: '400px', padding: '24px' }}>
            <h3 style={{ margin: '0 0 12px 0', fontSize: '1.1rem' }}>Override Extracted Field</h3>
            <p style={{ fontSize: '0.8rem', color: 'var(--text-muted)', marginBottom: '16px' }}>
              Field: <strong>{overrideModal.field.field_name}</strong>
            </p>

            <div style={{ display: 'flex', flexDirection: 'column', gap: '12px', marginBottom: '20px' }}>
              <div>
                <label style={{ fontSize: '0.75rem', color: 'var(--text-secondary)' }}>Corrected Value</label>
                <input
                  type="text"
                  value={overrideValue}
                  onChange={(e) => setOverrideValue(e.target.value)}
                  style={{
                    width: '100%',
                    padding: '8px',
                    marginTop: '4px',
                    background: 'rgba(0,0,0,0.3)',
                    border: '1px solid var(--border-subtle)',
                    borderRadius: '4px',
                    color: 'var(--text-primary)'
                  }}
                />
              </div>

              <div>
                <label style={{ fontSize: '0.75rem', color: 'var(--text-secondary)' }}>Audit Justification (Mandatory)</label>
                <input
                  type="text"
                  placeholder="e.g. Verified via official Ministry portal"
                  value={overrideReason}
                  onChange={(e) => setOverrideReason(e.target.value)}
                  style={{
                    width: '100%',
                    padding: '8px',
                    marginTop: '4px',
                    background: 'rgba(0,0,0,0.3)',
                    border: '1px solid var(--border-subtle)',
                    borderRadius: '4px',
                    color: 'var(--text-primary)'
                  }}
                />
              </div>
            </div>

            <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '8px' }}>
              <button className="btn btn-secondary" onClick={() => setOverrideModal(null)}>
                Cancel
              </button>
              <button className="btn btn-primary" onClick={handleSaveOverride} disabled={!overrideReason}>
                Save & Log Audit
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
