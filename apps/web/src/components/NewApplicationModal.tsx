import React, { useState } from 'react';
import { api } from '../api/client';
import { Application } from '../types';
import {
  XCircleIcon,
  ShieldCheckIcon,
  SparklesIcon,
  FileTextIcon,
  CheckCircleIcon,
  AlertTriangleIcon
} from './Icons';

interface NewApplicationModalProps {
  isOpen: boolean;
  onClose: () => void;
  onSuccess: (newApp: Application) => void;
}

interface PresetOption {
  label: string;
  badge: string;
  data: {
    legal_name: string;
    trade_name: string;
    pan: string;
    gstin: string;
    cin: string;
    industry: string;
    incorporation_date: string;
    registered_address: string;
    annual_turnover: number;
    loan_amount: number;
    tenure_months: number;
    industry_sector: string;
    purpose: string;
  };
}

const PRESET_OPTIONS: PresetOption[] = [
  {
    label: 'Apex Technologies Pvt Ltd',
    badge: 'IT & Cloud (₹2.5 Cr)',
    data: {
      legal_name: 'Apex Technologies Pvt Ltd',
      trade_name: 'Apex Cloud Solutions',
      pan: 'AAACA1234F',
      gstin: '27AAACA1234F1Z5',
      cin: 'U72900MH2021PTC354210',
      industry: 'IT_SERVICES',
      incorporation_date: '2021-04-14',
      registered_address: '402, High Street Phoenix, Senapati Bapat Marg, Lower Parel, Mumbai 400013',
      annual_turnover: 142000000,
      loan_amount: 25000000,
      tenure_months: 36,
      industry_sector: 'Information Technology & SaaS',
      purpose: 'Working capital and cloud server infrastructure expansion',
    },
  },
  {
    label: 'Vanguard Forgings & Castings LLP',
    badge: 'Manufacturing (₹5.0 Cr)',
    data: {
      legal_name: 'Vanguard Forgings & Castings LLP',
      trade_name: 'Vanguard Heavy Metal',
      pan: 'AAAFV5678K',
      gstin: '24AAAFV5678K1Z2',
      cin: 'AAK-8921',
      industry: 'MANUFACTURING',
      incorporation_date: '2019-11-20',
      registered_address: 'Plot 45, GIDC Industrial Estate, Vatva, Ahmedabad, Gujarat 382445',
      annual_turnover: 285000000,
      loan_amount: 50000000,
      tenure_months: 60,
      industry_sector: 'Heavy Fabrication & Engineering',
      purpose: 'CNC milling plant procurement and factory extension',
    },
  },
  {
    label: 'Zenith BioPharma Labs Limited',
    badge: 'Pharma / Healthcare (₹7.5 Cr)',
    data: {
      legal_name: 'Zenith BioPharma Labs Limited',
      trade_name: 'Zenith Pharma Global',
      pan: 'AAACZ9012M',
      gstin: '24AAACZ9012M1Z8',
      cin: 'L24231GJ2016PLC098765',
      industry: 'PHARMACEUTICALS',
      incorporation_date: '2016-02-14',
      registered_address: 'GIDC Estate, Phase II, Ankleshwar, Gujarat 393002',
      annual_turnover: 520000000,
      loan_amount: 75000000,
      tenure_months: 48,
      industry_sector: 'Pharmaceutical & Active Ingredients',
      purpose: 'FDA sterile formulation cleanroom automation and API bulk purchase',
    },
  },
];

