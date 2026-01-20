import { useState, useEffect } from 'react';
import { FiPlus, FiTrash2, FiCopy, FiExternalLink, FiRefreshCw, FiCheck } from 'react-icons/fi';
import { createProject, fetchProjects, deleteProject } from '../api/projects';

/**
 * ProjectSetup Page - Register and manage monitored projects
 */
export default function ProjectSetup({ onSelectProject }) {
    const [projects, setProjects] = useState([]);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState(null);
    const [showForm, setShowForm] = useState(false);
    const [copiedId, setCopiedId] = useState(null);

    // Form state
    const [formData, setFormData] = useState({
        name: '',
        url: '',
        description: ''
    });
    const [submitting, setSubmitting] = useState(false);

    useEffect(() => {
        loadProjects();
    }, []);

    const loadProjects = async () => {
        try {
            setLoading(true);
            const data = await fetchProjects();
            setProjects(data);
            setError(null);
        } catch (err) {
            setError(err.message);
        } finally {
            setLoading(false);
        }
    };

    const handleSubmit = async (e) => {
        e.preventDefault();
        if (!formData.name.trim()) return;

        try {
            setSubmitting(true);
            await createProject(formData);
            setFormData({ name: '', url: '', description: '' });
            setShowForm(false);
            loadProjects();
        } catch (err) {
            setError(err.message);
        } finally {
            setSubmitting(false);
        }
    };

    const handleDelete = async (projectId) => {
        if (!confirm('Are you sure you want to delete this project?')) return;

        try {
            await deleteProject(projectId);
            loadProjects();
        } catch (err) {
            setError(err.message);
        }
    };

    const copyWebhook = (webhookUrl) => {
        const fullUrl = `http://localhost:8000${webhookUrl}`;
        navigator.clipboard.writeText(fullUrl);
        setCopiedId(webhookUrl);
        setTimeout(() => setCopiedId(null), 2000);
    };

    return (
        <div className="project-setup-page">
            <div className="page-header">
                <h1>🎯 Monitored Projects</h1>
                <p>Register external projects to monitor. Send logs via webhook to get real-time insights.</p>
            </div>

            {error && (
                <div className="error-banner">
                    <span>{error}</span>
                    <button onClick={() => setError(null)}>✕</button>
                </div>
            )}

            <div className="actions-bar">
                <button className="add-btn" onClick={() => setShowForm(!showForm)}>
                    <FiPlus />
                    <span>Add Project</span>
                </button>
                <button className="refresh-btn" onClick={loadProjects} disabled={loading}>
                    <FiRefreshCw className={loading ? 'spinning' : ''} />
                </button>
            </div>

            {showForm && (
                <form className="project-form" onSubmit={handleSubmit}>
                    <h3>Register New Project</h3>
                    <div className="form-group">
                        <label>Project Name *</label>
                        <input
                            type="text"
                            value={formData.name}
                            onChange={(e) => setFormData({ ...formData, name: e.target.value })}
                            placeholder="My Production API"
                            required
                        />
                    </div>
                    <div className="form-group">
                        <label>URL (optional)</label>
                        <input
                            type="text"
                            value={formData.url}
                            onChange={(e) => setFormData({ ...formData, url: e.target.value })}
                            placeholder="myapp.com or https://myapp.com"
                        />
                    </div>
                    <div className="form-group">
                        <label>Description (optional)</label>
                        <textarea
                            value={formData.description}
                            onChange={(e) => setFormData({ ...formData, description: e.target.value })}
                            placeholder="Brief description of the project"
                            rows={2}
                        />
                    </div>
                    <div className="form-actions">
                        <button type="button" className="cancel-btn" onClick={() => setShowForm(false)}>
                            Cancel
                        </button>
                        <button type="submit" className="submit-btn" disabled={submitting}>
                            {submitting ? 'Creating...' : 'Create Project'}
                        </button>
                    </div>
                </form>
            )}

            <div className="projects-list">
                {loading ? (
                    <div className="loading">Loading projects...</div>
                ) : projects.length === 0 ? (
                    <div className="empty-state">
                        <p>No projects yet. Click "Add Project" to get started.</p>
                    </div>
                ) : (
                    projects.map((project) => (
                        <div key={project.id} className="project-card">
                            <div className="project-header">
                                <h3>{project.name}</h3>
                                <div className="project-actions">
                                    <button
                                        className="view-btn"
                                        onClick={() => onSelectProject && onSelectProject(project.id)}
                                    >
                                        View Insights
                                    </button>
                                    <button className="delete-btn" onClick={() => handleDelete(project.id)}>
                                        <FiTrash2 />
                                    </button>
                                </div>
                            </div>

                            {project.url && (
                                <p className="project-url">
                                    <FiExternalLink />
                                    <a href={project.url} target="_blank" rel="noopener noreferrer">
                                        {project.url}
                                    </a>
                                </p>
                            )}

                            {project.description && (
                                <p className="project-desc">{project.description}</p>
                            )}

                            <div className="webhook-section">
                                <label>Webhook URL (send logs here):</label>
                                <div className="webhook-url">
                                    <code>POST http://localhost:8000{project.webhook_url}</code>
                                    <button
                                        className="copy-btn"
                                        onClick={() => copyWebhook(project.webhook_url)}
                                        title="Copy to clipboard"
                                    >
                                        {copiedId === project.webhook_url ? <FiCheck /> : <FiCopy />}
                                    </button>
                                </div>
                            </div>

                            <div className="project-meta">
                                <span>Created: {new Date(project.created_at).toLocaleDateString()}</span>
                                {project.last_log_at && (
                                    <span>Last log: {new Date(project.last_log_at).toLocaleString()}</span>
                                )}
                            </div>
                        </div>
                    ))
                )}
            </div>

            <div className="webhook-help">
                <h3>📤 How to Send Logs</h3>
                <p>Send logs to your webhook URL using HTTP POST:</p>
                <pre>{`curl -X POST http://localhost:8000/ingest/YOUR_TOKEN \\
  -H "Content-Type: application/json" \\
  -d '{"level": "error", "message": "Something failed", "source": "api-service"}'`}</pre>
                <p>Or send multiple logs at once:</p>
                <pre>{`curl -X POST http://localhost:8000/ingest/YOUR_TOKEN \\
  -H "Content-Type: application/json" \\
  -d '{"logs": [
    {"level": "error", "message": "Error 1"},
    {"level": "info", "message": "Log 2"}
  ]}'`}</pre>
            </div>
        </div>
    );
}
