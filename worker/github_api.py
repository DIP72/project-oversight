"""
GitHub API Client

Provides functions to interact with GitHub REST API,
specifically for fetching workflow run logs.
"""

import httpx
import logging
import os
from typing import Optional, Dict, Any, List
from dataclasses import dataclass
import base64
import io
import zipfile

logger = logging.getLogger(__name__)

# Configuration
GITHUB_TOKEN = os.getenv("GITHUB_TOKEN", "")
GITHUB_API_BASE = "https://api.github.com"


@dataclass
class WorkflowLog:
    """Structure for workflow log data."""
    job_id: int
    job_name: str
    logs: str
    status: str
    conclusion: Optional[str]


class GitHubAPIClient:
    """Client for GitHub REST API operations."""
    
    def __init__(self, token: str = None):
        """
        Initialize the GitHub API client.
        
        Args:
            token: GitHub personal access token (PAT) or GitHub App token
        """
        self.token = token or GITHUB_TOKEN
        self.headers = {
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28"
        }
        if self.token:
            self.headers["Authorization"] = f"Bearer {self.token}"
        
        self.client = httpx.Client(
            base_url=GITHUB_API_BASE,
            headers=self.headers,
            timeout=60.0,
            follow_redirects=True
        )
    
    def _request(self, method: str, endpoint: str, **kwargs) -> Optional[httpx.Response]:
        """Make an API request with error handling."""
        try:
            response = self.client.request(method, endpoint, **kwargs)
            response.raise_for_status()
            return response
        except httpx.HTTPStatusError as e:
            logger.error(f"GitHub API error: {e.response.status_code} - {e.response.text}")
            return None
        except Exception as e:
            logger.error(f"GitHub API request failed: {e}")
            return None
    
    def get_workflow_run(self, owner: str, repo: str, run_id: int) -> Optional[Dict[str, Any]]:
        """
        Get details of a workflow run.
        
        Args:
            owner: Repository owner
            repo: Repository name
            run_id: Workflow run ID
            
        Returns:
            Workflow run data or None
        """
        response = self._request("GET", f"/repos/{owner}/{repo}/actions/runs/{run_id}")
        return response.json() if response else None
    
    def get_workflow_jobs(self, owner: str, repo: str, run_id: int) -> List[Dict[str, Any]]:
        """
        Get jobs for a workflow run.
        
        Args:
            owner: Repository owner
            repo: Repository name
            run_id: Workflow run ID
            
        Returns:
            List of job data
        """
        response = self._request("GET", f"/repos/{owner}/{repo}/actions/runs/{run_id}/jobs")
        if response:
            return response.json().get("jobs", [])
        return []
    
    def get_job_logs(self, owner: str, repo: str, job_id: int) -> Optional[str]:
        """
        Get logs for a specific job.
        
        Args:
            owner: Repository owner
            repo: Repository name
            job_id: Job ID
            
        Returns:
            Log content as string or None
        """
        try:
            # GitHub returns logs as a redirect to a download URL
            response = self.client.get(
                f"/repos/{owner}/{repo}/actions/jobs/{job_id}/logs",
                follow_redirects=True
            )
            response.raise_for_status()
            return response.text
        except httpx.HTTPStatusError as e:
            if e.response.status_code == 410:
                logger.warning(f"Logs expired for job {job_id}")
            else:
                logger.error(f"Failed to get job logs: {e}")
            return None
        except Exception as e:
            logger.error(f"Error fetching job logs: {e}")
            return None
    
    def get_workflow_run_logs(self, owner: str, repo: str, run_id: int) -> Optional[bytes]:
        """
        Download logs for an entire workflow run (as zip archive).
        
        Args:
            owner: Repository owner
            repo: Repository name
            run_id: Workflow run ID
            
        Returns:
            Zip archive bytes or None
        """
        try:
            response = self.client.get(
                f"/repos/{owner}/{repo}/actions/runs/{run_id}/logs",
                follow_redirects=True
            )
            response.raise_for_status()
            return response.content
        except httpx.HTTPStatusError as e:
            if e.response.status_code == 410:
                logger.warning(f"Logs expired for run {run_id}")
            else:
                logger.error(f"Failed to get workflow logs: {e}")
            return None
        except Exception as e:
            logger.error(f"Error fetching workflow logs: {e}")
            return None
    
    def extract_logs_from_zip(self, zip_content: bytes) -> Dict[str, str]:
        """
        Extract log files from workflow logs zip archive.
        
        Args:
            zip_content: Zip file bytes
            
        Returns:
            Dict mapping filename to log content
        """
        logs = {}
        try:
            with zipfile.ZipFile(io.BytesIO(zip_content)) as zf:
                for name in zf.namelist():
                    if name.endswith('.txt'):
                        logs[name] = zf.read(name).decode('utf-8', errors='replace')
        except Exception as e:
            logger.error(f"Failed to extract logs from zip: {e}")
        return logs
    
    def get_all_job_logs(self, owner: str, repo: str, run_id: int) -> List[WorkflowLog]:
        """
        Get logs for all jobs in a workflow run.
        
        Args:
            owner: Repository owner
            repo: Repository name
            run_id: Workflow run ID
            
        Returns:
            List of WorkflowLog objects
        """
        jobs = self.get_workflow_jobs(owner, repo, run_id)
        workflow_logs = []
        
        for job in jobs:
            job_id = job.get("id")
            logs = self.get_job_logs(owner, repo, job_id)
            
            workflow_logs.append(WorkflowLog(
                job_id=job_id,
                job_name=job.get("name", "Unknown"),
                logs=logs or "Logs not available",
                status=job.get("status", "unknown"),
                conclusion=job.get("conclusion")
            ))
        
        return workflow_logs
    
    def close(self):
        """Close the HTTP client."""
        self.client.close()


# Global client instance
_client: Optional[GitHubAPIClient] = None


def get_client() -> GitHubAPIClient:
    """Get or create the global GitHub API client."""
    global _client
    if _client is None:
        _client = GitHubAPIClient()
    return _client


def fetch_workflow_logs(
    owner: str, 
    repo: str, 
    run_id: int
) -> Optional[str]:
    """
    Fetch and combine logs for a workflow run.
    
    Args:
        owner: Repository owner (e.g., "octocat")
        repo: Repository name (e.g., "my-repo")
        run_id: Workflow run ID
        
    Returns:
        Combined log content or None
    """
    client = get_client()
    
    # Try to get individual job logs first
    job_logs = client.get_all_job_logs(owner, repo, run_id)
    
    if job_logs:
        combined = []
        for log in job_logs:
            combined.append(f"=== Job: {log.job_name} ({log.conclusion}) ===\n")
            combined.append(log.logs[:10000])  # Limit per-job log size
            combined.append("\n\n")
        return "".join(combined)[:50000]  # Limit total size
    
    # Fallback to zip archive
    zip_content = client.get_workflow_run_logs(owner, repo, run_id)
    if zip_content:
        logs = client.extract_logs_from_zip(zip_content)
        return "\n\n".join([
            f"=== {name} ===\n{content[:5000]}"
            for name, content in logs.items()
        ])[:50000]
    
    return None


def fetch_job_logs(owner: str, repo: str, job_id: int) -> Optional[str]:
    """
    Fetch logs for a specific job.
    
    Args:
        owner: Repository owner
        repo: Repository name
        job_id: Job ID
        
    Returns:
        Log content or None
    """
    return get_client().get_job_logs(owner, repo, job_id)