export const NewApplicationModal: React.FC<NewApplicationModalProps> = ({
  isOpen,
  onClose,
  onSuccess,
}) => {
  const [formData, setFormData] = useState(PRESET_OPTIONS[0].data);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  if (!isOpen) return null;

  const handleApplyPreset = (preset: PresetOption) => {
    setFormData({ ...preset.data });
    setErrorMsg(null);
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setIsSubmitting(true);
    setErrorMsg(null);

    try {
      const payload = {
        loan_amount: Number(formData.loan_amount),
        tenure_months: Number(formData.tenure_months),
        industry_sector: formData.industry_sector,
        purpose: formData.purpose,
        company: {
          legal_name: formData.legal_name,
          trade_name: formData.trade_name || formData.legal_name,
          pan: formData.pan.toUpperCase(),
          gstin: formData.gstin.toUpperCase(),
          cin: formData.cin || '',
          industry: formData.industry,
          incorporation_date: formData.incorporation_date,
          registered_address: formData.registered_address,
          annual_turnover: Number(formData.annual_turnover),
        },
      };

      const created = await api.createApplication(payload);
      onSuccess(created);
      onClose();
    } catch (err: any) {
      setErrorMsg(err.message || 'Failed to submit loan application. Please verify parameters.');
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <div
      style={{
        position: 'fixed',
        top: 0,
        left: 0,
        right: 0,
        bottom: 0,
        backgroundColor: 'rgba(5, 8, 18, 0.82)',
        backdropFilter: 'blur(8px)',
        zIndex: 1000,
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        padding: '20px',
      }}
      onClick={onClose}
    >
      <div
        className="glass-panel"
        style={{
          width: '100%',
          maxWidth: '820px',
          maxHeight: '92vh',
          display: 'flex',
          flexDirection: 'column',
          boxShadow: 'var(--shadow-lg), 0 0 35px rgba(99, 102, 241, 0.25)',
          overflow: 'hidden',
          backgroundColor: '#0d1322',
          border: '1px solid rgba(99, 102, 241, 0.35)',
        }}
        onClick={(e) => e.stopPropagation()}
      >
        {/* Header */}
        <div
          style={{
            padding: '20px 28px',
            borderBottom: '1px solid var(--border-subtle)',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'space-between',
            background: 'linear-gradient(90deg, rgba(99, 102, 241, 0.12) 0%, transparent 100%)',
          }}
        >
          <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
            <div
              style={{
                width: '38px',
                height: '38px',
                borderRadius: '10px',
                background: 'linear-gradient(135deg, #6366f1, #06b6d4)',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
              }}
            >
              <FileTextIcon size={20} className="text-white" />
            </div>
            <div>
              <h2 style={{ fontSize: '1.25rem', fontWeight: 700, margin: 0 }}>
                New Commercial Loan Application
              </h2>
              <p style={{ fontSize: '0.8rem', color: 'var(--text-secondary)', margin: 0 }}>
                NBFC Commercial Credit Facility Ingestion & Automated KYC Scrutiny
              </p>
            </div>
          </div>
          <button
            onClick={onClose}
            style={{
              background: 'transparent',
              border: 'none',
              color: 'var(--text-muted)',
              cursor: 'pointer',
              padding: '6px',
              borderRadius: '6px',
              display: 'flex',
            }}
          >
            <XCircleIcon size={22} />
          </button>
        </div>

        {/* Content Body */}
        <div style={{ padding: '24px 28px', overflowY: 'auto', flex: 1 }}>
          {/* Quick Presets Bar */}
          <div style={{ marginBottom: '22px' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '6px', marginBottom: '8px' }}>
              <SparklesIcon size={16} className="text-accent" />
              <span style={{ fontSize: '0.8rem', fontWeight: 600, color: 'var(--text-accent)' }}>
                1-Click Indian Commercial Enterprise Presets
              </span>
            </div>
            <div style={{ display: 'flex', gap: '10px', flexWrap: 'wrap' }}>
              {PRESET_OPTIONS.map((preset, idx) => (
                <button
                  key={idx}
                  type="button"
                  onClick={() => handleApplyPreset(preset)}
                  style={{
                    padding: '8px 14px',
                    borderRadius: '8px',
                    background:
                      formData.legal_name === preset.data.legal_name
                        ? 'rgba(99, 102, 241, 0.25)'
                        : 'rgba(255, 255, 255, 0.04)',
                    border:
                      formData.legal_name === preset.data.legal_name
                        ? '1px solid var(--accent-primary)'
                        : '1px solid var(--border-subtle)',
                    color:
                      formData.legal_name === preset.data.legal_name
                        ? 'var(--text-primary)'
                        : 'var(--text-secondary)',
                    fontSize: '0.8rem',
                    fontWeight: 500,
                    cursor: 'pointer',
                    display: 'flex',
                    alignItems: 'center',
                    gap: '8px',
                    transition: 'all 0.2s ease',
                  }}
                >
                  <span>{preset.label}</span>
                  <span
                    style={{
                      fontSize: '0.7rem',
                      padding: '2px 6px',
                      borderRadius: '4px',
                      background: 'rgba(99, 102, 241, 0.3)',
                      color: '#c7d2fe',
                    }}
                  >
                    {preset.badge}
                  </span>
                </button>
              ))}
            </div>
          </div>

          {errorMsg && (
            <div
              style={{
                padding: '12px 16px',
                borderRadius: '8px',
                background: 'rgba(244, 63, 94, 0.12)',
                border: '1px solid rgba(244, 63, 94, 0.3)',
                color: '#fda4af',
                fontSize: '0.85rem',
                marginBottom: '20px',
                display: 'flex',
                alignItems: 'center',
                gap: '8px',
              }}
            >
              <AlertTriangleIcon size={16} />
              <span>{errorMsg}</span>
            </div>
          )}

          <form id="new-app-form" onSubmit={handleSubmit}>
            {/* Section 1: Entity Details */}
            <div style={{ marginBottom: '24px' }}>
              <h3
                style={{
                  fontSize: '0.9rem',
                  fontWeight: 600,
                  textTransform: 'uppercase',
                  letterSpacing: '0.04em',
                  color: 'var(--accent-cyan)',
                  marginBottom: '14px',
                  display: 'flex',
                  alignItems: 'center',
                  gap: '8px',
                }}
              >
                <ShieldCheckIcon size={16} />
                Borrower Corporate Identity (KYC & MCA)
              </h3>
              <div
                style={{
                  display: 'grid',
                  gridTemplateColumns: 'repeat(auto-fit, minmax(240px, 1fr))',
                  gap: '16px',
                }}
              >
                <div>
                  <label
                    style={{
                      display: 'block',
                      fontSize: '0.75rem',
                      color: 'var(--text-secondary)',
                      marginBottom: '6px',
                    }}
                  >
                    Legal Registered Name *
                  </label>
                  <input
                    type="text"
                    required
                    value={formData.legal_name}
                    onChange={(e) => setFormData({ ...formData, legal_name: e.target.value })}
                    style={{
                      width: '100%',
                      padding: '9px 12px',
                      borderRadius: '8px',
                      background: 'rgba(0, 0, 0, 0.3)',
                      border: '1px solid var(--border-subtle)',
                      color: 'var(--text-primary)',
                      fontSize: '0.85rem',
                    }}
                  />
                </div>

                <div>
                  <label
                    style={{
                      display: 'block',
                      fontSize: '0.75rem',
                      color: 'var(--text-secondary)',
                      marginBottom: '6px',
                    }}
                  >
                    Trade Name / Brand
                  </label>
                  <input
                    type="text"
                    value={formData.trade_name}
                    onChange={(e) => setFormData({ ...formData, trade_name: e.target.value })}
                    style={{
                      width: '100%',
                      padding: '9px 12px',
                      borderRadius: '8px',
                      background: 'rgba(0, 0, 0, 0.3)',
                      border: '1px solid var(--border-subtle)',
                      color: 'var(--text-primary)',
                      fontSize: '0.85rem',
                    }}
                  />
                </div>

                <div>
                  <label
                    style={{
                      display: 'block',
                      fontSize: '0.75rem',
                      color: 'var(--text-secondary)',
                      marginBottom: '6px',
                    }}
                  >
                    Corporate PAN (10 Chars) *
                  </label>
                  <input
                    type="text"
                    required
                    maxLength={10}
                    value={formData.pan}
                    onChange={(e) => setFormData({ ...formData, pan: e.target.value.toUpperCase() })}
                    placeholder="AAACA1234F"
                    style={{
                      width: '100%',
                      padding: '9px 12px',
                      borderRadius: '8px',
                      background: 'rgba(0, 0, 0, 0.3)',
                      border: '1px solid var(--border-subtle)',
                      color: 'var(--text-primary)',
                      fontSize: '0.85rem',
                      fontFamily: 'monospace',
                    }}
                  />
                </div>

                <div>
                  <label
                    style={{
                      display: 'block',
                      fontSize: '0.75rem',
                      color: 'var(--text-secondary)',
                      marginBottom: '6px',
                    }}
                  >
                    GSTIN Identification (15 Chars) *
                  </label>
                  <input
                    type="text"
                    required
                    maxLength={15}
                    value={formData.gstin}
                    onChange={(e) => setFormData({ ...formData, gstin: e.target.value.toUpperCase() })}
                    placeholder="27AAACA1234F1Z5"
                    style={{
                      width: '100%',
                      padding: '9px 12px',
                      borderRadius: '8px',
                      background: 'rgba(0, 0, 0, 0.3)',
                      border: '1px solid var(--border-subtle)',
                      color: 'var(--text-primary)',
                      fontSize: '0.85rem',
                      fontFamily: 'monospace',
                    }}
                  />
                </div>

                <div>
                  <label
                    style={{
                      display: 'block',
                      fontSize: '0.75rem',
                      color: 'var(--text-secondary)',
                      marginBottom: '6px',
                    }}
                  >
                    Corporate Identity Number (CIN)
                  </label>
                  <input
                    type="text"
                    value={formData.cin}
                    onChange={(e) => setFormData({ ...formData, cin: e.target.value })}
                    style={{
                      width: '100%',
                      padding: '9px 12px',
                      borderRadius: '8px',
                      background: 'rgba(0, 0, 0, 0.3)',
                      border: '1px solid var(--border-subtle)',
                      color: 'var(--text-primary)',
                      fontSize: '0.85rem',
                      fontFamily: 'monospace',
                    }}
                  />
                </div>

                <div>
                  <label
                    style={{
                      display: 'block',
                      fontSize: '0.75rem',
                      color: 'var(--text-secondary)',
                      marginBottom: '6px',
                    }}
                  >
                    Incorporation Date
                  </label>
                  <input
                    type="date"
                    value={formData.incorporation_date}
                    onChange={(e) => setFormData({ ...formData, incorporation_date: e.target.value })}
                    style={{
                      width: '100%',
                      padding: '9px 12px',
                      borderRadius: '8px',
                      background: 'rgba(0, 0, 0, 0.3)',
                      border: '1px solid var(--border-subtle)',
                      color: 'var(--text-primary)',
                      fontSize: '0.85rem',
                    }}
                  />
                </div>
              </div>

              <div style={{ marginTop: '14px' }}>
                <label
                  style={{
                    display: 'block',
                    fontSize: '0.75rem',
                    color: 'var(--text-secondary)',
                    marginBottom: '6px',
                  }}
                >
                  Registered Office Address
                </label>
                <input
                  type="text"
                  value={formData.registered_address}
                  onChange={(e) => setFormData({ ...formData, registered_address: e.target.value })}
                  style={{
                    width: '100%',
                    padding: '9px 12px',
                    borderRadius: '8px',
                    background: 'rgba(0, 0, 0, 0.3)',
                    border: '1px solid var(--border-subtle)',
                    color: 'var(--text-primary)',
                    fontSize: '0.85rem',
                  }}
                />
              </div>
            </div>

            {/* Section 2: Facility & Financials */}
            <div style={{ marginBottom: '24px' }}>
              <h3
                style={{
                  fontSize: '0.9rem',
                  fontWeight: 600,
                  textTransform: 'uppercase',
                  letterSpacing: '0.04em',
                  color: 'var(--accent-primary)',
                  marginBottom: '14px',
                  display: 'flex',
                  alignItems: 'center',
                  gap: '8px',
                }}
              >
                <FileTextIcon size={16} />
                Credit Facility Parameters & Financials
              </h3>
              <div
                style={{
                  display: 'grid',
                  gridTemplateColumns: 'repeat(auto-fit, minmax(240px, 1fr))',
                  gap: '16px',
                }}
              >
                <div>
                  <label
                    style={{
                      display: 'block',
                      fontSize: '0.75rem',
                      color: 'var(--text-secondary)',
                      marginBottom: '6px',
                    }}
                  >
                    Annual Audited Turnover (₹ INR) *
                  </label>
                  <input
                    type="number"
                    required
                    min={1000000}
                    value={formData.annual_turnover}
                    onChange={(e) => setFormData({ ...formData, annual_turnover: Number(e.target.value) })}
                    style={{
                      width: '100%',
                      padding: '9px 12px',
                      borderRadius: '8px',
                      background: 'rgba(0, 0, 0, 0.3)',
                      border: '1px solid var(--border-subtle)',
                      color: 'var(--text-primary)',
                      fontSize: '0.85rem',
                    }}
                  />
                  <span style={{ fontSize: '0.7rem', color: 'var(--text-muted)' }}>
                    ₹{(formData.annual_turnover / 10000000).toFixed(2)} Crore
                  </span>
                </div>

                <div>
                  <label
                    style={{
                      display: 'block',
                      fontSize: '0.75rem',
                      color: 'var(--text-secondary)',
                      marginBottom: '6px',
                    }}
                  >
                    Requested Loan Amount (₹ INR) *
                  </label>
                  <input
                    type="number"
                    required
                    min={500000}
                    value={formData.loan_amount}
                    onChange={(e) => setFormData({ ...formData, loan_amount: Number(e.target.value) })}
                    style={{
                      width: '100%',
                      padding: '9px 12px',
                      borderRadius: '8px',
                      background: 'rgba(0, 0, 0, 0.3)',
                      border: '1px solid var(--border-subtle)',
                      color: 'var(--text-primary)',
                      fontSize: '0.85rem',
                    }}
                  />
                  <span style={{ fontSize: '0.7rem', color: 'var(--accent-emerald)' }}>
                    ₹{(formData.loan_amount / 10000000).toFixed(2)} Crore
                  </span>
                </div>

                <div>
                  <label
                    style={{
                      display: 'block',
                      fontSize: '0.75rem',
                      color: 'var(--text-secondary)',
                      marginBottom: '6px',
                    }}
                  >
                    Requested Tenor (Months) *
                  </label>
                  <select
                    value={formData.tenure_months}
                    onChange={(e) => setFormData({ ...formData, tenure_months: Number(e.target.value) })}
                    style={{
                      width: '100%',
                      padding: '9px 12px',
                      borderRadius: '8px',
                      background: '#131b2e',
                      border: '1px solid var(--border-subtle)',
                      color: 'var(--text-primary)',
                      fontSize: '0.85rem',
                    }}
                  >
                    <option value={12}>12 Months (1 Year)</option>
                    <option value={24}>24 Months (2 Years)</option>
                    <option value={36}>36 Months (3 Years)</option>
                    <option value={48}>48 Months (4 Years)</option>
                    <option value={60}>60 Months (5 Years)</option>
                    <option value={84}>84 Months (7 Years)</option>
                  </select>
                </div>

                <div>
                  <label
                    style={{
                      display: 'block',
                      fontSize: '0.75rem',
                      color: 'var(--text-secondary)',
                      marginBottom: '6px',
                    }}
                  >
                    Industry Sector *
                  </label>
                  <input
                    type="text"
                    required
                    value={formData.industry_sector}
                    onChange={(e) => setFormData({ ...formData, industry_sector: e.target.value })}
                    style={{
                      width: '100%',
                      padding: '9px 12px',
                      borderRadius: '8px',
                      background: 'rgba(0, 0, 0, 0.3)',
                      border: '1px solid var(--border-subtle)',
                      color: 'var(--text-primary)',
                      fontSize: '0.85rem',
                    }}
                  />
                </div>
              </div>

              <div style={{ marginTop: '14px' }}>
                <label
                  style={{
                    display: 'block',
                    fontSize: '0.75rem',
                    color: 'var(--text-secondary)',
                    marginBottom: '6px',
                  }}
                >
                  Facility Purpose / Utilization Narrative
                </label>
                <input
                  type="text"
                  required
                  value={formData.purpose}
                  onChange={(e) => setFormData({ ...formData, purpose: e.target.value })}
                  style={{
                    width: '100%',
                    padding: '9px 12px',
                    borderRadius: '8px',
                    background: 'rgba(0, 0, 0, 0.3)',
                    border: '1px solid var(--border-subtle)',
                    color: 'var(--text-primary)',
                    fontSize: '0.85rem',
                  }}
                />
              </div>
            </div>

            {/* Note on Auto Synthetic Document Generation */}
            <div
              style={{
                padding: '14px 18px',
                borderRadius: '10px',
                background: 'rgba(99, 102, 241, 0.08)',
                border: '1px solid rgba(99, 102, 241, 0.25)',
                display: 'flex',
                alignItems: 'center',
                gap: '12px',
              }}
            >
              <CheckCircleIcon size={20} className="text-accent" />
              <div style={{ fontSize: '0.8rem', color: 'var(--text-secondary)' }}>
                <strong style={{ color: 'var(--text-primary)' }}>Automated Synthetic KYC Dossier:</strong>{' '}
                Upon submission, the engine will automatically attach simulated corporate PAN, GSTR-3B,
                and audited financial sheets with SHA-256 hashes for instant RAG verification testing.
              </div>
            </div>
          </form>
        </div>

        {/* Footer Actions */}
        <div
          style={{
            padding: '16px 28px',
            borderTop: '1px solid var(--border-subtle)',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'flex-end',
            gap: '12px',
            background: 'rgba(0, 0, 0, 0.2)',
          }}
        >
          <button
            type="button"
            className="btn btn-secondary"
            onClick={onClose}
            disabled={isSubmitting}
          >
            Cancel
          </button>
          <button
            type="submit"
            form="new-app-form"
            className="btn btn-primary"
            disabled={isSubmitting}
            style={{
              padding: '10px 24px',
              fontWeight: 600,
            }}
          >
            {isSubmitting ? (
              <>Ingesting Application...</>
            ) : (
              <>
                <SparklesIcon size={16} />
                Submit Commercial Application
              </>
            )}
          </button>
        </div>
      </div>
    </div>
  );
};
