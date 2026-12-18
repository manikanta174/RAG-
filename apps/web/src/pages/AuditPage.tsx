import React, { useState, useEffect } from 'react';
import { AuditLog } from '../types';
import { api } from '../api/client';
import {
  ClockIcon,
  SearchIcon,
  ShieldCheckIcon,
  RefreshCwIcon,
  FilterIcon,
  CheckCircleIcon,
  EyeIcon
} from '../components/Icons';

export const AuditPage: React.FC = () => {
  const [logs, setLogs] = useState<AuditLog[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [searchTerm, setSearchTerm] = useState('');
  const [actionFilter, setActionFilter] = useState('ALL');
  const [expandedLogId, setExpandedLogId] = useState<number | null>(null);

  useEffect(() => {
    loadLogs();
  }, []);

  const loadLogs = async () => {
    setIsLoading(true);
    try {
      const data = await api.getAuditLogs();
      setLogs(data);
    } catch (err) {
      console.error('Failed to load audit logs:', err);
    } finally {
      setIsLoading(false);
    }
  };

  const filteredLogs = logs.filter((log) => {
    const matchesSearch =
      searchTerm.trim() === '' ||
      log.user_email.toLowerCase().includes(searchTerm.toLowerCase()) ||
      log.action.toLowerCase().includes(searchTerm.toLowerCase()) ||
      log.resource_id.toLowerCase().includes(searchTerm.toLowerCase()) ||
      (log.details_json && log.details_json.toLowerCase().includes(searchTerm.toLowerCase()));

    const matchesAction = actionFilter === 'ALL' || log.action === actionFilter;

    return matchesSearch && matchesAction;
  });

  const getActionBadge = (action: string) => {
    if (action.includes('APPROVE') || action.includes('SIGN')) {
      return <span className="badge badge-success">{action}</span>;
    }
    if (action.includes('OVERRIDE') || action.includes('STOP')) {
      return <span className="badge badge-warning">{action}</span>;
    }
    if (action.includes('REJECT') || action.includes('DENY')) {
      return <span className="badge badge-danger">{action}</span>;
    }
    if (action.includes('VERIFICATION') || action.includes('SCAN')) {
      return <span className="badge badge-info">{action}</span>;
    }
    return <span className="badge badge-neutral">{action}</span>;
  };

  const handleExport = () => {
    const dataStr = 'data:text/json;charset=utf-8,' + encodeURIComponent(JSON.stringify(logs, null, 2));
    const downloadAnchor = document.createElement('a');
    downloadAnchor.setAttribute('href', dataStr);
    downloadAnchor.setAttribute('download', `LoanVerify_Audit_Trail_${new Date().toISOString().split('T')[0]}.json`);
    document.body.appendChild(downloadAnchor);
    downloadAnchor.click();
    downloadAnchor.remove();
  };

  return (
    <div style={{ padding: '0 24px 40px 24px', maxWidth: '1600px', margin: '0 auto' }}>
      {/* Header Banner */}
      <div
        className="glass-panel"
        style={{
          padding: '24px 28px',
          marginBottom: '24px',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          flexWrap: 'wrap',
          gap: '16px',
        }}
      >
        <div style={{ display: 'flex', alignItems: 'center', gap: '16px' }}>
          <div
            style={{
              width: '46px',
              height: '46px',
              borderRadius: '12px',
              background: 'linear-gradient(135deg, #10b981, #06b6d4)',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              boxShadow: '0 4px 14px rgba(16, 185, 129, 0.35)',
            }}
          >
            <ClockIcon size={24} className="text-white" />
          </div>
          <div>
            <h1 style={{ fontSize: '1.4rem', fontWeight: 800, margin: 0 }}>
              Immutable Regulatory Audit Trail
            </h1>
            <p style={{ fontSize: '0.85rem', color: 'var(--text-secondary)', margin: '4px 0 0 0' }}>
              Append-Only Forensic Ledger for NBFC Underwriting & Decision Concordance
            </p>
          </div>
        </div>

        <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
          <button onClick={loadLogs} className="btn btn-secondary">
            <RefreshCwIcon size={16} className={isLoading ? 'animate-spin' : ''} />
            <span>Refresh Logs</span>
          </button>
          <button onClick={handleExport} className="btn btn-primary">
            <span>Export Forensic JSON</span>
          </button>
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
        <div style={{ position: 'relative', minWidth: '300px', flex: 1, maxWidth: '420px' }}>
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
            placeholder="Search by User, Action, App ID, or detail..."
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

        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
          <span style={{ fontSize: '0.8rem', color: 'var(--text-muted)' }}>Action:</span>
          <select
            value={actionFilter}
            onChange={(e) => setActionFilter(e.target.value)}
            style={{
              padding: '8px 12px',
              borderRadius: '8px',
              background: '#131b2e',
              border: '1px solid var(--border-subtle)',
              color: 'var(--text-primary)',
              fontSize: '0.8rem',
            }}
          >
            <option value="ALL">All Actions</option>
            <option value="TRIGGER_VERIFICATION">TRIGGER_VERIFICATION</option>
            <option value="REVIEW_HARD_STOP">REVIEW_HARD_STOP</option>
            <option value="MAILBACK_DISPATCHED">MAILBACK_DISPATCHED</option>
            <option value="FIELD_OVERRIDE">FIELD_OVERRIDE</option>
            <option value="APPROVE_APPLICATION">APPROVE_APPLICATION</option>
          </select>
        </div>
      </div>

      {/* Logs Table */}
      <div className="glass-panel" style={{ overflow: 'hidden' }}>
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
                <th style={{ padding: '14px 20px', fontWeight: 600 }}>Timestamp (UTC)</th>
                <th style={{ padding: '14px 20px', fontWeight: 600 }}>Actor Email & Role</th>
                <th style={{ padding: '14px 20px', fontWeight: 600 }}>Action</th>
                <th style={{ padding: '14px 20px', fontWeight: 600 }}>Target Resource</th>
                <th style={{ padding: '14px 20px', fontWeight: 600 }}>IP Origin</th>
                <th style={{ padding: '14px 20px', fontWeight: 600, textAlign: 'right' }}>Payload Detail</th>
              </tr>
            </thead>
            <tbody>
              {filteredLogs.map((log) => (
                <React.Fragment key={log.id}>
                  <tr
                    style={{
                      borderBottom: '1px solid var(--border-subtle)',
                      transition: 'background-color 0.15s ease',
                    }}
                    onMouseEnter={(e) => (e.currentTarget.style.backgroundColor = 'rgba(255, 255, 255, 0.02)')}
                    onMouseLeave={(e) => (e.currentTarget.style.backgroundColor = 'transparent')}
                  >
                    <td style={{ padding: '14px 20px', fontFamily: 'monospace', color: 'var(--text-secondary)' }}>
                      {new Date(log.created_at).toLocaleString('en-IN', {
                        year: 'numeric',
                        month: 'short',
                        day: 'numeric',
                        hour: '2-digit',
                        minute: '2-digit',
                        second: '2-digit',
                      })}
                    </td>
                    <td style={{ padding: '14px 20px' }}>
                      <div style={{ fontWeight: 600, color: 'var(--text-primary)' }}>{log.user_email}</div>
                      <div style={{ fontSize: '0.72rem', color: 'var(--accent-cyan)' }}>{log.role}</div>
                    </td>
                    <td style={{ padding: '14px 20px' }}>{getActionBadge(log.action)}</td>
                    <td style={{ padding: '14px 20px' }}>
                      <span style={{ color: 'var(--text-secondary)' }}>{log.resource_type}:</span>{' '}
                      <strong style={{ color: 'var(--text-primary)', fontFamily: 'monospace' }}>
                        #{log.resource_id}
                      </strong>
                    </td>
                    <td style={{ padding: '14px 20px', fontFamily: 'monospace', color: 'var(--text-muted)' }}>
                      {log.ip_address}
                    </td>
                    <td style={{ padding: '14px 20px', textAlign: 'right' }}>
                      <button
                        onClick={() => setExpandedLogId(expandedLogId === log.id ? null : log.id)}
                        className="btn btn-secondary"
                        style={{ padding: '4px 10px', fontSize: '0.75rem', borderRadius: '6px' }}
                      >
                        <EyeIcon size={12} />
                        <span>{expandedLogId === log.id ? 'Hide' : 'Inspect'}</span>
                      </button>
                    </td>
                  </tr>

                  {expandedLogId === log.id && (
                    <tr style={{ background: 'rgba(0, 0, 0, 0.35)', borderBottom: '1px solid var(--border-subtle)' }}>
                      <td colSpan={6} style={{ padding: '16px 20px' }}>
                        <div style={{ fontSize: '0.75rem', color: 'var(--text-muted)', marginBottom: '6px' }}>
                          Cryptographic Event Payload (JSON):
                        </div>
                        <pre
                          style={{
                            background: '#090e1a',
                            padding: '12px 16px',
                            borderRadius: '8px',
                            fontFamily: 'monospace',
                            fontSize: '0.78rem',
                            color: '#a5b4fc',
                            margin: 0,
                            overflowX: 'auto',
                            border: '1px solid var(--border-subtle)',
                          }}
                        >
                          {log.details_json ? JSON.stringify(JSON.parse(log.details_json), null, 2) : 'No extra metadata recorded.'}
                        </pre>
                      </td>
                    </tr>
                  )}
                </React.Fragment>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
