import { useState } from 'react';
import { FiActivity, FiHome, FiMenu, FiX, FiTarget, FiBarChart2 } from 'react-icons/fi';
import Dashboard from './pages/Dashboard';
import LiveLogs from './pages/LiveLogs';
import ProjectSetup from './pages/ProjectSetup';
import ProjectInsights from './pages/ProjectInsights';
import './App.css';

export default function App() {
  const [currentPage, setCurrentPage] = useState('dashboard');
  const [menuOpen, setMenuOpen] = useState(false);
  const [selectedProjectId, setSelectedProjectId] = useState(null);

  const handleSelectProject = (projectId) => {
    setSelectedProjectId(projectId);
    setCurrentPage('insights');
  };

  const renderPage = () => {
    switch (currentPage) {
      case 'logs':
        return <LiveLogs />;
      case 'projects':
        return <ProjectSetup onSelectProject={handleSelectProject} />;
      case 'insights':
        return selectedProjectId ? (
          <ProjectInsights
            projectId={selectedProjectId}
            onBack={() => setCurrentPage('projects')}
          />
        ) : (
          <ProjectSetup onSelectProject={handleSelectProject} />
        );
      case 'dashboard':
      default:
        return <Dashboard />;
    }
  };

  return (
    <div className="App">
      {/* Navigation Header */}
      <nav className="app-nav">
        <div className="nav-brand">
          <span className="brand-icon">🛡️</span>
          <span className="brand-text">Post-Deployment Sentry</span>
        </div>

        <button className="mobile-menu-btn" onClick={() => setMenuOpen(!menuOpen)}>
          {menuOpen ? <FiX size={24} /> : <FiMenu size={24} />}
        </button>

        <div className={`nav-links ${menuOpen ? 'open' : ''}`}>
          <button
            className={`nav-link ${currentPage === 'dashboard' ? 'active' : ''}`}
            onClick={() => { setCurrentPage('dashboard'); setMenuOpen(false); }}
          >
            <FiHome />
            <span>Dashboard</span>
          </button>
          <button
            className={`nav-link ${currentPage === 'projects' || currentPage === 'insights' ? 'active' : ''}`}
            onClick={() => { setCurrentPage('projects'); setMenuOpen(false); }}
          >
            <FiTarget />
            <span>Projects</span>
          </button>
          <button
            className={`nav-link ${currentPage === 'logs' ? 'active' : ''}`}
            onClick={() => { setCurrentPage('logs'); setMenuOpen(false); }}
          >
            <FiActivity />
            <span>Live Logs</span>
          </button>
        </div>
      </nav>

      {/* Main Content */}
      <main className="app-main">
        {renderPage()}
      </main>
    </div>
  );
}
