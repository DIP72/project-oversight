"""
LLM Explainer - Gemini-based explanation generator for deployment risks

Uses Google's Gemini model with RAG context from ChromaDB to generate
human-readable explanations for high-risk deployments.
"""

import os
import logging
from typing import Optional, List, Dict, Any

logger = logging.getLogger(__name__)

# Configuration
GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY", "")
LLM_MODEL = os.getenv("LLM_MODEL", "gemini-1.5-flash")

# Try to import Gemini
try:
    import google.generativeai as genai
    GEMINI_AVAILABLE = True
except ImportError:
    GEMINI_AVAILABLE = False
    genai = None

# Initialize Gemini
_model = None


def get_model():
    """Get or initialize Gemini model."""
    global _model
    
    if not GEMINI_AVAILABLE:
        logger.warning("google-generativeai not installed. LLM explanations disabled.")
        return None
    
    if not GOOGLE_API_KEY:
        logger.warning("GOOGLE_API_KEY not set. LLM explanations disabled.")
        return None
    
    if _model is None:
        genai.configure(api_key=GOOGLE_API_KEY)
        _model = genai.GenerativeModel(LLM_MODEL)
        logger.info(f"Gemini model '{LLM_MODEL}' initialized")
    
    return _model


def generate_explanation(
    event: Dict[str, Any],
    context_docs: List[Dict[str, Any]] = None,
    max_tokens: int = 500
) -> str:
    """
    Generate an explanation for a high-risk deployment event.
    
    Args:
        event: Deployment event with metrics
        context_docs: Retrieved documents from vector store
        max_tokens: Maximum response length
        
    Returns:
        Human-readable explanation string
    """
    model = get_model()
    
    if model is None:
        return _generate_fallback_explanation(event)
    
    # Build context from retrieved documents
    context = ""
    if context_docs:
        context = "\n\n---\n\n".join([
            f"**Relevant Documentation:**\n{doc.get('content', '')[:500]}"
            for doc in context_docs[:3]
        ])
    
    # Build the prompt
    prompt = f"""You are a DevOps expert analyzing a deployment risk alert.

## Deployment Event
- Repository: {event.get('repo', 'unknown')}
- Commit: {event.get('commit', 'unknown')}
- Status: {event.get('status', 'unknown')}
- Risk Score: {event.get('risk_score', 0):.1f}/100
- Error Rate: {event.get('error_rate', 0):.2f}%
- Latency: {event.get('latency', 0):.0f}ms

## Context from Documentation
{context if context else "No relevant documentation found."}

## Task
Provide a brief, actionable explanation for this high-risk deployment:
1. What is the likely issue? (1-2 sentences)
2. What should the team investigate first? (bullet points)
3. Recommended immediate action (1 sentence)

Keep your response concise and actionable. Focus on the most critical points."""

    try:
        response = model.generate_content(
            prompt,
            generation_config=genai.GenerationConfig(
                max_output_tokens=max_tokens,
                temperature=0.3  # Lower temperature for more focused responses
            )
        )
        
        explanation = response.text.strip()
        logger.info(f"Generated LLM explanation ({len(explanation)} chars)")
        return explanation
        
    except Exception as e:
        logger.error(f"LLM generation failed: {e}")
        return _generate_fallback_explanation(event)


def _generate_fallback_explanation(event: Dict[str, Any]) -> str:
    """
    Generate a rule-based fallback explanation when LLM is unavailable.
    
    Args:
        event: Deployment event with metrics
        
    Returns:
        Fallback explanation string
    """
    risk_score = event.get('risk_score', 0)
    error_rate = event.get('error_rate', 0)
    status = event.get('status', 'unknown')
    latency = event.get('latency', 0)
    
    issues = []
    actions = []
    
    # Analyze based on metrics
    if status == 'failure':
        issues.append("The deployment workflow failed")
        actions.append("Check GitHub Actions logs for failure details")
    
    if error_rate > 5:
        issues.append(f"High error rate detected ({error_rate:.1f}%)")
        actions.append("Review application error logs")
        actions.append("Check database connectivity")
    
    if latency > 300:
        issues.append(f"Elevated latency detected ({latency:.0f}ms)")
        actions.append("Check for slow database queries")
        actions.append("Review external API dependencies")
    
    if risk_score > 70:
        actions.insert(0, "⚠️ CRITICAL: Consider immediate rollback")
    elif risk_score > 50:
        actions.insert(0, "Monitor closely for the next 30 minutes")
    
    explanation = f"""**Risk Analysis (Score: {risk_score:.0f}/100)**

**Issues Detected:**
{chr(10).join(f'• {issue}' for issue in issues) if issues else '• Elevated risk metrics detected'}

**Recommended Actions:**
{chr(10).join(f'{i+1}. {action}' for i, action in enumerate(actions))}

*This is an automated analysis. Review manually for full context.*"""
    
    return explanation


def explain_with_rag(event: Dict[str, Any]) -> str:
    """
    Generate explanation using RAG pipeline.
    
    1. Retrieves relevant documents from ChromaDB
    2. Passes context to Gemini for explanation
    
    Args:
        event: Deployment event with metrics
        
    Returns:
        LLM-generated explanation with RAG context
    """
    from .vector_store import search
    from .document_loader import ensure_documents_loaded
    
    # Ensure documents are loaded
    ensure_documents_loaded()
    
    # Build search query from event
    query = f"""
    deployment risk score {event.get('risk_score', 0):.0f}
    error rate {event.get('error_rate', 0):.1f}%
    status {event.get('status', 'unknown')}
    latency {event.get('latency', 0):.0f}ms
    """
    
    # Search for relevant context
    context_docs = search(query, n_results=3)
    logger.info(f"Retrieved {len(context_docs)} relevant documents for RAG")
    
    # Generate explanation with context
    return generate_explanation(event, context_docs)


# CLI test
if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    
    test_event = {
        "repo": "myorg/myapp",
        "commit": "abc1234",
        "status": "failure",
        "risk_score": 75.5,
        "error_rate": 8.5,
        "latency": 450
    }
    
    print("Testing LLM Explainer...")
    print("=" * 60)
    
    explanation = explain_with_rag(test_event)
    print(explanation)
