import { useState, useEffect } from 'react';
import { FiUpload, FiShield, FiAlertTriangle, FiCheckCircle, FiZap, FiEye, FiTrendingUp, FiLock, FiCode, FiBarChart2 } from 'react-icons/fi';
import useUpload from '../hooks/useUpload';

export default function Dashboard() {
  const { uploadState, handleUpload } = useUpload();
  const [selectedFile, setSelectedFile] = useState(null);
  const [visibleSections, setVisibleSections] = useState(new Set(['hero']));

  useEffect(() => {
    const handleScroll = () => {
      const sections = document.querySelectorAll('.scroll-section');
      const newVisibleSections = new Set(['hero']);

      sections.forEach((section) => {
        const rect = section.getBoundingClientRect();
        if (rect.top < window.innerHeight * 0.8) {
          newVisibleSections.add(section.id);
        }
      });

      setVisibleSections(newVisibleSections);
    };

    window.addEventListener('scroll', handleScroll);
    handleScroll(); // Check initial visibility

    return () => window.removeEventListener('scroll', handleScroll);
  }, []);

  const handleFileSelect = (event) => {
    const file = event.target.files[0];
    setSelectedFile(file);
  };

  const handleSubmit = async () => {
    if (selectedFile) {
      await handleUpload(selectedFile);
    }
  };

  const getRiskColor = (score) => {
    if (score >= 80) return 'text-red-500';
    if (score >= 50) return 'text-yellow-500';
    return 'text-green-500';
  };

  const getRiskIcon = (score) => {
    if (score >= 80) return <FiAlertTriangle className="text-red-500" size={24} />;
    if (score >= 50) return <FiShield className="text-yellow-500" size={24} />;
    return <FiCheckCircle className="text-green-500" size={24} />;
  };

  return (
    <div className="dashboard">
      {/* Hero Section */}
      <section className="hero-section">
        <div className="hero-content">
          <div className="hero-text">
            <h1 className="hero-title">
              <span className="gradient-text">Post-Deployment</span>
              <br />
              <span className="hero-subtitle">Sentry</span>
            </h1>
            <p className="hero-description">
              Detect hidden risks before your deployment breaks production.
              Get instant security analysis and performance insights for your projects.
            </p>
            <div className="hero-stats">
              <div className="stat">
                <span className="stat-number">99.9%</span>
                <span className="stat-label">Accuracy</span>
              </div>
              <div className="stat">
                <span className="stat-number"></span>
                <span className="stat-label">Analysis Time</span>
              </div>
              <div className="stat">
                <span className="stat-number">50+</span>
                <span className="stat-label">Risk Patterns</span>
              </div>
            </div>
          </div>
          <div className="hero-visual">
            <div className="floating-shield">
              <FiShield size={120} />
            </div>
          </div>
        </div>
        <div className="scroll-indicator">
          <span>Scroll to explore</span>
          <div className="scroll-arrow">↓</div>
        </div>
      </section>

      {/* Features Section */}
      <section id="features" className={`features-section scroll-section ${visibleSections.has('features') ? 'visible' : ''}`}>
        <div className="section-container">
          <div className="section-header">
            <h2>Advanced Risk Detection</h2>
            <p>Comprehensive analysis covering multiple aspects of your deployment</p>
          </div>

          <div className="features-grid">
            <div className="feature-card">
              <div className="feature-icon">
                <FiShield size={40} />
              </div>
              <h3>Security Scanning</h3>
              <p>Detect vulnerabilities, exposed secrets, and security misconfigurations</p>
            </div>

            <div className="feature-card">
              <div className="feature-icon">
                <FiTrendingUp size={40} />
              </div>
              <h3>Performance Analysis</h3>
              <p>Identify performance bottlenecks and optimization opportunities</p>
            </div>

            <div className="feature-card">
              <div className="feature-icon">
                <FiCode size={40} />
              </div>
              <h3>Code Quality</h3>
              <p>Analyze code patterns, dependencies, and best practices compliance</p>
            </div>

            <div className="feature-card">
              <div className="feature-icon">
                <FiLock size={40} />
              </div>
              <h3>Compliance Check</h3>
              <p>Ensure adherence to industry standards and regulatory requirements</p>
            </div>

            <div className="feature-card">
              <div className="feature-icon">
                <FiEye size={40} />
              </div>
              <h3>Dependency Audit</h3>
              <p>Scan for vulnerable dependencies and outdated packages</p>
            </div>

            <div className="feature-card">
              <div className="feature-icon">
                <FiBarChart2 size={40} />
              </div>
              <h3>Risk Scoring</h3>
              <p>Get comprehensive risk scores with detailed issue breakdowns</p>
            </div>
          </div>
        </div>
      </section>

      {/* How It Works Section */}
      <section id="how-it-works" className={`how-it-works-section scroll-section ${visibleSections.has('how-it-works') ? 'visible' : ''}`}>
        <div className="section-container">
          <div className="section-header">
            <h2>How It Works</h2>
            <p>Simple three-step process to secure your deployments</p>
          </div>

          <div className="steps-container">
            <div className="step">
              <div className="step-number">1</div>
              <div className="step-content">
                <h3>Upload Project</h3>
                <p>Upload your project files, logs, or configuration for analysis</p>
              </div>
            </div>

            <div className="step-arrow">→</div>

            <div className="step">
              <div className="step-number">2</div>
              <div className="step-content">
                <h3>AI Analysis</h3>
                <p>Our advanced AI scans for security risks and performance issues</p>
              </div>
            </div>

            <div className="step-arrow">→</div>

            <div className="step">
              <div className="step-number">3</div>
              <div className="step-content">
                <h3>Get Results</h3>
                <p>Receive detailed risk assessment and actionable recommendations</p>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Upload Section */}
      <section id="upload" className={`upload-section scroll-section ${visibleSections.has('upload') ? 'visible' : ''}`}>
        <div className="upload-content">
          <div className="upload-header">
            <h2>Analyze Your Project</h2>
            <p>Upload your project files for comprehensive risk analysis</p>
          </div>

          <div className="upload-area">
            <div className="upload-zone">
              <input
                type="file"
                id="file-upload"
                onChange={handleFileSelect}
                accept=".zip,.log,.json,.yml,.yaml,.txt"
                className="file-input"
              />
              <label htmlFor="file-upload" className="upload-label">
                <div className="upload-icon">
                  <FiUpload size={64} />
                </div>
                <div className="upload-text">
                  <span className="primary-text">Choose file or drag here</span>
                  <span className="secondary-text">Supports ZIP, LOG, JSON, YAML files</span>
                </div>
              </label>
            </div>

            {selectedFile && (
              <div className="file-info">
                <div className="file-details">
                  <FiCheckCircle className="file-check" />
                  <div>
                    <p className="file-name">{selectedFile.name}</p>
                    <p className="file-size">{(selectedFile.size / 1024 / 1024).toFixed(2)} MB</p>
                  </div>
                </div>
              </div>
            )}

            <button
              onClick={handleSubmit}
              disabled={!selectedFile || uploadState.loading}
              className="analyze-btn"
            >
              {uploadState.loading ? (
                <>
                  <FiZap className="loading-icon" />
                  Analyzing...
                </>
              ) : (
                <>
                  <FiUpload />
                  Analyze Project
                </>
              )}
            </button>
          </div>

          {uploadState.error && (
            <div className="error-message">
              <FiAlertTriangle />
              <span>{uploadState.error}</span>
            </div>
          )}
        </div>
      </section>

      {/* Result Section */}
      {uploadState.result && (
        <section className="result-section">
          <div className="result-content">
            <h2>Analysis Results</h2>

            <div className="risk-score">
              {getRiskIcon(uploadState.result.riskScore)}
              <div>
                <h3>Risk Score: {uploadState.result.riskScore}/100</h3>
                <p className={`risk-level ${getRiskColor(uploadState.result.riskScore)}`}>
                  {uploadState.result.riskScore >= 80 ? 'Critical' :
                   uploadState.result.riskScore >= 50 ? 'Warning' : 'Safe'}
                </p>
              </div>
            </div>

            <div className="issues-list">
              <h3>Detected Issues</h3>
              {uploadState.result.issues && uploadState.result.issues.length > 0 ? (
                <ul>
                  {uploadState.result.issues.map((issue, index) => (
                    <li key={index} className="issue-item">
                      <FiAlertTriangle className="issue-icon" />
                      <span>{issue}</span>
                    </li>
                  ))}
                </ul>
              ) : (
                <p className="no-issues">No critical issues detected! 🎉</p>
              )}
            </div>
          </div>
        </section>
      )}
    </div>
  );
}
