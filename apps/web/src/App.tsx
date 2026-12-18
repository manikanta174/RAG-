import React, { useState, useEffect } from 'react';
import { Application, User, UserRole } from './types';
import { api } from './api/client';
import { Navbar } from './components/Navbar';
import { ApplicationsPage } from './pages/ApplicationsPage';
import { KnowledgeBasePage } from './pages/KnowledgeBasePage';
import { AuditPage } from './pages/AuditPage';
import { MetricsPage } from './pages/MetricsPage';
import { ApplicationDetailModal } from './components/ApplicationDetailModal';
import { NewApplicationModal } from './components/NewApplicationModal';

export const App: React.FC = () => {
  const [currentUser, setCurrentUser] = useState<User | null>(api.getCurrentUser());
  const [activeTab, setActiveTab] = useState<'applications' | 'kb' | 'audit' | 'metrics'>('applications');
  const [applications, setApplications] = useState<Application[]>([]);
  const [isLoading, setIsLoading] = useState(false);
  const [selectedApp, setSelectedApp] = useState<Application | null>(null);
  const [isNewAppOpen, setIsNewAppOpen] = useState(false);
  const [toastMessage, setToastMessage] = useState<string | null>(null);

  useEffect(() => {
    loadApplications();
  }, []);

  const showToast = (msg: string) => {
    setToastMessage(msg);
    setTimeout(() => {
      setToastMessage(null);
    }, 3500);
  };

  const loadApplications = async () => {
    setIsLoading(true);
    try {
      const data = await api.getApplications();
      setApplications(data);
      // If an application was selected, refresh it as well
      if (selectedApp) {
        const updated = data.find((a) => a.id === selectedApp.id);
        if (updated) setSelectedApp(updated);
      }
    } catch (err) {
      console.error('Failed to load applications:', err);
    } finally {
      setIsLoading(false);
    }
  };

  const handleRoleChange = (role: UserRole) => {
    api.setCurrentRole(role);
    setCurrentUser(api.getCurrentUser());
    showToast(`Switched active persona to ${role}`);
  };

  const handleNewApplicationSuccess = (newApp: Application) => {
    setApplications((prev) => [newApp, ...prev]);
    showToast(`Commercial Loan Application ${newApp.application_number} submitted!`);
    // Open detail modal directly to inspect immediately
    setSelectedApp(newApp);
  };

  return (
    <div style={{ minHeight: '100vh', display: 'flex', flexDirection: 'column' }}>
      {/* Toast Notification */}
      {toastMessage && (
        <div
          className="animate-fade-in"
          style={{
            position: 'fixed',
            bottom: '24px',
            right: '24px',
            zIndex: 2000,
            background: 'rgba(15, 23, 42, 0.95)',
            border: '1px solid var(--accent-primary)',
            padding: '12px 20px',
            borderRadius: '10px',
            boxShadow: 'var(--shadow-glow-indigo), var(--shadow-lg)',
            color: 'var(--text-primary)',
            fontSize: '0.85rem',
            display: 'flex',
            alignItems: 'center',
            gap: '10px',
          }}
        >
          <span className="pulse-indicator" style={{ background: 'var(--accent-primary)' }}></span>
          <span>{toastMessage}</span>
        </div>
      )}

      {/* Global Navigation Bar */}
      <Navbar
        currentUser={currentUser}
        activeTab={activeTab}
        setActiveTab={setActiveTab}
        onRoleChange={handleRoleChange}
        onNewApplication={() => setIsNewAppOpen(true)}
      />

      {/* Main Content Area */}
      <main style={{ flex: 1 }}>
        {activeTab === 'applications' && (
          <ApplicationsPage
            applications={applications}
            currentUser={currentUser}
            isLoading={isLoading}
            onRefresh={loadApplications}
            onSelectApplication={(app) => setSelectedApp(app)}
            onNewApplication={() => setIsNewAppOpen(true)}
          />
        )}

        {activeTab === 'kb' && <KnowledgeBasePage />}

        {activeTab === 'audit' && <AuditPage />}

        {activeTab === 'metrics' && <MetricsPage />}
      </main>

      {/* Modals */}
      {selectedApp && (
        <ApplicationDetailModal
          application={selectedApp}
          currentUser={currentUser}
          onClose={() => setSelectedApp(null)}
          onRefresh={loadApplications}
        />
      )}

      <NewApplicationModal
        isOpen={isNewAppOpen}
        onClose={() => setIsNewAppOpen(false)}
        onSuccess={handleNewApplicationSuccess}
      />
    </div>
  );
};
