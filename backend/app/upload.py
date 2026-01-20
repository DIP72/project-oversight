"""
Upload Router - File upload and risk analysis endpoint

Provides an endpoint for uploading project files and performing
mock risk analysis.
"""

from fastapi import APIRouter, UploadFile, File, HTTPException
import logging
import random
import hashlib
from typing import List

logger = logging.getLogger(__name__)

router = APIRouter(tags=["upload"])


def analyze_file_content(content: bytes, filename: str) -> dict:
    """
    Perform mock risk analysis on uploaded file content.
    
    In a real implementation, this would:
    - Parse log files for error patterns
    - Analyze config files for security issues
    - Check dependencies for vulnerabilities
    - Scan code for security patterns
    
    For demo purposes, returns simulated results based on file hash.
    """
    # Use file hash for consistent pseudo-random results
    file_hash = hashlib.md5(content).hexdigest()
    seed = int(file_hash[:8], 16)
    random.seed(seed)
    
    # Generate risk score (weighted towards lower scores for realism)
    base_score = random.gauss(35, 20)
    risk_score = max(0, min(100, base_score))
    
    # Potential issues to detect
    potential_issues = [
        "Exposed API key detected in configuration",
        "Missing rate limiting on public endpoints",
        "Insecure HTTP connections configured",
        "Debug mode enabled in production config",
        "Outdated dependency with known CVE",
        "Hardcoded credentials found",
        "Missing input validation",
        "Insecure file permissions",
        "Unhandled exception patterns detected",
        "Memory leak indicators in logs",
        "High error rate patterns detected",
        "Missing authentication on routes",
        "SQL injection vulnerability pattern",
        "Cross-site scripting (XSS) risk",
        "Insecure deserialization detected"
    ]
    
    # Select issues based on risk score
    num_issues = 0
    if risk_score >= 80:
        num_issues = random.randint(4, 7)
    elif risk_score >= 50:
        num_issues = random.randint(2, 4)
    elif risk_score >= 25:
        num_issues = random.randint(1, 2)
    else:
        num_issues = random.choice([0, 0, 0, 1])  # Usually no issues for low risk
    
    issues = random.sample(potential_issues, min(num_issues, len(potential_issues)))
    
    # Determine risk level
    if risk_score >= 75:
        risk_level = "critical"
    elif risk_score >= 50:
        risk_level = "high"
    elif risk_score >= 25:
        risk_level = "medium"
    else:
        risk_level = "low"
    
    return {
        "riskScore": round(risk_score, 1),
        "riskLevel": risk_level,
        "issues": issues,
        "filename": filename,
        "fileSize": len(content),
        "analysisType": "automated_scan"
    }


@router.post("/upload")
async def upload_file(
    file: UploadFile = File(..., description="File to analyze (ZIP, LOG, JSON, YAML, TXT)")
) -> dict:
    """
    Upload a file for risk analysis.
    
    Accepts various file types:
    - .zip: Project archives
    - .log: Log files
    - .json: Configuration files
    - .yml/.yaml: YAML configs
    - .txt: Text files
    
    Returns a risk analysis result with:
    - riskScore: 0-100 score
    - riskLevel: low/medium/high/critical
    - issues: List of detected issues
    """
    # Validate file type
    allowed_extensions = {".zip", ".log", ".json", ".yml", ".yaml", ".txt", ".config"}
    
    if file.filename:
        ext = "." + file.filename.lower().split(".")[-1] if "." in file.filename else ""
        if ext not in allowed_extensions:
            raise HTTPException(
                status_code=400,
                detail=f"File type not allowed. Supported: {', '.join(allowed_extensions)}"
            )
    
    # Validate file size (max 50MB)
    max_size = 50 * 1024 * 1024  # 50 MB
    
    try:
        content = await file.read()
        
        if len(content) > max_size:
            raise HTTPException(
                status_code=400,
                detail=f"File too large. Maximum size: 50MB"
            )
        
        if len(content) == 0:
            raise HTTPException(
                status_code=400,
                detail="File is empty"
            )
        
        logger.info(f"Analyzing uploaded file: {file.filename} ({len(content)} bytes)")
        
        # Perform analysis
        result = analyze_file_content(content, file.filename or "unknown")
        
        logger.info(f"Analysis complete: {file.filename} - Risk Score: {result['riskScore']}")
        
        return result
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error processing upload: {e}")
        raise HTTPException(status_code=500, detail="Failed to analyze file")


@router.post("/simulate/failure")
async def simulate_failure() -> dict:
    """
    Simulate a deployment failure for testing purposes.
    
    Returns a high-risk analysis result.
    """
    return {
        "riskScore": 85.5,
        "riskLevel": "critical",
        "issues": [
            "Critical: Database connection failures detected",
            "High error rate: 23% of requests failing",
            "Memory usage exceeding 90% threshold",
            "Unhandled exceptions in payment processing"
        ],
        "filename": "simulated_failure",
        "analysisType": "simulation"
    }
