import React, { useState } from 'react';
import { Application, User } from '../types';
import { api } from '../api/client';
import {
  SearchIcon,
  FilterIcon,
  RefreshCwIcon,
  ShieldCheckIcon,
  SparklesIcon,
  AlertTriangleIcon,
  CheckCircleIcon,
  XCircleIcon,
  ClockIcon,
  FileTextIcon,
  ArrowUpRightIcon
} from '../components/Icons';

interface ApplicationsPageProps {
  applications: Application[];
  currentUser: User | null;
  isLoading: boolean;
  onRefresh: () => void;
  onSelectApplication: (app: Application) => void;
  onNewApplication: () => void;
}

export const ApplicationsPage: React.FC<ApplicationsPageProps> = ({
  applications,
  currentUser,
  isLoading,
  onRefresh,
  onSelectApplication,
  onNewApplication,
}) => {
  const [searchTerm, setSearchTerm] = useState('');
  const [statusFilter, setStatusFilter] = useState<string>('ALL');
  const [sectorFilter, setSectorFilter] = useState<string>('ALL');
  const [scanningId, setScanningId] = useState<number | null>(null);

  // Compute summary metrics
  const totalPipeline = applications.reduce((sum, a) => sum + (a.loan_amount || 0), 0);
  const pendingOfficerCount = applications.filter(
    (a) => a.current_status === 'OFFICER_REVIEW' || a.current_status === 'SUBMITTED'
  ).length;
  const pendingComplianceCount = applications.filter(
    (a) => a.current_status === 'COMPLIANCE_REVIEW'
  ).length;
  const approvedCount = applications.filter((a) => a.current_status === 'APPROVED').length;
  const flaggedCount = applications.filter(
    (a) =>
      a.ai_recommendation === 'FLAG_FOR_REVIEW' ||
      a.ai_recommendation === 'HARD_REJECT' ||
      a.current_status === 'REJECTED' ||
      a.current_status === 'CHANGES_REQUESTED'
  ).length;

  // Filter applications
  const filteredApps = applications.filter((app) => {
    // Search filter
    const matchesSearch =
      searchTerm.trim() === '' ||
      app.application_number.toLowerCase().includes(searchTerm.toLowerCase()) ||
      app.company?.legal_name.toLowerCase().includes(searchTerm.toLowerCase()) ||
      app.company?.pan_masked.toLowerCase().includes(searchTerm.toLowerCase()) ||
      app.company?.gstin_masked.toLowerCase().includes(searchTerm.toLowerCase()) ||
      app.purpose.toLowerCase().includes(searchTerm.toLowerCase());

    // Status filter
    let matchesStatus = true;
    if (statusFilter === 'OFFICER_REVIEW') {
      matchesStatus =
        app.current_status === 'OFFICER_REVIEW' || app.current_status === 'SUBMITTED';
    } else if (statusFilter === 'COMPLIANCE_REVIEW') {
      matchesStatus = app.current_status === 'COMPLIANCE_REVIEW';
    } else if (statusFilter === 'APPROVED') {
      matchesStatus = app.current_status === 'APPROVED';
    } else if (statusFilter === 'FLAGGED') {
      matchesStatus =
        app.ai_recommendation === 'FLAG_FOR_REVIEW' ||
        app.ai_recommendation === 'HARD_REJECT' ||
        app.current_status === 'REJECTED';
    }

    // Sector filter
    const matchesSector =
      sectorFilter === 'ALL' ||
      app.industry_sector.toLowerCase().includes(sectorFilter.toLowerCase());

    return matchesSearch && matchesStatus && matchesSector;
  });

  const handleQuickScan = async (e: React.MouseEvent, appId: number) => {
    e.stopPropagation();
    setScanningId(appId);
    try {
      await api.triggerVerification(appId);
      onRefresh();
    } catch (err) {
      console.error('Scan failed:', err);
    } finally {
      setScanningId(null);
    }
  };

  const formatCurrencyCr = (amount: number) => {
    const cr = amount / 10000000;
    if (cr >= 1) {
      return `₹${cr.toFixed(2)} Cr`;
    }
    const lakhs = amount / 100000;
    return `₹${lakhs.toFixed(2)} Lakh`;
  };

  const getStatusBadge = (status: string) => {
    switch (status) {
      case 'APPROVED':
        return <span className="badge badge-success">Approved</span>;
      case 'COMPLIANCE_REVIEW':
        return <span className="badge badge-indigo">Compliance Review</span>;
      case 'OFFICER_REVIEW':
        return <span className="badge badge-warning">Officer Review</span>;
      case 'SUBMITTED':
      case 'VERIFYING':
        return <span className="badge badge-info">Ingested / Queue</span>;
      case 'CHANGES_REQUESTED':
        return <span className="badge badge-warning">Changes Req.</span>;
      case 'REJECTED':
        return <span className="badge badge-danger">Rejected</span>;
      default:
        return <span className="badge badge-neutral">{status}</span>;
    }
  };

  const getRecommendationBadge = (rec?: string | null) => {
    switch (rec) {
      case 'RECOMMEND_APPROVE':
        return (
          <span
            className="badge badge-success"
            style={{ display: 'inline-flex', alignItems: 'center', gap: '4px' }}
          >
            <CheckCircleIcon size={12} />
            Recommend Approve
          </span>
        );
      case 'FLAG_FOR_REVIEW':
        return (
          <span
            className="badge badge-warning"
            style={{ display: 'inline-flex', alignItems: 'center', gap: '4px' }}
          >
            <AlertTriangleIcon size={12} />
            Flag For Review
          </span>
        );
      case 'HARD_REJECT':
        return (
          <span
            className="badge badge-danger"
            style={{ display: 'inline-flex', alignItems: 'center', gap: '4px' }}
          >
            <XCircleIcon size={12} />
            Hard Reject
          </span>
        );
      default:
        return (
          <span
            className="badge badge-neutral"
            style={{ display: 'inline-flex', alignItems: 'center', gap: '4px' }}
          >
            <ClockIcon size={12} />
            Scan Pending
          </span>
        );
    }
  };

  return (
    <div style={{ padding: '0 24px 40px 24px', maxWidth: '1600px', margin: '0 auto' }}>
      {/* Top Banner / Disclaimer */}
      <div
        style={{
          margin: '0 0 20px 0',
          padding: '10px 18px',
          borderRadius: '10px',
          background: 'rgba(99, 102, 241, 0.08)',
          border: '1px solid rgba(99, 102, 241, 0.2)',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          fontSize: '0.8rem',
          color: 'var(--text-secondary)',
        }}
      >
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
          <ShieldCheckIcon size={16} className="text-accent" />
          <span>
            <strong style={{ color: 'var(--text-primary)' }}>NBFC Regulatory Guardrail:</strong> AI
            decision outputs are advisory recommendations only. Sanction and disbursement strictly
            mandate dual-authorized human credit underwriting sign-off.
          </span>
        </div>
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px', fontSize: '0.75rem' }}>
          <span className="pulse-indicator" style={{ background: 'var(--accent-emerald)' }}></span>
          <span style={{ color: 'var(--accent-emerald)', fontWeight: 600 }}>RAG ENGINE ONLINE</span>
        </div>
      </div>

      {/* KPI Cards Grid */}
      <div
        style={{
          display: 'grid',
          gridTemplateColumns: 'repeat(auto-fit, minmax(220px, 1fr))',
          gap: '16px',
          marginBottom: '24px',
        }}
      >
        <div className="glass-card" style={{ padding: '20px' }}>
          <div style={{ fontSize: '0.75rem', color: 'var(--text-muted)', marginBottom: '6px' }}>
            ACTIVE PIPELINE EXPOSURE
          </div>
          <div
            style={{
              fontSize: '1.75rem',
              fontWeight: 800,
              fontFamily: 'var(--font-heading)',
              color: 'var(--text-primary)',
            }}
          >
            {formatCurrencyCr(totalPipeline)}
          </div>
          <div style={{ fontSize: '0.75rem', color: 'var(--text-secondary)', marginTop: '4px' }}>
            {applications.length} commercial loan requests
          </div>
        </div>

        <div className="glass-card" style={{ padding: '20px' }}>
          <div style={{ fontSize: '0.75rem', color: 'var(--text-muted)', marginBottom: '6px' }}>
            OFFICER SCRUTINY QUEUE
          </div>
          <div
            style={{
              fontSize: '1.75rem',
              fontWeight: 800,
              fontFamily: 'var(--font-heading)',
              color: '#fbbf24',
            }}
          >
            {pendingOfficerCount}
          </div>
          <div style={{ fontSize: '0.75rem', color: 'var(--text-secondary)', marginTop: '4px' }}>
            Pending KYC & financial review
          </div>
        </div>

        <div className="glass-card" style={{ padding: '20px' }}>
          <div style={{ fontSize: '0.75rem', color: 'var(--text-muted)', marginBottom: '6px' }}>
            COMPLIANCE DUAL SIGN-OFF
          </div>
          <div
            style={{
              fontSize: '1.75rem',
              fontWeight: 800,
              fontFamily: 'var(--font-heading)',
              color: '#818cf8',
            }}
          >
            {pendingComplianceCount}
          </div>
          <div style={{ fontSize: '0.75rem', color: 'var(--text-secondary)', marginTop: '4px' }}>
            Awaiting 4-eyes authorization
          </div>
        </div>

        <div className="glass-card" style={{ padding: '20px' }}>
          <div style={{ fontSize: '0.75rem', color: 'var(--text-muted)', marginBottom: '6px' }}>
            SANCTIONED / APPROVED
          </div>
          <div
            style={{
              fontSize: '1.75rem',
              fontWeight: 800,
              fontFamily: 'var(--font-heading)',
              color: '#34d399',
            }}
          >
            {approvedCount}
          </div>
          <div style={{ fontSize: '0.75rem', color: 'var(--text-secondary)', marginTop: '4px' }}>
            Concordant & verified loans
          </div>
        </div>

        <div className="glass-card" style={{ padding: '20px' }}>
          <div style={{ fontSize: '0.75rem', color: 'var(--text-muted)', marginBottom: '6px' }}>
            FLAGGED / EXCEPTION HOLD
          </div>
          <div
            style={{
              fontSize: '1.75rem',
              fontWeight: 800,
              fontFamily: 'var(--font-heading)',
              color: '#fb7185',
            }}
          >
            {flaggedCount}
          </div>
          <div style={{ fontSize: '0.75rem', color: 'var(--text-secondary)', marginTop: '4px' }}>
            DPD / ratio or doc anomalies
          </div>
        </div>
      </div>

      {/* Filter and Search Bar */}
      <div
        className="glass-panel"
        style={{
          padding: '16px 20px',
          marginBottom: '20px',
          display: 'flex',
          flexWrap: 'wrap',
          alignItems: 'center',
          justifyContent: 'space-between',
          gap: '14px',
        }}
      >
        {/* Search Input */}
        <div
          style={{
            position: 'relative',
            minWidth: '280px',
            flex: 1,
            maxWidth: '420px',
          }}
        >
          <SearchIcon
            size={16}
            style={{
              position: 'absolute',
              left: '12px',
              top: '50%',
              transform: 'translateY(-50%)',
              color: 'var(--text-muted)',
            }}
          />
          <input
            type="text"
            placeholder="Search by App #, Legal Entity, PAN, or GSTIN..."
            value={searchTerm}
            onChange={(e) => setSearchTerm(e.target.value)}
            style={{
              width: '100%',
              padding: '9px 12px 9px 36px',
              borderRadius: '8px',
              background: 'rgba(0, 0, 0, 0.3)',
              border: '1px solid var(--border-subtle)',
              color: 'var(--text-primary)',
              fontSize: '0.85rem',
              outline: 'none',
            }}
          />
        </div>

        {/* Status Filter Tabs */}
        <div
          style={{
            display: 'flex',
            alignItems: 'center',
            gap: '6px',
            background: 'rgba(0, 0, 0, 0.25)',
            padding: '4px',
            borderRadius: '10px',
            border: '1px solid var(--border-subtle)',
          }}
        >
          {[
            { id: 'ALL', label: 'All Applications' },
            { id: 'OFFICER_REVIEW', label: 'Officer Scrutiny' },
            { id: 'COMPLIANCE_REVIEW', label: 'Compliance Review' },
            { id: 'APPROVED', label: 'Approved' },
            { id: 'FLAGGED', label: 'Flagged / Attention' },
          ].map((tab) => (
            <button
              key={tab.id}
              onClick={() => setStatusFilter(tab.id)}
              style={{
                padding: '6px 12px',
                borderRadius: '6px',
                border: 'none',
                background: statusFilter === tab.id ? 'var(--bg-surface-elevated)' : 'transparent',
                color: statusFilter === tab.id ? 'var(--text-primary)' : 'var(--text-secondary)',
                fontSize: '0.8rem',
                fontWeight: statusFilter === tab.id ? 600 : 500,
                cursor: 'pointer',
                transition: 'all 0.15s ease',
              }}
            >
              {tab.label}
            </button>
          ))}
        </div>

        {/* Action Buttons */}
        <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
          <button
            onClick={onRefresh}
            className="btn btn-secondary"
            title="Refresh loan queue"
            disabled={isLoading}
            style={{ padding: '8px 12px' }}
          >
            <RefreshCwIcon size={16} className={isLoading ? 'animate-spin' : ''} />
            <span>Refresh</span>
          </button>

          <button
            id="btn-new-application-queue"
            onClick={onNewApplication}
            className="btn btn-primary"
            style={{ padding: '8px 16px', fontWeight: 600 }}
          >
            <SparklesIcon size={16} />
            <span>New Commercial Loan</span>
          </button>
        </div>
      </div>

      {/* Applications List Table */}
      <div
        className="glass-panel"
        style={{
          overflow: 'hidden',
          border: '1px solid var(--border-subtle)',
        }}
      >
        <div style={{ overflowX: 'auto' }}>
          <table
            style={{
              width: '100%',
              borderCollapse: 'collapse',
              textAlign: 'left',
              fontSize: '0.85rem',
            }}
          >
            <thead>
              <tr
                style={{
                  borderBottom: '1px solid var(--border-subtle)',
                  background: 'rgba(255, 255, 255, 0.02)',
                  color: 'var(--text-muted)',
                  fontSize: '0.75rem',
                  textTransform: 'uppercase',
                  letterSpacing: '0.04em',
                }}
              >
                <th style={{ padding: '14px 20px', fontWeight: 600 }}>App Reference</th>
                <th style={{ padding: '14px 20px', fontWeight: 600 }}>Borrower Entity</th>
                <th style={{ padding: '14px 20px', fontWeight: 600 }}>Facility Size</th>
                <th style={{ padding: '14px 20px', fontWeight: 600 }}>Status</th>
                <th style={{ padding: '14px 20px', fontWeight: 600 }}>AI Decision Recommendation</th>
                <th style={{ padding: '14px 20px', fontWeight: 600 }}>Rule Verification</th>
                <th style={{ padding: '14px 20px', fontWeight: 600, textAlign: 'right' }}>
                  Actions
                </th>
              </tr>
            </thead>
            <tbody>
              {filteredApps.length === 0 ? (
                <tr>
                  <td colSpan={7} style={{ padding: '48px 20px', textAlign: 'center' }}>
                    <div
                      style={{
                        display: 'flex',
                        flexDirection: 'column',
                        alignItems: 'center',
                        gap: '12px',
                        color: 'var(--text-muted)',
                      }}
                    >
                      <FileTextIcon size={36} />
                      <span style={{ fontSize: '0.95rem', color: 'var(--text-secondary)' }}>
                        No commercial loan applications found matching criteria.
                      </span>
                      <button
                        onClick={onNewApplication}
                        className="btn btn-primary"
                        style={{ marginTop: '8px' }}
                      >
                        Create First Application
                      </button>
                    </div>
                  </td>
                </tr>
              ) : (
                filteredApps.map((app) => {
                  const run = app.latest_verification_run;
                  const passedRules = run?.rules_passed_count ?? 0;
                  const totalRules =
                    (run?.rules_passed_count ?? 0) +
                    (run?.rules_failed_count ?? 0) +
                    (run?.rules_review_count ?? 0);

                  return (
                    <tr
                      key={app.id}
                      onClick={() => onSelectApplication(app)}
                      style={{
                        borderBottom: '1px solid var(--border-subtle)',
                        cursor: 'pointer',
                        transition: 'background-color 0.15s ease',
                      }}
                      onMouseEnter={(e) =>
                        (e.currentTarget.style.backgroundColor = 'rgba(255, 255, 255, 0.03)')
                      }
                      onMouseLeave={(e) =>
                        (e.currentTarget.style.backgroundColor = 'transparent')
                      }
                    >
                      {/* App Number & Date */}
                      <td style={{ padding: '16px 20px' }}>
                        <div
                          style={{
                            fontWeight: 700,
                            fontFamily: 'monospace',
                            color: 'var(--accent-cyan)',
                            display: 'flex',
                            alignItems: 'center',
                            gap: '6px',
                          }}
                        >
                          {app.application_number}
                        </div>
                        <div
                          style={{
                            fontSize: '0.72rem',
                            color: 'var(--text-muted)',
                            marginTop: '2px',
                          }}
                        >
                          {new Date(app.created_at).toLocaleDateString('en-IN', {
                            day: 'numeric',
                            month: 'short',
                            year: 'numeric',
                          })}
                        </div>
                      </td>

                      {/* Borrower Entity */}
                      <td style={{ padding: '16px 20px' }}>
                        <div style={{ fontWeight: 600, color: 'var(--text-primary)' }}>
                          {app.company?.legal_name || 'Commercial Entity'}
                        </div>
                        <div
                          style={{
                            display: 'flex',
                            gap: '8px',
                            alignItems: 'center',
                            marginTop: '4px',
                            fontSize: '0.72rem',
                            color: 'var(--text-secondary)',
                          }}
                        >
                          <span>PAN: {app.company?.pan_masked || 'N/A'}</span>
                          <span>•</span>
                          <span>GSTIN: {app.company?.gstin_masked || 'N/A'}</span>
                        </div>
                      </td>

                      {/* Facility Size & Tenor */}
                      <td style={{ padding: '16px 20px' }}>
                        <div
                          style={{
                            fontWeight: 700,
                            color: 'var(--text-primary)',
                            fontSize: '0.95rem',
                          }}
                        >
                          {formatCurrencyCr(app.loan_amount)}
                        </div>
                        <div
                          style={{
                            fontSize: '0.72rem',
                            color: 'var(--text-muted)',
                            marginTop: '2px',
                          }}
                        >
                          {app.tenure_months} Mo • {app.industry_sector}
                        </div>
                      </td>

                      {/* Status */}
                      <td style={{ padding: '16px 20px' }}>{getStatusBadge(app.current_status)}</td>

                      {/* AI Decision Recommendation */}
                      <td style={{ padding: '16px 20px' }}>
                        <div>{getRecommendationBadge(app.ai_recommendation)}</div>
                        {app.ai_recommendation_reason && (
                          <div
                            style={{
                              fontSize: '0.72rem',
                              color: 'var(--text-muted)',
                              marginTop: '4px',
                              maxWidth: '280px',
                              whiteSpace: 'nowrap',
                              overflow: 'hidden',
                              textOverflow: 'ellipsis',
                            }}
                            title={app.ai_recommendation_reason}
                          >
                            {app.ai_recommendation_reason}
                          </div>
                        )}
                      </td>

                      {/* Rule Verification */}
                      <td style={{ padding: '16px 20px' }}>
                        {run ? (
                          <div>
                            <div
                              style={{
                                display: 'flex',
                                alignItems: 'center',
                                gap: '8px',
                                fontSize: '0.75rem',
                              }}
                            >
                              <span style={{ fontWeight: 600, color: 'var(--accent-emerald)' }}>
                                {passedRules}/{totalRules} Passed
                              </span>
                              {(run.rules_review_count ?? 0) > 0 && (
                                <span style={{ color: '#fbbf24', fontSize: '0.7rem' }}>
                                  ({run.rules_review_count} Flagged)
                                </span>
                              )}
                            </div>
                            <div
                              style={{
                                fontSize: '0.7rem',
                                color: 'var(--text-muted)',
                                marginTop: '2px',
                              }}
                            >
                              {run.latency_ms ? `${Math.round(run.latency_ms)} ms` : 'Cached'} •{' '}
                              {run.guardrail_status}
                            </div>
                          </div>
                        ) : (
                          <span style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>
                            Scan Pending
                          </span>
                        )}
                      </td>

                      {/* Actions */}
                      <td style={{ padding: '16px 20px', textAlign: 'right' }}>
                        <div
                          style={{
                            display: 'flex',
                            alignItems: 'center',
                            justifyContent: 'flex-end',
                            gap: '8px',
                          }}
                        >
                          <button
                            type="button"
                            onClick={(e) => handleQuickScan(e, app.id)}
                            className="btn btn-secondary"
                            disabled={scanningId === app.id}
                            style={{
                              padding: '6px 10px',
                              fontSize: '0.75rem',
                              borderRadius: '6px',
                            }}
                            title="Run automated verification pipeline"
                          >
                            <RefreshCwIcon
                              size={13}
                              className={scanningId === app.id ? 'animate-spin' : ''}
                            />
                            <span>{scanningId === app.id ? 'Scanning...' : 'Scan'}</span>
                          </button>

                          <button
                            type="button"
                            onClick={() => onSelectApplication(app)}
                            className="btn btn-primary"
                            style={{
                              padding: '6px 12px',
                              fontSize: '0.75rem',
                              borderRadius: '6px',
                            }}
                          >
                            <span>Inspect & Scrutinize</span>
                            <ArrowUpRightIcon size={13} />
                          </button>
                        </div>
                      </td>
                    </tr>
                  );
                })
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
