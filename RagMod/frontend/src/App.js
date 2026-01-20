import React, { useState, useEffect } from 'react';
import { FiActivity, FiHome, FiMenu, FiX } from 'react-icons/fi';
import Dashboard from './pages/Dashboard';
import LiveLogs from './pages/LiveLogs';
import './App.css';

function App() {
  const [currentPage, setCurrentPage] = useState('dashboard');
  const [menuOpen, setMenuOpen] = useState(false);

  const renderPage = () => {
    switch (currentPage) {
      case 'logs':
        return <LiveLogs />;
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

export default App;
