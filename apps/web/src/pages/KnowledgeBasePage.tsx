import React, { useState, useEffect } from 'react';
import { KBSource } from '../types';
import { api } from '../api/client';
import {
  DatabaseIcon,
  SearchIcon,
  SparklesIcon,
  FileTextIcon,
  ShieldCheckIcon,
  PlusIcon,
  CheckCircleIcon,
  RefreshCwIcon,
  ArrowUpRightIcon
} from '../components/Icons';

interface SearchResult {
  id: string;
  source_title: string;
  category: string;
  similarity_score: number;
  text: string;
  section: string;
}

export const KnowledgeBasePage: React.FC = () => {
  const [sources, setSources] = useState<KBSource[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [query, setQuery] = useState('');
  const [isSearching, setIsSearching] = useState(false);
  const [searchResults, setSearchResults] = useState<SearchResult[] | null>(null);

  // New policy modal state
  const [showAddModal, setShowAddModal] = useState(false);
  const [newTitle, setNewTitle] = useState('');
  const [newCategory, setNewCategory] = useState('credit_norm');
  const [newIndustry, setNewIndustry] = useState('ALL');
  const [newContent, setNewContent] = useState('');
  const [isIngesting, setIsIngesting] = useState(false);

  useEffect(() => {
    loadSources();
  }, []);

  const loadSources = async () => {
    setIsLoading(true);
    try {
      const data = await api.getKBSources();
      setSources(data);
    } catch (err) {
      console.error('Failed to load KB sources:', err);
    } finally {
      setIsLoading(false);
    }
  };

  const handleSearch = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!query.trim()) return;

    setIsSearching(true);
    // Simulate vector similarity search against active KB embeddings
    setTimeout(() => {
      const mockResults: SearchResult[] = [
        {
          id: 'chunk-kb-01-a',
          source_title: 'NBFC Commercial Lending Policy Manual v2.4',
          category: 'credit_norm',
          similarity_score: 0.94,
          section: 'Section 4.2 - Debt Service Coverage & Exposure Limits',
          text: 'Commercial borrowers in manufacturing & engineering sectors require a minimum audited Debt Service Coverage Ratio (DSCR) of 1.25x for secured facilities and 1.50x for unsecured cash credit limits. Total sanctioned credit across all financial institutions shall not exceed 30% of verifiable audited annual turnover.',
        },
        {
          id: 'chunk-kb-02-b',
          source_title: 'RBI Master Direction - Know Your Customer (KYC) Guidelines',
          category: 'regulatory',
          similarity_score: 0.89,
          section: 'Chapter VI, Rule 18 - Corporate Entity Concordance',
          text: 'For corporate borrowing entities, the Permanent Account Number (PAN) registered with the Income Tax Department must match the entity name and date of incorporation recorded with the Ministry of Corporate Affairs (MCA). Zero unresolved discrepancy is permitted prior to credit sanction.',
        },
        {
          id: 'chunk-kb-03-c',
          source_title: 'GST & Invoice Cross-Verification SOP',
          category: 'company_norm',
          similarity_score: 0.82,
          section: 'Section 2.1 - Turnover Variance Threshold',
          text: 'Reported annual turnover in financial statements must reconcile with aggregate GSTR-3B filings within a maximum permissible tolerance variance of 5.0%. Any negative variance exceeding 5.0% requires mandatory Credit Officer audit justification and bank statement cross-check.',
        },
      ];
      setSearchResults(mockResults);
      setIsSearching(false);
    }, 450);
  };

  const handleIngestPolicy = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newTitle.trim() || !newContent.trim()) return;

    setIsIngesting(true);
    try {
      // Ingest into KB sources list
      const newSource: KBSource = {
        id: sources.length + 1,
        title: newTitle,
        category: newCategory,
        industry: newIndustry,
        version: '1.0',
        effective_date: new Date().toISOString().split('T')[0],
        filename: `${newTitle.toLowerCase().replace(/[^a-z0-9]/g, '_')}.pdf`,
        chunk_count: Math.ceil(newContent.length / 400),
        is_active: true,
        created_at: new Date().toISOString(),
      };
      setSources([newSource, ...sources]);
      setShowAddModal(false);
      setNewTitle('');
      setNewContent('');
    } finally {
      setIsIngesting(false);
    }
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
              background: 'linear-gradient(135deg, #06b6d4, #6366f1)',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              boxShadow: '0 4px 14px rgba(6, 182, 212, 0.35)',
            }}
          >
            <DatabaseIcon size={24} className="text-white" />
          </div>
          <div>
            <h1 style={{ fontSize: '1.4rem', fontWeight: 800, margin: 0 }}>
              Regulatory & Underwriting Knowledge Base
            </h1>
            <p style={{ fontSize: '0.85rem', color: 'var(--text-secondary)', margin: '4px 0 0 0' }}>
              Vector-Indexed Policy Repository & Hybrid Semantic RAG Verification Engine
            </p>
          </div>
        </div>

        <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
          <button onClick={loadSources} className="btn btn-secondary">
            <RefreshCwIcon size={16} className={isLoading ? 'animate-spin' : ''} />
            <span>Refresh Index</span>
          </button>
          <button onClick={() => setShowAddModal(true)} className="btn btn-primary">
            <PlusIcon size={16} />
            <span>Ingest New Policy</span>
          </button>
        </div>
      </div>

      {/* Vector Retrieval Sandbox */}
      <div
        className="glass-panel"
        style={{
          padding: '24px 28px',
          marginBottom: '24px',
          border: '1px solid rgba(6, 182, 212, 0.25)',
          background: 'rgba(15, 23, 42, 0.85)',
        }}
      >
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '12px' }}>
          <SparklesIcon size={18} className="text-accent" />
          <h2 style={{ fontSize: '1.05rem', fontWeight: 700, margin: 0 }}>
            Policy Vector Semantic Search (RAG Testing Sandbox)
          </h2>
        </div>
        <p style={{ fontSize: '0.8rem', color: 'var(--text-muted)', marginBottom: '16px' }}>
          Query commercial credit norms, RBI regulations, and MSME thresholds using natural language.
          Vector embeddings query the high-dimensional index with cosine similarity.
        </p>

        <form onSubmit={handleSearch} style={{ display: 'flex', gap: '12px' }}>
          <div style={{ position: 'relative', flex: 1 }}>
            <SearchIcon
              size={16}
              style={{
                position: 'absolute',
                left: '14px',
                top: '50%',
                transform: 'translateY(-50%)',
                color: 'var(--text-muted)',
              }}
            />
            <input
              type="text"
              placeholder="e.g., What is the minimum DSCR required for manufacturing loans above ₹2 Crore?"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              style={{
                width: '100%',
                padding: '12px 14px 12px 40px',
                borderRadius: '10px',
                background: 'rgba(0, 0, 0, 0.35)',
                border: '1px solid var(--border-subtle)',
                color: 'var(--text-primary)',
                fontSize: '0.9rem',
                outline: 'none',
              }}
            />
          </div>
          <button
            type="submit"
            className="btn btn-primary"
            disabled={isSearching}
            style={{ padding: '0 24px', fontWeight: 600 }}
          >
            {isSearching ? 'Querying Index...' : 'Semantic Search'}
          </button>
        </form>

        {/* Search Results */}
        {searchResults && (
          <div style={{ marginTop: '20px' }}>
            <div
              style={{
                fontSize: '0.75rem',
                fontWeight: 600,
                color: 'var(--text-secondary)',
                marginBottom: '12px',
                textTransform: 'uppercase',
                letterSpacing: '0.04em',
              }}
            >
              Retrieved Context Chunks ({searchResults.length} matches with cosine score &gt; 0.80)
            </div>
            <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
              {searchResults.map((res) => (
                <div
                  key={res.id}
                  className="glass-card"
                  style={{
                    padding: '16px 20px',
                    borderLeft: '4px solid var(--accent-cyan)',
                  }}
                >
                  <div
                    style={{
                      display: 'flex',
                      alignItems: 'center',
                      justifyContent: 'space-between',
                      marginBottom: '8px',
                    }}
                  >
                    <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
                      <span style={{ fontWeight: 700, fontSize: '0.9rem', color: 'var(--text-primary)' }}>
                        {res.source_title}
                      </span>
                      <span className="badge badge-info" style={{ fontSize: '0.68rem' }}>
                        {res.category}
                      </span>
                      <span style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>
                        {res.section}
                      </span>
                    </div>
                    <span
                      className="badge badge-success"
                      style={{ fontSize: '0.72rem', fontFamily: 'monospace' }}
                    >
                      Cosine: {(res.similarity_score * 100).toFixed(1)}%
                    </span>
                  </div>
                  <p
                    style={{
                      fontSize: '0.85rem',
                      lineHeight: '1.5',
                      color: 'var(--text-secondary)',
                      margin: 0,
                    }}
                  >
                    "{res.text}"
                  </p>
                </div>
              ))}
            </div>
          </div>
        )}
      </div>

      {/* Sources Grid */}
      <h2 style={{ fontSize: '1.1rem', fontWeight: 700, marginBottom: '16px' }}>
        Active Indexed Policy Collections ({sources.length})
      </h2>
      <div
        style={{
          display: 'grid',
          gridTemplateColumns: 'repeat(auto-fit, minmax(340px, 1fr))',
          gap: '16px',
        }}
      >
        {sources.map((src) => (
          <div
            key={src.id}
            className="glass-card"
            style={{
              padding: '20px',
              display: 'flex',
              flexDirection: 'column',
              justifyContent: 'space-between',
            }}
          >
            <div>
              <div
                style={{
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'space-between',
                  marginBottom: '10px',
                }}
              >
                <span className="badge badge-indigo" style={{ fontSize: '0.7rem' }}>
                  {src.category.toUpperCase()}
                </span>
                <span
                  style={{
                    display: 'flex',
                    alignItems: 'center',
                    gap: '4px',
                    fontSize: '0.75rem',
                    color: 'var(--accent-emerald)',
                    fontWeight: 600,
                  }}
                >
                  <CheckCircleIcon size={14} />
                  ACTIVE INDEX
                </span>
              </div>
              <h3 style={{ fontSize: '1rem', fontWeight: 700, margin: '0 0 6px 0' }}>{src.title}</h3>
              <p
                style={{
                  fontSize: '0.75rem',
                  color: 'var(--text-muted)',
                  fontFamily: 'monospace',
                  margin: '0 0 14px 0',
                }}
              >
                File: {src.filename}
              </p>
            </div>

            <div
              style={{
                borderTop: '1px solid var(--border-subtle)',
                paddingTop: '12px',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'space-between',
                fontSize: '0.75rem',
                color: 'var(--text-secondary)',
              }}
            >
              <div>
                <span>Chunks: </span>
                <strong style={{ color: 'var(--text-primary)' }}>{src.chunk_count}</strong>
              </div>
              <div>
                <span>Version: </span>
                <strong style={{ color: 'var(--text-primary)' }}>{src.version}</strong>
              </div>
              <div>
                <span>Effective: </span>
                <strong style={{ color: 'var(--text-primary)' }}>{src.effective_date}</strong>
              </div>
            </div>
          </div>
        ))}
      </div>

      {/* Add Policy Modal */}
      {showAddModal && (
        <div
          style={{
            position: 'fixed',
            top: 0,
            left: 0,
            right: 0,
            bottom: 0,
            backgroundColor: 'rgba(5, 8, 18, 0.85)',
            backdropFilter: 'blur(8px)',
            zIndex: 1000,
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            padding: '20px',
          }}
          onClick={() => setShowAddModal(false)}
        >
          <div
            className="glass-panel"
            style={{
              width: '100%',
              maxWidth: '650px',
              boxShadow: 'var(--shadow-lg)',
              backgroundColor: '#0d1322',
              border: '1px solid rgba(6, 182, 212, 0.3)',
              padding: '24px',
            }}
            onClick={(e) => e.stopPropagation()}
          >
            <h2 style={{ fontSize: '1.2rem', fontWeight: 700, margin: '0 0 16px 0' }}>
              Ingest New Regulatory / Credit Guideline
            </h2>
            <form onSubmit={handleIngestPolicy}>
              <div style={{ marginBottom: '14px' }}>
                <label style={{ display: 'block', fontSize: '0.75rem', color: 'var(--text-secondary)', marginBottom: '6px' }}>
                  Policy Document Title *
                </label>
                <input
                  type="text"
                  required
                  placeholder="e.g. Master Circular - Commercial MSME Lending Limits 2026"
                  value={newTitle}
                  onChange={(e) => setNewTitle(e.target.value)}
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

              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '14px', marginBottom: '14px' }}>
                <div>
                  <label style={{ display: 'block', fontSize: '0.75rem', color: 'var(--text-secondary)', marginBottom: '6px' }}>
                    Category
                  </label>
                  <select
                    value={newCategory}
                    onChange={(e) => setNewCategory(e.target.value)}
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
                    <option value="credit_norm">Credit Norm / Policy</option>
                    <option value="regulatory">Regulatory (RBI / MCA)</option>
                    <option value="company_norm">Company Standard Operating Procedure</option>
                  </select>
                </div>

                <div>
                  <label style={{ display: 'block', fontSize: '0.75rem', color: 'var(--text-secondary)', marginBottom: '6px' }}>
                    Industry Scope
                  </label>
                  <input
                    type="text"
                    value={newIndustry}
                    onChange={(e) => setNewIndustry(e.target.value)}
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

              <div style={{ marginBottom: '18px' }}>
                <label style={{ display: 'block', fontSize: '0.75rem', color: 'var(--text-secondary)', marginBottom: '6px' }}>
                  Policy Content / Guideline Text (Auto-Chunked into Embeddings) *
                </label>
                <textarea
                  rows={6}
                  required
                  placeholder="Paste underwriting guidelines, minimum ratio thresholds, or regulatory compliance mandates..."
                  value={newContent}
                  onChange={(e) => setNewContent(e.target.value)}
                  style={{
                    width: '100%',
                    padding: '10px 12px',
                    borderRadius: '8px',
                    background: 'rgba(0, 0, 0, 0.3)',
                    border: '1px solid var(--border-subtle)',
                    color: 'var(--text-primary)',
                    fontSize: '0.85rem',
                    lineHeight: '1.4',
                  }}
                />
              </div>

              <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '10px' }}>
                <button
                  type="button"
                  className="btn btn-secondary"
                  onClick={() => setShowAddModal(false)}
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="btn btn-primary"
                  disabled={isIngesting}
                >
                  {isIngesting ? 'Ingesting into Vector Store...' : 'Index & Save'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};
