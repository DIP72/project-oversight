import { useState } from 'react';
import { FiActivity, FiSearch, FiPause, FiPlay, FiRefreshCw, FiAlertCircle, FiInfo, FiAlertTriangle } from 'react-icons/fi';
import useLogs from '../hooks/useLogs';

/**
 * LiveLogs Page - Real-time log viewer with filtering and search
 */
export default function LiveLogs() {
    const [selectedService, setSelectedService] = useState('');
    const [searchQuery, setSearchQuery] = useState('');
    const [timeRange, setTimeRange] = useState(5);

    const {
        logs,
        services,
        loading,
        error,
        isPolling,
        lastUpdated,
        togglePolling,
        refresh
    } = useLogs({
        service: selectedService || null,
        minutes: timeRange,
        limit: 200,
        search: searchQuery || null,
        interval: 5000
    });

    const getLevelIcon = (level) => {
        switch (level) {
            case 'error':
                return <FiAlertCircle className="log-level-icon error" />;
            case 'warning':
                return <FiAlertTriangle className="log-level-icon warning" />;
            default:
                return <FiInfo className="log-level-icon info" />;
        }
    };

    const getLevelClass = (level) => {
        switch (level) {
            case 'error':
                return 'log-entry error';
            case 'warning':
                return 'log-entry warning';
            case 'debug':
                return 'log-entry debug';
            default:
                return 'log-entry info';
        }
    };

    const formatTimestamp = (timestamp) => {
        return new Date(timestamp).toLocaleTimeString('en-US', {
            hour12: false,
            hour: '2-digit',
            minute: '2-digit',
            second: '2-digit'
        });
    };

    return (
        <div className="live-logs-page">
            <div className="logs-header">
                <div className="logs-title">
                    <FiActivity className="title-icon" />
                    <h1>Live Logs</h1>
                    {isPolling && <span className="live-indicator">● LIVE</span>}
                </div>

                <div className="logs-controls">
                    {/* Service Selector */}
                    <div className="control-group">
                        <label>Service</label>
                        <select
                            value={selectedService}
                            onChange={(e) => setSelectedService(e.target.value)}
                            className="service-select"
                        >
                            <option value="">All Services</option>
                            {services.map((service) => (
                                <option key={service} value={service}>
                                    {service}
                                </option>
                            ))}
                        </select>
                    </div>

                    {/* Time Range */}
                    <div className="control-group">
                        <label>Time Range</label>
                        <select
                            value={timeRange}
                            onChange={(e) => setTimeRange(parseInt(e.target.value))}
                            className="time-select"
                        >
                            <option value={1}>1 minute</option>
                            <option value={5}>5 minutes</option>
                            <option value={15}>15 minutes</option>
                            <option value={30}>30 minutes</option>
                            <option value={60}>1 hour</option>
                        </select>
                    </div>

                    {/* Search */}
                    <div className="control-group search-group">
                        <label>Search</label>
                        <div className="search-input-wrapper">
                            <FiSearch className="search-icon" />
                            <input
                                type="text"
                                value={searchQuery}
                                onChange={(e) => setSearchQuery(e.target.value)}
                                placeholder="Filter logs..."
                                className="search-input"
                            />
                        </div>
                    </div>

                    {/* Action Buttons */}
                    <div className="action-buttons">
                        <button
                            onClick={togglePolling}
                            className={`action-btn ${isPolling ? 'pause' : 'play'}`}
                            title={isPolling ? 'Pause' : 'Resume'}
                        >
                            {isPolling ? <FiPause /> : <FiPlay />}
                        </button>
                        <button
                            onClick={refresh}
                            className="action-btn refresh"
                            title="Refresh now"
                            disabled={loading}
                        >
                            <FiRefreshCw className={loading ? 'spinning' : ''} />
                        </button>
                    </div>
                </div>

                {lastUpdated && (
                    <div className="last-updated">
                        Last updated: {lastUpdated.toLocaleTimeString()}
                    </div>
                )}
            </div>

            {error && (
                <div className="logs-error">
                    <FiAlertCircle />
                    <span>{error}</span>
                </div>
            )}

            <div className="logs-container">
                {logs.length === 0 ? (
                    <div className="no-logs">
                        {loading ? (
                            <p>Loading logs...</p>
                        ) : (
                            <p>No logs found for the selected criteria.</p>
                        )}
                    </div>
                ) : (
                    <div className="logs-list">
                        {logs.map((log, index) => (
                            <div key={`${log.timestamp_ns}-${index}`} className={getLevelClass(log.level)}>
                                <span className="log-timestamp">{formatTimestamp(log.timestamp)}</span>
                                <span className="log-service">{log.service}</span>
                                {getLevelIcon(log.level)}
                                <span className="log-message">{log.message}</span>
                            </div>
                        ))}
                    </div>
                )}
            </div>

            <div className="logs-footer">
                <span className="log-count">{logs.length} entries</span>
                {selectedService && <span className="filter-badge">Service: {selectedService}</span>}
                {searchQuery && <span className="filter-badge">Search: "{searchQuery}"</span>}
            </div>
        </div>
    );
}
