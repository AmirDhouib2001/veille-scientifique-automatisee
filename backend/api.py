"""
API Backend FastAPI pour la veille scientifique
"""
from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional
import os
import uuid
from dotenv import load_dotenv

# Import des agents et outils
import sys
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from agents import VeilleScientifiqueCrew
from tools.database import DatabaseManager

load_dotenv()

# Création de l'application FastAPI
app = FastAPI(
    title="Veille Scientifique API",
    description="API pour la recherche et l'analyse d'articles scientifiques",
    version="1.0.0"
)

# Configuration CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # En production, spécifier les origines
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ===== MODELS =====

class SearchRequest(BaseModel):
    """Modèle de requête pour la recherche"""
    keyword: str
    max_articles: int = 10


class SearchResponse(BaseModel):
    """Modèle de réponse pour la recherche"""
    success: bool
    keyword: Optional[str] = None
    articles_count: Optional[int] = None
    quick_summary: Optional[str] = None
    global_synthesis: Optional[str] = None
    article_summaries: Optional[list] = None
    pdf_path: Optional[str] = None
    error: Optional[str] = None


class FeedbackRequest(BaseModel):
    """Modèle de requête pour le feedback utilisateur"""
    email: str
    keyword_searched: Optional[str] = ""
    overall_rating: int           # Note globale 1-5
    relevance_rating: int         # Pertinence des articles 1-5
    summary_quality_rating: int   # Qualité des résumés 1-5
    would_recommend: bool         # Recommandation oui/non
    comment: Optional[str] = ""



# ===== ENDPOINTS =====

@app.get("/")
async def root():
    """Endpoint racine"""
    return {
        "message": "Veille Scientifique API",
        "version": "1.0.0",
        "status": "running"
    }


@app.get("/health")
async def health_check():
    """Vérification de santé de l'API"""
    return {
        "status": "healthy",
        "database": "connected",
        "mcp": os.getenv('USE_MCP_ARXIV', 'false')
    }


@app.post("/api/search", response_model=SearchResponse)
async def search_articles(request: SearchRequest):
    """
    Recherche et analyse des articles scientifiques
    
    Args:
        request: Requête contenant le mot-clé et le nombre d'articles
        
    Returns:
        Résultats de la veille scientifique
    """
    try:
        # Validation
        if not request.keyword or request.keyword.strip() == "":
            raise HTTPException(
                status_code=400,
                detail="Le mot-clé ne peut pas être vide"
            )
        
        if request.max_articles < 1 or request.max_articles > 50:
            raise HTTPException(
                status_code=400,
                detail="Le nombre d'articles doit être entre 1 et 50"
            )
        
        # Création de l'équipe d'agents
        crew = VeilleScientifiqueCrew(
            keyword=request.keyword,
            max_articles=request.max_articles
        )
        
        # Exécution du workflow
        results = crew.run_complete_workflow()
        
        return SearchResponse(**results)
        
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Erreur lors du traitement : {str(e)}"
        )


@app.get("/api/config")
async def get_config():
    """Récupère la configuration de l'API"""
    return {
        "openai_configured": bool(os.getenv('OPENAI_API_KEY')),
        "openai_model": os.getenv('OPENAI_MODEL', 'N/A'),
        "use_mcp": os.getenv('USE_MCP_ARXIV', 'false'),
        "max_articles_default": 10
    }


@app.post("/api/feedback")
async def submit_feedback(feedback: FeedbackRequest):
    """Enregistre un feedback utilisateur dans PostgreSQL."""
    for field, val in [
        ("overall_rating", feedback.overall_rating),
        ("relevance_rating", feedback.relevance_rating),
        ("summary_quality_rating", feedback.summary_quality_rating),
    ]:
        if not 1 <= val <= 5:
            raise HTTPException(status_code=400, detail=f"{field} doit être entre 1 et 5")
    if not feedback.email or "@" not in feedback.email:
        raise HTTPException(status_code=400, detail="Email invalide")
    try:
        db = DatabaseManager()
        success = db.insert_feedback(feedback.model_dump())
        if success:
            return {"success": True, "message": "Merci pour votre feedback !"}
        raise HTTPException(status_code=500, detail="Erreur lors de l'enregistrement")
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ─── Dashboard Semantic Scholar ────────────────────────────────────────────────

# Store in-memory des jobs de synchronisation
_sync_jobs: dict = {}


def _run_sync_task(job_id: str, limit_per_query: int):
    """Tâche de synchronisation exécutée en arrière-plan."""
    try:
        from tools.semantic_scholar import SemanticScholarClient
        client = SemanticScholarClient()
        print(f"[Sync {job_id}] Démarrage Semantic Scholar...")
        papers = client.sync_all(limit_per_query=limit_per_query)
        db = DatabaseManager()
        stats = db.upsert_semantic_papers(papers)
        _sync_jobs[job_id] = {
            "status": "done",
            "fetched": len(papers),
            "inserted": stats["inserted"],
            "updated":  stats["updated"],
            "errors":   stats["errors"],
        }
        print(f"[Sync {job_id}] Terminé — {len(papers)} articles traités.")
    except Exception as e:
        _sync_jobs[job_id] = {"status": "error", "detail": str(e)}
        print(f"[Sync {job_id}] Erreur : {e}")


@app.post("/api/dashboard/sync")
async def sync_dashboard(background_tasks: BackgroundTasks, limit: int = 20):
    """
    Lance la synchronisation Semantic Scholar en arrière-plan.
    Retourne immédiatement un job_id pour suivre l'avancement.
    """
    job_id = str(uuid.uuid4())[:8]
    _sync_jobs[job_id] = {"status": "running"}
    background_tasks.add_task(_run_sync_task, job_id, limit)
    return {"job_id": job_id, "status": "started", "message": "Sync démarrée en arrière-plan"}


@app.get("/api/dashboard/sync/status/{job_id}")
async def sync_status(job_id: str):
    """Retourne le statut d'un job de synchronisation."""
    job = _sync_jobs.get(job_id)
    if not job:
        raise HTTPException(status_code=404, detail=f"Job {job_id} introuvable")
    return job


@app.get("/api/dashboard/stats")
async def dashboard_stats():
    """KPIs globaux du dashboard."""
    try:
        db = DatabaseManager()
        return {
            "stats": db.get_dashboard_stats(),
            "fields": db.get_fields_distribution(),
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/dashboard/top-cited")
async def dashboard_top_cited(limit: int = 20):
    """Top articles les plus cités."""
    try:
        db = DatabaseManager()
        return {"papers": db.get_top_cited_papers(limit=limit)}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/dashboard/latest")
async def dashboard_latest(limit: int = 20):
    """Derniers articles publiés."""
    try:
        db = DatabaseManager()
        return {"papers": db.get_latest_papers(limit=limit)}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000, log_level="info")

