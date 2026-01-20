"""
Document Loader - Load deployment documentation into ChromaDB

Loads sample runbooks, error patterns, and troubleshooting guides
for RAG-based explanations.
"""

import os
import logging
from pathlib import Path
from typing import List

from .vector_store import add_documents, get_document_count, clear_collection

logger = logging.getLogger(__name__)


# Sample deployment documentation for RAG
SAMPLE_DOCUMENTS = [
    {
        "id": "error-pattern-high-error-rate",
        "content": """
# High Error Rate Pattern

## Symptoms
- Error rate exceeds 5% of total requests
- HTTP 500 responses increasing
- Service degradation visible in metrics

## Common Causes
1. **Database Connection Issues**: Pool exhausted, connection timeouts
2. **Memory Pressure**: OOM conditions causing request failures
3. **Bad Deployment**: New code introducing bugs
4. **Dependency Failure**: External service unavailable

## Investigation Steps
1. Check database connection pool metrics
2. Review memory and CPU usage
3. Compare error logs before/after deployment
4. Check external dependency health

## Remediation
- Roll back if recently deployed
- Scale up database connections
- Increase memory limits
- Enable circuit breakers for dependencies
        """,
        "metadata": {"type": "error_pattern", "severity": "high"}
    },
    {
        "id": "error-pattern-latency-spike",
        "content": """
# Latency Spike Pattern

## Symptoms
- P95 latency exceeds 500ms
- Request timeouts increasing
- Queue buildup visible

## Common Causes
1. **Database Slow Queries**: Missing indexes, table locks
2. **N+1 Query Problem**: Inefficient ORM usage
3. **External API Slowdown**: Third-party service degradation
4. **Resource Contention**: CPU/Memory under pressure

## Investigation Steps
1. Check slow query logs
2. Review APM traces for bottlenecks
3. Monitor external API response times
4. Check CPU and memory utilization

## Remediation
- Add missing database indexes
- Optimize queries, add caching
- Implement timeouts and retries
- Scale horizontally
        """,
        "metadata": {"type": "error_pattern", "severity": "medium"}
    },
    {
        "id": "deployment-rollback-guide",
        "content": """
# Deployment Rollback Procedure

## When to Rollback
- Error rate > 10% after deployment
- Critical functionality broken
- Data corruption risk
- Customer-facing impact

## Rollback Steps
1. **Identify**: Confirm issue is deployment-related
2. **Communicate**: Alert team and stakeholders
3. **Execute**: 
   - Use CI/CD rollback feature
   - Or deploy previous version tag
4. **Verify**: Confirm metrics normalize
5. **Document**: Create incident report

## Post-Rollback
- Root cause analysis
- Fix and retest
- Gradual rollout next attempt
        """,
        "metadata": {"type": "runbook", "category": "deployment"}
    },
    {
        "id": "github-workflow-failure",
        "content": """
# GitHub Workflow Failure Analysis

## Common Failure Types
1. **Test Failures**: Unit/integration tests failing
2. **Build Errors**: Compilation or dependency issues
3. **Deployment Errors**: Infrastructure or permission problems
4. **Timeout**: Long-running steps exceeding limits

## Investigation
- Check workflow logs for error messages
- Review recent code changes
- Verify environment variables
- Check for flaky tests

## Resolution
- Fix failing tests locally first
- Update dependencies if needed
- Check credentials and permissions
- Increase timeout if legitimate
        """,
        "metadata": {"type": "guide", "category": "ci-cd"}
    },
    {
        "id": "monitoring-metrics-guide",
        "content": """
# Key Deployment Metrics

## Error Rate
- **Definition**: Percentage of requests returning errors (4xx, 5xx)
- **Healthy**: < 1%
- **Warning**: 1-5%
- **Critical**: > 5%

## Latency (P95)
- **Definition**: 95th percentile response time
- **Healthy**: < 200ms
- **Warning**: 200-500ms
- **Critical**: > 500ms

## Request Rate
- **Definition**: Requests per second
- **Watch for**: Sudden drops (outage) or spikes (attack)

## Risk Score Formula
Risk = (ErrorRate * 2) + (Latency / 10) + (FailurePenalty)
- 0-30: Low risk
- 30-50: Medium risk
- 50-70: High risk
- 70+: Critical risk
        """,
        "metadata": {"type": "guide", "category": "monitoring"}
    },
    {
        "id": "post-deployment-checklist",
        "content": """
# Post-Deployment Verification Checklist

## Immediate (0-5 minutes)
- [ ] Health check endpoints responding
- [ ] No spike in error rates
- [ ] Latency within normal range
- [ ] Key user flows working

## Short-term (5-30 minutes)
- [ ] Monitor error logs for new patterns
- [ ] Check database query performance
- [ ] Verify external integrations
- [ ] Review Slack/PagerDuty for alerts

## Extended (30-60 minutes)
- [ ] Business metrics normal (conversions, etc.)
- [ ] No customer complaints
- [ ] Memory/CPU trending normally
- [ ] All regions healthy
        """,
        "metadata": {"type": "checklist", "category": "deployment"}
    }
]


def load_sample_documents() -> int:
    """
    Load sample deployment documentation into the vector store.
    
    Returns:
        Number of documents loaded
    """
    logger.info("Loading sample documents into vector store...")
    
    # Clear existing and reload
    clear_collection()
    
    count = add_documents(SAMPLE_DOCUMENTS)
    logger.info(f"Loaded {count} sample documents")
    
    return count


def load_from_directory(docs_dir: str) -> int:
    """
    Load markdown documents from a directory.
    
    Args:
        docs_dir: Path to directory containing .md files
        
    Returns:
        Number of documents loaded
    """
    docs_path = Path(docs_dir)
    if not docs_path.exists():
        logger.warning(f"Directory not found: {docs_dir}")
        return 0
    
    documents = []
    for md_file in docs_path.glob("**/*.md"):
        try:
            content = md_file.read_text(encoding="utf-8")
            documents.append({
                "id": md_file.stem,
                "content": content,
                "metadata": {
                    "source": str(md_file),
                    "filename": md_file.name
                }
            })
        except Exception as e:
            logger.warning(f"Failed to load {md_file}: {e}")
    
    if documents:
        return add_documents(documents)
    
    return 0


def ensure_documents_loaded() -> int:
    """
    Ensure documents are loaded, loading samples if empty.
    
    Returns:
        Number of documents in store
    """
    count = get_document_count()
    
    if count == 0:
        logger.info("Vector store empty, loading sample documents...")
        load_sample_documents()
        count = get_document_count()
    
    return count


# CLI entry point
if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    
    print("Loading sample documents...")
    count = load_sample_documents()
    print(f"✅ Loaded {count} documents into ChromaDB")
    
    # Test search
    from .vector_store import search
    results = search("high error rate after deployment")
    print(f"\nTest search results ({len(results)} found):")
    for r in results:
        print(f"  - {r['content'][:100]}...")
