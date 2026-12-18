import React from 'react';
import { User, UserRole } from '../types';
import { PRESET_USERS } from '../api/client';
import {
  ShieldCheckIcon,
  SparklesIcon,
  LayersIcon,
  DatabaseIcon,
  BarChart3Icon,
  ClockIcon,
  PlusIcon,
  ChevronDownIcon
} from './Icons';

interface NavbarProps {
  currentUser: User | null;
  activeTab: 'applications' | 'kb' | 'audit' | 'metrics';
  setActiveTab: (tab: 'applications' | 'kb' | 'audit' | 'metrics') => void;
  onRoleChange: (role: UserRole) => void;
  onNewApplication: () => void;
}

export const Navbar: React.FC<NavbarProps> = ({
  currentUser,
  activeTab,
  setActiveTab,
  onRoleChange,
  onNewApplication,
}) => {
  const [showRoleMenu, setShowRoleMenu] = React.useState(false);

  return (
    <header className="glass-panel" style={{ margin: '16px 24px', padding: '12px 24px', display: 'flex', alignItems: 'center', justifyContent: 'space-between', zIndex: 100, position: 'sticky', top: '16px' }}>
      {/* Brand & Subtitle */}
      <div style={{ display: 'flex', alignItems: 'center', gap: '16px' }}>
        <div style={{
          width: '42px',
          height: '42px',
          borderRadius: '12px',
          background: 'linear-gradient(135deg, #6366f1 0%, #06b6d4 100%)',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          boxShadow: '0 4px 14px rgba(99, 102, 241, 0.4)'
        }}>
          <ShieldCheckIcon size={24} className="text-white" />
        </div>
        <div>
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
            <span style={{ fontSize: '1.25rem', fontWeight: 800, fontFamily: 'var(--font-heading)', letterSpacing: '-0.03em', background: 'linear-gradient(90deg, #ffffff 0%, #cbd5e1 100%)', WebkitBackgroundClip: 'text', WebkitTextFillColor: 'transparent' }}>
              LoanVerify RAG
            </span>
            <span className="badge badge-indigo" style={{ fontSize: '0.65rem', padding: '2px 8px' }}>
              NBFC CORE
            </span>
          </div>
          <p style={{ fontSize: '0.75rem', color: 'var(--text-muted)', margin: 0 }}>
            Automated Commercial Loan Document Scrutiny & Policy Engine
          </p>
        </div>
      </div>

      {/* Navigation Tabs */}
      <nav style={{ display: 'flex', alignItems: 'center', gap: '6px', background: 'rgba(0, 0, 0, 0.25)', padding: '4px', borderRadius: '12px', border: '1px solid var(--border-subtle)' }}>
        <button
          id="nav-tab-applications"
          onClick={() => setActiveTab('applications')}
          style={{
            display: 'flex',
            alignItems: 'center',
            gap: '8px',
            padding: '8px 16px',
            borderRadius: '8px',
            border: 'none',
            background: activeTab === 'applications' ? 'var(--bg-surface-elevated)' : 'transparent',
            color: activeTab === 'applications' ? 'var(--text-primary)' : 'var(--text-secondary)',
            fontWeight: activeTab === 'applications' ? 600 : 500,
            fontSize: '0.85rem',
            cursor: 'pointer',
            transition: 'all 0.2s ease',
            boxShadow: activeTab === 'applications' ? 'var(--shadow-sm)' : 'none'
          }}
        >
          <LayersIcon size={16} />
          Loan Queue
        </button>

        <button
          id="nav-tab-kb"
          onClick={() => setActiveTab('kb')}
          style={{
            display: 'flex',
            alignItems: 'center',
            gap: '8px',
            padding: '8px 16px',
            borderRadius: '8px',
            border: 'none',
            background: activeTab === 'kb' ? 'var(--bg-surface-elevated)' : 'transparent',
            color: activeTab === 'kb' ? 'var(--text-primary)' : 'var(--text-secondary)',
            fontWeight: activeTab === 'kb' ? 600 : 500,
            fontSize: '0.85rem',
            cursor: 'pointer',
            transition: 'all 0.2s ease',
            boxShadow: activeTab === 'kb' ? 'var(--shadow-sm)' : 'none'
          }}
        >
          <DatabaseIcon size={16} />
          Policy KB
        </button>

        <button
          id="nav-tab-audit"
          onClick={() => setActiveTab('audit')}
          style={{
            display: 'flex',
            alignItems: 'center',
            gap: '8px',
            padding: '8px 16px',
            borderRadius: '8px',
            border: 'none',
            background: activeTab === 'audit' ? 'var(--bg-surface-elevated)' : 'transparent',
            color: activeTab === 'audit' ? 'var(--text-primary)' : 'var(--text-secondary)',
            fontWeight: activeTab === 'audit' ? 600 : 500,
            fontSize: '0.85rem',
            cursor: 'pointer',
            transition: 'all 0.2s ease',
            boxShadow: activeTab === 'audit' ? 'var(--shadow-sm)' : 'none'
          }}
        >
          <ClockIcon size={16} />
          Audit Trail
        </button>

        <button
          id="nav-tab-metrics"
          onClick={() => setActiveTab('metrics')}
          style={{
            display: 'flex',
            alignItems: 'center',
            gap: '8px',
            padding: '8px 16px',
            borderRadius: '8px',
            border: 'none',
            background: activeTab === 'metrics' ? 'var(--bg-surface-elevated)' : 'transparent',
            color: activeTab === 'metrics' ? 'var(--text-primary)' : 'var(--text-secondary)',
            fontWeight: activeTab === 'metrics' ? 600 : 500,
            fontSize: '0.85rem',
            cursor: 'pointer',
            transition: 'all 0.2s ease',
            boxShadow: activeTab === 'metrics' ? 'var(--shadow-sm)' : 'none'
          }}
        >
          <BarChart3Icon size={16} />
          Health & SLA
        </button>
      </nav>

      {/* Right Action Tools: Role Switcher & New Application */}
      <div style={{ display: 'flex', alignItems: 'center', gap: '14px' }}>
        {/* Quick Role Switcher */}
        <div style={{ position: 'relative' }}>
          <button
            id="role-switcher-btn"
            onClick={() => setShowRoleMenu(!showRoleMenu)}
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: '10px',
              padding: '6px 14px',
              background: 'rgba(255, 255, 255, 0.05)',
              border: '1px solid var(--border-subtle)',
              borderRadius: 'var(--radius-md)',
              color: 'var(--text-primary)',
              cursor: 'pointer',
              fontSize: '0.825rem'
            }}
          >
            <div style={{
              width: '26px',
              height: '26px',
              borderRadius: '50%',
              background: currentUser?.role === 'OFFICER' ? '#38bdf8' : currentUser?.role === 'COMPLIANCE' ? '#a855f7' : currentUser?.role === 'ADMIN' ? '#f59e0b' : '#10b981',
              color: '#0f172a',
              fontWeight: 800,
              fontSize: '0.75rem',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center'
            }}>
              {currentUser?.role?.charAt(0) || 'U'}
            </div>
            <div style={{ textAlign: 'left', lineHeight: 1.2 }}>
              <div style={{ fontWeight: 600 }}>{currentUser?.full_name || 'Select Role'}</div>
              <div style={{ fontSize: '0.7rem', color: 'var(--text-muted)' }}>Role: {currentUser?.role}</div>
            </div>
            <ChevronDownIcon size={14} />
          </button>

          {showRoleMenu && (
            <div
              style={{
                position: 'absolute',
                top: 'calc(100% + 8px)',
                right: 0,
                width: '250px',
                background: 'var(--bg-surface)',
                border: '1px solid var(--border-subtle)',
                borderRadius: 'var(--radius-md)',
                boxShadow: 'var(--shadow-lg)',
                padding: '6px',
                zIndex: 150
              }}
            >
              <div style={{ padding: '6px 10px', fontSize: '0.7rem', color: 'var(--text-muted)', textTransform: 'uppercase', letterSpacing: '0.05em' }}>
                Simulate System Persona:
              </div>
              {(['OFFICER', 'COMPLIANCE', 'ADMIN', 'CUSTOMER'] as UserRole[]).map((r) => {
                const info = PRESET_USERS[r];
                const active = currentUser?.role === r;
                return (
                  <button
                    key={r}
                    onClick={() => {
                      onRoleChange(r);
                      setShowRoleMenu(false);
                    }}
                    style={{
                      width: '100%',
                      display: 'flex',
                      alignItems: 'center',
                      gap: '10px',
                      padding: '8px 10px',
                      background: active ? 'rgba(99, 102, 241, 0.15)' : 'transparent',
                      border: 'none',
                      borderRadius: '6px',
                      cursor: 'pointer',
                      textAlign: 'left',
                      color: active ? 'var(--text-accent)' : 'var(--text-primary)',
                      marginBottom: '2px'
                    }}
                  >
                    <div>
                      <div style={{ fontWeight: 600, fontSize: '0.85rem' }}>{info.title}</div>
                      <div style={{ fontSize: '0.7rem', color: 'var(--text-muted)' }}>{info.email}</div>
                    </div>
                  </button>
                );
              })}
            </div>
          )}
        </div>

        {/* CTA: Create New Application */}
        <button
          id="btn-create-application"
          className="btn btn-primary"
          onClick={onNewApplication}
          style={{ padding: '8px 18px' }}
        >
          <PlusIcon size={16} />
          New Application
        </button>
      </div>
    </header>
  );
};
