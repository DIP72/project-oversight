document.addEventListener('DOMContentLoaded', function() {
    const incidentsDiv = document.getElementById('incidents');
    const refreshBtn = document.getElementById('refresh');

    function fetchIncidents() {
        fetch('http://localhost:8000/incidents')
            .then(response => response.json())
            .then(data => {
                incidentsDiv.innerHTML = '';
                if (data.length === 0) {
                    incidentsDiv.innerHTML = '<p>No incidents yet.</p>';
                    return;
                }
                data.forEach(incident => {
                    const incidentDiv = document.createElement('div');
                    incidentDiv.className = 'incident';
                    incidentDiv.innerHTML = `
                        <h3>${incident.incident_id} - ${incident.service}</h3>
                        <p><strong>Status:</strong> <span class="status ${incident.status}">${incident.status}</span></p>
                        <p><strong>Commit:</strong> ${incident.deployment_commit}</p>
                        <p><strong>Timestamp:</strong> ${new Date(incident.timestamp).toLocaleString()}</p>
                        <p><strong>Risk Score:</strong> ${incident.risk_score}</p>
                        <p><strong>Metrics:</strong> ${JSON.stringify(incident.metrics_summary)}</p>
                        <p><strong>Logs:</strong> ${incident.logs_summary.join(', ')}</p>
                        <button onclick="updateStatus('${incident.incident_id}', 'closed')">Close</button>
                        <button onclick="updateStatus('${incident.incident_id}', 'resolved')">Resolve</button>
                    `;
                    incidentsDiv.appendChild(incidentDiv);
                });
            })
            .catch(error => console.error('Error fetching incidents:', error));
    }

    window.updateStatus = function(incidentId, status) {
        fetch(`http://localhost:8000/incidents/${incidentId}/status?status=${status}`, {
            method: 'PUT'
        })
        .then(response => response.json())
        .then(data => {
            alert(data.message);
            fetchIncidents();
        })
        .catch(error => console.error('Error updating status:', error));
    };

    refreshBtn.addEventListener('click', fetchIncidents);
    fetchIncidents(); // Load incidents on page load
});
