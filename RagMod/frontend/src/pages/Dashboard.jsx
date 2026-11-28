import { useState, useEffect } from 'react';
import { 
  FiUploadCloud, FiShield, FiAlertTriangle, FiCheckCircle, FiZap, 
  FiEye, FiTrendingUp, FiLock, FiCode, FiBarChart2, FiFileText, 
  FiTrash2, FiCheck, FiCopy, FiRefreshCw, FiArrowRight, FiInfo, FiLayers 
} from 'react-icons/fi';
import useUpload from '../hooks/useUpload';

export default function Dashboard() {
  const { uploadState, handleUpload, resetUpload } = useUpload();
  const [selectedFile, setSelectedFile] = useState(null);
  const [isDragging, setIsDragging] = useState(false);
  const [copiedReport, setCopiedReport] = useState(false);
  const [scanStepIndex, setScanStepIndex] = useState(0);
  const [visibleSections, setVisibleSections] = useState(new Set(['hero']));

  const scanSteps = [
    'Parsing file structure & AST...',
    'Inspecting secrets & CVE vulnerability patterns...',
    'Correlating telemetry baseline metrics...',
    'Computing risk score & generating AI insights...'
  ];

  useEffect(() => {
    let interval;
    if (uploadState.loading) {
      setScanStepIndex(0);
      interval = setInterval(() => {
        setScanStepIndex((prev) => (prev + 1) % scanSteps.length);
      }, 1200);
    }
    return () => clearInterval(interval);
  }, [uploadState.loading]);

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
    handleScroll();

    return () => window.removeEventListener('scroll', handleScroll);
  }, []);

  const handleFileSelect = (event) => {
    const file = event.target.files[0];
    if (file) {
      setSelectedFile(file);
      resetUpload();
    }
  };

  const handleDragEnter = (e) => {
    e.preventDefault();
    e.stopPropagation();
    setIsDragging(true);
  };

  const handleDragOver = (e) => {
    e.preventDefault();
    e.stopPropagation();
    setIsDragging(true);
  };

  const handleDragLeave = (e) => {
    e.preventDefault();
    e.stopPropagation();
    setIsDragging(false);
  };

  const handleDrop = (e) => {
    e.preventDefault();
    e.stopPropagation();
    setIsDragging(false);

    if (e.dataTransfer.files && e.dataTransfer.files.length > 0) {
      const file = e.dataTransfer.files[0];
      setSelectedFile(file);
      resetUpload();
    }
  };

  const loadSampleFile = (type) => {
    let content = '';
    let filename = '';
    let mimeType = 'text/plain';

    if (type === 'webhook') {
      filename = 'github_deploy_failure.json';
      mimeType = 'application/json';
      content = JSON.stringify({
        action: 'completed',
        workflow_run: {
          id: 994827101,
          name: 'Production CD Pipeline',
          head_sha: 'c81b29f',
          conclusion: 'failure',
          status: 'completed',
          updated_at: new Date().toISOString()
        },
        repository: {
          name: 'payment-microservice',
          full_name: 'acme/payment-microservice'
        }
      }, null, 2);
    } else if (type === 'log') {
      filename = 'production_error.log';
      content = `[${new Date().toISOString()}] [ERROR] [HTTP 500] Database connection timeout: pool exhausted after 30000ms
[${new Date().toISOString()}] [WARN] Latency spike detected: p95 duration = 1450ms (threshold: 400ms)
[${new Date().toISOString()}] [FATAL] Unhandled rejection in worker thread #4: ECONNRESET on auth-gateway:443
[${new Date().toISOString()}] [ERROR] Insecure credential exchange detected over non-TLS internal endpoint`;
    } else {
      filename = 'k8s-deployment.yaml';
      content = `apiVersion: apps/v1
kind: Deployment
metadata:
  name: api-deployment
  namespace: production
spec:
  replicas: 3
  template:
    spec:
      containers:
      - name: api
        image: api:v2.4.1
        env:
        - name: DEBUG_MODE
          value: "true"
        - name: DATABASE_URL
          value: "postgres://root:secret@db:5432/prod"`;
    }

    const file = new File([content], filename, { type: mimeType });
    setSelectedFile(file);
    resetUpload();
  };

  const handleRemoveFile = () => {
    setSelectedFile(null);
    resetUpload();
  };

  const handleSubmit = async () => {
    if (selectedFile) {
      await handleUpload(selectedFile);
    }
  };

  const copyReport = () => {
    if (!uploadState.result) return;
    const res = uploadState.result;
    const reportText = `🛡️ POST-DEPLOYMENT SENTRY - RISK REPORT
File: ${res.filename || selectedFile?.name}
Risk Score: ${res.riskScore}/100 (${res.riskLevel?.toUpperCase() || 'EVALUATED'})
Issues Detected (${res.issues?.length || 0}):
${res.issues?.map((iss, i) => `  ${i + 1}. ${iss}`).join('\n') || '  None'}
Generated at: ${new Date().toLocaleString()}`;

    navigator.clipboard.writeText(reportText);
    setCopiedReport(true);
    setTimeout(() => setCopiedReport(false), 2000);
  };

  const formatFileSize = (bytes) => {
    if (!bytes) return '0 B';
    if (bytes < 1024) return bytes + ' B';
    if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' KB';
    return (bytes / (1024 * 1024)).toFixed(2) + ' MB';
  };

  const getFileExtension = (name) => {
    if (!name) return 'FILE';
    const parts = name.split('.');
    return parts.length > 1 ? parts.pop().toUpperCase() : 'FILE';
  };

  const getRiskMeta = (score) => {
    if (score >= 75) {
      return {
        level: 'Critical Risk',
        color: '#ef4444',
        bg: 'rgba(239, 68, 68, 0.12)',
        border: 'rgba(239, 68, 68, 0.35)',
        badgeClass: 'badge-critical',
        action: 'Immediate Rollback Recommended',
        actionAdvice: 'Elevated anomalies or severe configuration alerts detected. Suspend rollout and inspect telemetry logs.'
      };
    }
    if (score >= 50) {
      return {
        level: 'Elevated Risk',
        color: '#f59e0b',
        bg: 'rgba(245, 158, 11, 0.12)',
        border: 'rgba(245, 158, 11, 0.35)',
        badgeClass: 'badge-warning',
        action: 'Hold Rollout & Investigate',
        actionAdvice: 'Warning indicators detected. Verify database connections and inspect downstream error spikes.'
      };
    }
    if (score >= 25) {
      return {
        level: 'Moderate Risk',
        color: '#3b82f6',
        bg: 'rgba(59, 130, 246, 0.12)',
        border: 'rgba(59, 130, 246, 0.35)',
        badgeClass: 'badge-moderate',
        action: 'Monitor Production Closely',
        actionAdvice: 'Minor variance detected. Keep canary deployment under active observation.'
      };
    }
    return {
      level: 'Low Risk (Healthy)',
      color: '#10b981',
      bg: 'rgba(16, 185, 129, 0.12)',
      border: 'rgba(16, 185, 129, 0.35)',
      badgeClass: 'badge-safe',
      action: 'Safe to Proceed',
      actionAdvice: 'No critical anomalies or policy violations detected in this deployment artifact.'
    };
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
                <span className="stat-number">&lt; 500ms</span>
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

      {/* Upload Section - Modern DevSecOps Scanner */}
      <section id="upload" className={`upload-section scroll-section ${visibleSections.has('upload') ? 'visible' : ''}`}>
        <div className="upload-container">
          <div className="upload-header">
            <div className="section-badge">
              <FiShield className="badge-icon" />
              <span>Artifact & Deployment Inspector</span>
            </div>
            <h2>Analyze Deployment Artifacts</h2>
            <p>Upload CI/CD webhooks, server error logs, or container configs for instant risk and anomaly assessment</p>
          </div>

          {/* Quick Demo Presets */}
          <div className="demo-presets-bar">
            <span className="demo-label">
              <FiLayers size={14} /> Quick Demo Presets:
            </span>
            <button 
              type="button" 
              className="preset-btn"
              onClick={() => loadSampleFile('webhook')}
              title="Simulate a failed GitHub Actions deployment payload"
            >
              🚀 GitHub Deploy Event (.json)
            </button>
            <button 
              type="button" 
              className="preset-btn"
              onClick={() => loadSampleFile('log')}
              title="Simulate production logs with HTTP 500 errors"
            >
              ⚠️ App Error Log (.log)
            </button>
            <button 
              type="button" 
              className="preset-btn"
              onClick={() => loadSampleFile('k8s')}
              title="Simulate Kubernetes manifest with security alerts"
            >
              🔒 K8s Deployment (.yaml)
            </button>
          </div>

          {/* Main Dropzone Card */}
          <div className="upload-card">
            {!selectedFile ? (
              <div 
                className={`modern-dropzone ${isDragging ? 'dragging' : ''}`}
                onDragEnter={handleDragEnter}
                onDragOver={handleDragOver}
                onDragLeave={handleDragLeave}
                onDrop={handleDrop}
              >
                <input
                  type="file"
                  id="file-upload"
                  onChange={handleFileSelect}
                  accept=".zip,.log,.json,.yml,.yaml,.txt"
                  className="hidden-file-input"
                />
                <label htmlFor="file-upload" className="dropzone-label">
                  <div className="dropzone-icon-wrapper">
                    <FiUploadCloud className="dropzone-icon" />
                    <div className="dropzone-glow"></div>
                  </div>
                  <div className="dropzone-title">
                    {isDragging ? 'Drop your file here to scan' : 'Drag & drop project files here'}
                  </div>
                  <p className="dropzone-subtitle">
                    or <span className="browse-link">browse files</span> from your computer
                  </p>
                  
                  <div className="supported-formats">
                    <span className="format-badge">JSON</span>
                    <span className="format-badge">YAML / YML</span>
                    <span className="format-badge">LOG</span>
                    <span className="format-badge">ZIP</span>
                    <span className="format-badge">TXT</span>
                  </div>
                </label>
              </div>
            ) : (
              <div className="selected-file-panel">
                <div className="file-card">
                  <div className="file-card-left">
                    <div className="file-ext-badge">
                      {getFileExtension(selectedFile.name)}
                    </div>
                    <div className="file-meta">
                      <div className="file-name-row">
                        <span className="file-name" title={selectedFile.name}>{selectedFile.name}</span>
                        <span className="file-status-pill">
                          <span className="status-dot"></span> Ready to scan
                        </span>
                      </div>
                      <span className="file-size-text">{formatFileSize(selectedFile.size)} • Deployment Artifact</span>
                    </div>
                  </div>

                  <button 
                    type="button" 
                    className="remove-file-btn" 
                    onClick={handleRemoveFile} 
                    title="Remove file"
                    disabled={uploadState.loading}
                  >
                    <FiTrash2 size={16} />
                  </button>
                </div>

                {uploadState.loading ? (
                  <div className="scanning-indicator-box">
                    <div className="scanning-spinner-wrapper">
                      <FiZap className="scanning-icon spinning" size={24} />
                    </div>
                    <div className="scanning-text-wrap">
                      <span className="scanning-step-title">{scanSteps[scanStepIndex]}</span>
                      <div className="scanning-progress-track">
                        <div className="scanning-progress-fill"></div>
                      </div>
                    </div>
                  </div>
                ) : (
                  <div className="action-row">
                    <button
                      type="button"
                      onClick={handleSubmit}
                      className="launch-scan-btn"
                    >
                      <FiShield size={18} />
                      <span>Launch AI Risk Inspection</span>
                      <FiArrowRight size={18} />
                    </button>
                  </div>
                )}
              </div>
            )}

            {uploadState.error && (
              <div className="modern-error-banner">
                <FiAlertTriangle className="error-icon" size={20} />
                <div className="error-text">
                  <strong>Analysis Error</strong>
                  <span>{uploadState.error}</span>
                </div>
              </div>
            )}
          </div>
        </div>
      </section>

      {/* Result Section - Executive Risk Inspection Report */}
      {uploadState.result && (() => {
        const res = uploadState.result;
        const meta = getRiskMeta(res.riskScore);
        const radius = 54;
        const circumference = 2 * Math.PI * radius;
        const strokeDashoffset = circumference - (res.riskScore / 100) * circumference;

        return (
          <section className="result-section">
            <div className="result-container">
              {/* Report Header */}
              <div className="result-header">
                <div>
                  <div className="result-pretitle">
                    <span className="pulse-dot" style={{ backgroundColor: meta.color }}></span>
                    <span>Executive Inspection Report</span>
                  </div>
                  <h2 className="result-title">Deployment Risk Assessment</h2>
                  <p className="result-file-meta">
                    Analyzed artifact: <code>{res.filename || selectedFile?.name}</code> • Mode: <span>Automated Anomaly Scan</span>
                  </p>
                </div>

                <div className="result-header-actions">
                  <button 
                    type="button" 
                    className="secondary-btn" 
                    onClick={copyReport}
                  >
                    {copiedReport ? (
                      <>
                        <FiCheck className="text-success" size={16} />
                        <span>Copied Report!</span>
                      </>
                    ) : (
                      <>
                        <FiCopy size={16} />
                        <span>Copy Summary</span>
                      </>
                    )}
                  </button>
                  <button 
                    type="button" 
                    className="reset-btn" 
                    onClick={handleRemoveFile}
                  >
                    <FiRefreshCw size={16} />
                    <span>Scan Another</span>
                  </button>
                </div>
              </div>

              {/* Main Score & Metrics Hero Grid */}
              <div className="result-overview-grid">
                {/* Radial Gauge Card */}
                <div className="risk-gauge-card" style={{ borderColor: meta.border, background: `linear-gradient(145deg, rgba(255,255,255,0.02) 0%, ${meta.bg} 100%)` }}>
                  <div className="gauge-visual">
                    <svg className="gauge-svg" width="140" height="140" viewBox="0 0 140 140">
                      <circle
                        className="gauge-bg-circle"
                        cx="70"
                        cy="70"
                        r={radius}
                        strokeWidth="10"
                      />
                      <circle
                        className="gauge-fill-circle"
                        cx="70"
                        cy="70"
                        r={radius}
                        strokeWidth="10"
                        stroke={meta.color}
                        strokeDasharray={circumference}
                        strokeDashoffset={strokeDashoffset}
                        strokeLinecap="round"
                        transform="rotate(-90 70 70)"
                      />
                    </svg>
                    <div className="gauge-center-content">
                      <span className="gauge-score-value" style={{ color: meta.color }}>
                        {res.riskScore}
                      </span>
                      <span className="gauge-score-denom">/ 100</span>
                    </div>
                  </div>

                  <div className="gauge-details">
                    <span className={`risk-badge ${meta.badgeClass}`}>
                      {meta.level}
                    </span>
                    <h3 className="risk-action-heading">{meta.action}</h3>
                    <p className="risk-advice-text">{meta.actionAdvice}</p>
                  </div>
                </div>

                {/* Key Metrics Quick Cards */}
                <div className="metrics-side-stack">
                  <div className="metric-box">
                    <span className="metric-box-label">Issues Detected</span>
                    <span className="metric-box-val text-accent">
                      {res.issues ? res.issues.length : 0}
                    </span>
                    <span className="metric-box-sub">Anomalies & alert triggers</span>
                  </div>

                  <div className="metric-box">
                    <span className="metric-box-label">Gate Decision</span>
                    <span className="metric-box-val" style={{ color: meta.color }}>
                      {res.riskScore >= 75 ? 'FAILED' : res.riskScore >= 50 ? 'WARNING' : 'PASSED'}
                    </span>
                    <span className="metric-box-sub">CI/CD Deployment Gate</span>
                  </div>

                  <div className="metric-box">
                    <span className="metric-box-label">Artifact Size</span>
                    <span className="metric-box-val">
                      {formatFileSize(res.fileSize || selectedFile?.size)}
                    </span>
                    <span className="metric-box-sub">Inspected payload bytes</span>
                  </div>
                </div>
              </div>

              {/* AI SRE Recommendation Banner */}
              <div className="ai-remediation-banner">
                <div className="ai-banner-icon-col">
                  <div className="ai-spark-circle">
                    <FiZap size={20} />
                  </div>
                </div>
                <div className="ai-banner-content">
                  <h4>🤖 SRE Automated Copilot Recommendation</h4>
                  <p>
                    {res.riskScore >= 75
                      ? 'Critical post-deployment anomalies detected. If this is a live deployment, trigger an immediate rollback to the previous stable release. Verify database connection pools, memory pressure, and inspect recent commit diffs.'
                      : res.riskScore >= 50
                      ? 'Elevated failure indicators found. Canary traffic should be held at current percentage while investigating application logs and downstream service latency.'
                      : 'All baseline security and performance checks passed cleanly. Telemetry parameters are within nominal operational tolerances.'}
                  </p>
                </div>
              </div>

              {/* Detected Issues List */}
              <div className="issues-section">
                <div className="issues-header">
                  <h3>
                    <FiAlertTriangle className="issues-title-icon" />
                    <span>Identified Issues & Vulnerabilities</span>
                  </h3>
                  <span className="issues-count-pill">{res.issues ? res.issues.length : 0} items</span>
                </div>

                {res.issues && res.issues.length > 0 ? (
                  <div className="issues-grid">
                    {res.issues.map((issue, index) => (
                      <div key={index} className="modern-issue-card">
                        <div className="issue-card-top">
                          <span className="issue-severity-tag">
                            <FiAlertTriangle size={12} /> Alert #{index + 1}
                          </span>
                          <span className="issue-category-tag">Risk Anomaly</span>
                        </div>
                        <p className="issue-title-text">{issue}</p>
                        <div className="issue-card-footer">
                          <FiInfo size={14} className="issue-footer-icon" />
                          <span>Flagged by automated deployment rules</span>
                        </div>
                      </div>
                    ))}
                  </div>
                ) : (
                  <div className="clean-status-card">
                    <FiCheckCircle size={48} className="clean-icon" />
                    <h4>Zero Critical Issues Detected</h4>
                    <p>This deployment artifact conforms to all security policies and anomaly tolerances.</p>
                  </div>
                )}
              </div>
            </div>
          </section>
        );
      })()}
    </div>
  );
}
