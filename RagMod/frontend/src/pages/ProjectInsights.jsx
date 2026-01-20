import { useState, useEffect } from 'react';
import { FiArrowLeft, FiRefreshCw, FiAlertTriangle, FiTrendingUp, FiTrendingDown, FiMinus, FiAlertCircle, FiCheckCircle, FiClock } from 'react-icons/fi';
import { fetchProject, fetchProjectInsights, fetchProjectLogs } from '../api/projects';

/**
 * ProjectInsights Page - Real-time insights dashboard for a project
 */
export default function ProjectInsights({ projectId, onBack }) {
    const [project, setProject] = useState(null);
    const [insights, setInsights] = useState(null);
    const [logs, setLogs] = useState([]);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState(null);
    const [timeWindow, setTimeWindow] = useState(60);
    const [autoRefresh, setAutoRefresh] = useState(true);

    useEffect(() => {
        loadData();

        let interval;
        if (autoRefresh) {
            interval = setInterval(loadData, 10000); // Refresh every 10 seconds
        }

        return () => {
            if (interval) clearInterval(interval);
        };
    }, [projectId, timeWindow, autoRefresh]);

    const loadData = async () => {
        try {
            const [projectData, insightsData, logsData] = await Promise.all([
                fetchProject(projectId),
                fetchProjectInsights(projectId, timeWindow),
                fetchProjectLogs(projectId, { limit: 50 })
            ]);

            setProject(projectData);
            setInsights(insightsData.insights);
            setLogs(logsData.logs || []);
            setError(null);
        } catch (err) {
            setError(err.message);
        } finally {
            setLoading(false);
        }
    };

    const getRiskColor = (score) => {
        if (score >= 70) return 'critical';
        if (score >= 50) return 'high';
        if (score >= 30) return 'medium';
        return 'low';
    };

    const getTrendIcon = (trend) => {
        switch (trend) {
            case 'increasing':
                return <FiTrendingUp className="trend-icon increasing" />;
            case 'decreasing':
                return <FiTrendingDown className="trend-icon decreasing" />;
            default:
                return <FiMinus className="trend-icon stable" />;
        }
    };

    if (loading) {
        return (
            <div className="insights-page loading">
                <p>Loading insights...</p>
            </div>
        );
    }

    return (
        <div className="insights-page">
            <div className="insights-header">
                <button className="back-btn" onClick={onBack}>
                    <FiArrowLeft /> Back
                </button>
                <div className="header-content">
                    <h1>{project?.name || 'Project'}</h1>
                    {project?.url && <a href={project.url} target="_blank" rel="noopener noreferrer">{project.url}</a>}
                </div>
                <div className="header-actions">
                    <select value={timeWindow} onChange={(e) => setTimeWindow(parseInt(e.target.value))}>
                        <option value={15}>Last 15 mins</option>
                        <option value={60}>Last 1 hour</option>
                        <option value={360}>Last 6 hours</option>
                        <option value={1440}>Last 24 hours</option>
                    </select>
                    <button
                        className={`auto-refresh-btn ${autoRefresh ? 'active' : ''}`}
                        onClick={() => setAutoRefresh(!autoRefresh)}
                    >
                        <FiRefreshCw className={autoRefresh ? 'spinning-slow' : ''} />
                        {autoRefresh ? 'Auto' : 'Manual'}
                    </button>
                </div>
            </div>

            {error && (
                <div className="error-banner">
                    <FiAlertCircle /> {error}
                </div>
            )}

            {insights && (
                <>
                    {/* Status Banner */}
                    <div className={`status-banner ${insights.summary?.status}`}>
                        {insights.summary?.status === 'critical' && <FiAlertTriangle />}
                        {insights.summary?.status === 'warning' && <FiAlertCircle />}
                        {insights.summary?.status === 'healthy' && <FiCheckCircle />}
                        <span>{insights.summary?.message}</span>
                    </div>

                    {/* Metrics Cards */}
                    <div className="metrics-grid">
                        <div className={`metric-card risk ${getRiskColor(insights.risk?.score)}`}>
                            <div className="metric-label">Risk Score</div>
                            <div className="metric-value">{insights.risk?.score || 0}</div>
                            <div className="metric-sublabel">{insights.risk?.level?.toUpperCase()}</div>
                        </div>

                        <div className="metric-card error-rate">
                            <div className="metric-label">Error Rate</div>
                            <div className="metric-value">
                                {insights.error_rates?.current?.error_rate || 0}%
                                {getTrendIcon(insights.error_rates?.trend)}
                            </div>
                            <div className="metric-sublabel">
                                {insights.error_rates?.current?.error_count || 0} errors / {insights.error_rates?.current?.total_logs || 0} logs
                            </div>
                        </div>

                        <div className="metric-card trend">
                            <div className="metric-label">Trend</div>
                            <div className={`metric-value trend-${insights.error_rates?.trend}`}>
                                {insights.error_rates?.trend === 'increasing' && '📈 Increasing'}
                                {insights.error_rates?.trend === 'decreasing' && '📉 Decreasing'}
                                {insights.error_rates?.trend === 'stable' && '➡️ Stable'}
                            </div>
                            <div className="metric-sublabel">
                                vs previous {timeWindow} mins
                            </div>
                        </div>

                        <div className="metric-card logs-count">
                            <div className="metric-label">Logs Received</div>
                            <div className="metric-value">{insights.error_rates?.current?.total_logs || 0}</div>
                            <div className="metric-sublabel">in last {timeWindow} mins</div>
                        </div>
                    </div>

                    {/* Anomalies */}
                    {insights.anomalies && insights.anomalies.length > 0 && (
                        <div className="anomalies-section">
                            <h2>⚠️ Anomalies Detected</h2>
                            <div className="anomalies-list">
                                {insights.anomalies.map((anomaly, idx) => (
                                    <div key={idx} className={`anomaly-card ${anomaly.severity}`}>
                                        <div className="anomaly-header">
                                            <FiAlertTriangle />
                                            <span className="anomaly-type">{anomaly.type.replace('_', ' ')}</span>
                                            <span className={`severity-badge ${anomaly.severity}`}>{anomaly.severity}</span>
                                        </div>
                                        <p className="anomaly-message">{anomaly.message}</p>
                                        <span className="anomaly-time">
                                            <FiClock /> {new Date(anomaly.timestamp).toLocaleTimeString()}
                                        </span>
                                    </div>
                                ))}
                            </div>
                        </div>
                    )}

                    {/* Top Errors */}
                    {insights.top_errors && insights.top_errors.length > 0 && (
                        <div className="top-errors-section">
                            <h2>🔥 Top Errors</h2>
                            <div className="errors-list">
                                {insights.top_errors.map((err, idx) => (
                                    <div key={idx} className="error-item">
                                        <span className="error-count">{err.count}x</span>
                                        <span className="error-message">{err.message}</span>
                                        <span className="error-time">Last: {new Date(err.last_seen).toLocaleTimeString()}</span>
                                    </div>
                                ))}
                            </div>
                        </div>
                    )}

                    {/* Recent Logs */}
                    <div className="recent-logs-section">
                        <h2>📜 Recent Logs</h2>
                        <div className="logs-container compact">
                            {logs.length === 0 ? (
                                <p className="no-logs">No logs received yet. Send logs to your webhook URL.</p>
                            ) : (
                                logs.slice(0, 20).map((log) => (
                                    <div key={log.id} className={`log-entry ${log.level}`}>
                                        <span className="log-time">{new Date(log.timestamp).toLocaleTimeString()}</span>
                                        <span className={`log-level ${log.level}`}>{log.level.toUpperCase()}</span>
                                        <span className="log-source">{log.source || '-'}</span>
                                        <span className="log-message">{log.message}</span>
                                    </div>
                                ))
                            )}
                        </div>
                    </div>
                </>
            )}
        </div>
    );
}
