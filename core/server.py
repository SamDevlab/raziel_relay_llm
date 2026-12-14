"""
Server Module - Raziel Relay LLM Web Interface (FastAPI)
═══════════════════════════════════════════════════════════════════════════════

"The first step in building a robot was to understand what a robot could do."
                                                        - Isaac Asimov

This is Raziel's interface to the world - a web portal that allows humanity
to interact with the AI agent guided by the Master Mandate.

The Master Mandate: "Build only what you can deliver. Promise only what you
can fulfill. Be honest about limitations."
═══════════════════════════════════════════════════════════════════════════════
"""

from fastapi import FastAPI, HTTPException, Request, Security, Depends
from fastapi.security import APIKeyHeader
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional, Dict, Any
from datetime import datetime
import logging
import os
from pathlib import Path

# Raziel's cognitive modules
from .api_access import ApiAccess, csv_values
from .logic import RazielLogic
from .security import RazielSecurity
from .economics import TokenEconomics
from .router import IntelligentRouter, route_query

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [RAZIEL-SERVER] %(levelname)s: %(message)s'
)
logger = logging.getLogger(__name__)

# Initialize FastAPI
app = FastAPI(
    title="Raziel Relay LLM API",
    description="AI Agent guided by the Master Mandate and Asimov's vision",
    version="0.1.0-beta"
)

static_files = StaticFiles(directory=Path(__file__).resolve().parent.parent / "static")

# Same-origin web UI works without CORS. Explicitly opt in to other origins.
allowed_origins = csv_values(os.getenv("RAZIEL_CORS_ORIGINS", ""))
api_access = ApiAccess(
    csv_values(os.getenv("RAZIEL_API_KEYS", "")),
    limit=int(os.getenv("RAZIEL_RATE_LIMIT_PER_MINUTE", "60")),
)
key_header = APIKeyHeader(name="X-API-Key", auto_error=False)


async def require_api_access(api_key: Optional[str] = Security(key_header)):
    """Authorize before provider work or detailed status disclosure."""
    api_access.authorize(api_key)



app.add_middleware(
    CORSMiddleware,
    allow_origins=list(allowed_origins),
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type", "X-API-Key"],
)

# Initialize Raziel's components
logger.info("Initializing Raziel Relay LLM components...")
raziel_logic = RazielLogic()
raziel_security = RazielSecurity()
token_economics = TokenEconomics()
intelligent_router = IntelligentRouter()

# Load or generate RSA keys
if not raziel_security.load_keys():
    logger.warning("Keys not found, generating new keys...")
    raziel_security.generate_keys()
    raziel_security.save_keys()

logger.info("Raziel Relay LLM server ready. Master Mandate active.")


# Request/Response Models
class QueryRequest(BaseModel):
    """User query request"""
    message: str
    tier: str = "free"  # "free" or "premium"
    user_id: Optional[str] = "anonymous"


class QueryResponse(BaseModel):
    """Raziel's response"""
    response: str
    sefer_context: str
    mandate_check: str
    timestamp: str
    signature: str
    cost_usd: float
    tier_used: str
    status: str


class StatusResponse(BaseModel):
    """System status"""
    server_status: str
    gemini_active: bool
    gpt4o_active: bool
    claude_active: bool
    workflow_ready: bool
    master_mandate: str
    uptime: str
    initialization_time: str
    capabilities: Dict[str, str]
    limitations: Dict[str, str]


@app.get("/", response_class=HTMLResponse)
async def root(request: Request):
    """Serve the existing web interface from the static directory."""
    return await static_files.get_response("index.html", request.scope)


@app.get("/status", response_model=StatusResponse, dependencies=[Depends(require_api_access)])
async def get_status():
    """
    Get system status
    
    "Know thyself" - The first principle of self-aware systems
    
    Returns:
        StatusResponse: Complete system status including capabilities and limitations
    """
    logger.info("Status check requested")
    
    # Get logic status
    logic_status = raziel_logic.get_status()
    
    # Build capabilities and limitations based on self-audit
    capabilities = {
        "llm_models": "Free providers - " + ", ".join(
            f"{k}: {v['model']}" + ("" if v["available"] else " (unavailable)")
            for k, v in logic_status.get("models", {}).items()
        ),
        "rsa_4096_signing": "Fully operational - cryptographic signatures",
        "retry_logic": "Fully operational - automatic error recovery",
        "master_mandate": "Fully operational - ethical guidelines active",
        "workflow_orchestration": "Fully operational - LangGraph integration"
    }
    
    limitations = {
        "free_tier_quotas": "Free providers enforce rate limits (requests/tokens per minute and per day)",
        "payment_processing": "Not implemented - no Stripe/PayPal backend",
        "user_database": "Not implemented - no persistent storage",
        "rate_limiting": ("Per-key, per-process; no distributed DoS protection"
                          if api_access.enabled else "Disabled - no API keys configured")
    }
    
    return StatusResponse(
        server_status="operational",
        gemini_active=logic_status["gemini_active"],
        gpt4o_active=logic_status["gpt4o_active"],
        claude_active=logic_status["claude_available"],
        workflow_ready=logic_status["workflow_ready"],
        master_mandate=logic_status["master_mandate"],
        uptime=logic_status["uptime"],
        initialization_time=logic_status["initialization_time"],
        capabilities=capabilities,
        limitations=limitations
    )


@app.post("/ask", response_model=QueryResponse, dependencies=[Depends(require_api_access)])
async def ask_raziel(query: QueryRequest):
    """
    Ask Raziel a question
    
    "Every question deserves a thoughtful answer. Every interaction is an
    opportunity to serve." - Master Mandate Principle
    
    Args:
        query: User's query with tier selection
        
    Returns:
        QueryResponse: Raziel's response with full metadata
    """
    logger.info(f"Query received: '{query.message[:50]}...' (Tier: {query.tier})")
    
    # Validate tier
    if query.tier not in ["free", "premium"]:
        raise HTTPException(status_code=400, detail="Invalid tier. Must be 'free' or 'premium'")
    
    # PASO 1: Router analiza y decide qué modelos usar
    routing_decision = route_query(query.message, query.tier)
    
    logger.info(f"Routing decision: {routing_decision.complexity.value} - "
                f"Gemini={routing_decision.use_gemini}, "
                f"GPT4o={routing_decision.use_gpt4o}, "
                f"Claude={routing_decision.use_claude}")
    
    # PASO 2: Process query through Raziel's logic con configuración del router
    try:
        result = raziel_logic.process(
            query.message,
            skip_gemini=not routing_decision.use_gemini,
            skip_gpt4o=not routing_decision.use_gpt4o,
            skip_claude=not routing_decision.use_claude
        )
        
        # Calculate cost based on routing decision
        if routing_decision.tier == "free":
            cost = 0.0  # Free tier
            tier_used = f"Free ({routing_decision.complexity.value})"
        else:
            # Premium tier - calcular basado en modelos usados
            cost = 0.0
            models_used = []
            # All providers are free: cost stays at 0.0
            if routing_decision.use_gpt4o:
                cost += 0.0  # etapa de respuesta: gratis
                models_used.append("Response")
            if routing_decision.use_claude:
                cost += 0.0  # etapa de revisión: gratis
                models_used.append("Review")
            if routing_decision.use_gemini:
                # etapa de contexto: gratis
                models_used.append("Context")
            
            tier_used = f"Premium ({' + '.join(models_used)})"
        
        # Sign the response
        signature = raziel_security.sign_message(result["response"])
        
        # Verify signature (self-check)
        is_valid = raziel_security.verify_signature(result["response"], signature)
        
        if not is_valid:
            logger.error("Signature verification failed!")
            raise HTTPException(status_code=500, detail="Signature verification failed")
        
        logger.info(f"Query processed successfully. Cost: ${cost:.4f}")
        
        return QueryResponse(
            response=result["response"],
            sefer_context=result["sefer_context"],
            mandate_check=result["mandate_check"],
            timestamp=result["timestamp"],
            signature=signature[:100] + "...",  # Truncate for display
            cost_usd=cost,
            tier_used=tier_used,
            status=result["status"]
        )
        
    except Exception as e:
        logger.error(f"Query processing failed: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Processing error: {str(e)}")


@app.get("/health")
async def health_check():
    """
    Simple health check for monitoring
    
    Returns:
        dict: Health status
    """
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "master_mandate": "active"
    }


# Entry point
if __name__ == "__main__":
    import uvicorn
    
    print("╔═══════════════════════════════════════════════════════════════════════╗")
    print("║                      RAZIEL RELAY LLM WEB SERVER                      ║")
    print("╚═══════════════════════════════════════════════════════════════════════╝")
    print()
    print("Master Mandate: Active")
    print("Server Status: Starting...")
    print()
    print("Access Raziel at: http://localhost:8000")
    print("API Documentation: http://localhost:8000/docs")
    print()
    print("Press Ctrl+C to stop the server")
    print("═" * 75)
    print()
    
    uvicorn.run(app, host="127.0.0.1", port=8000, log_level="info")

