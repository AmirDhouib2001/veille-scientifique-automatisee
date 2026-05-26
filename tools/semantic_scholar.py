"""
Client Semantic Scholar API
Récupère les articles tendances, les filtre et les synchronise avec PostgreSQL.
"""
import requests
import time
from typing import List, Dict, Optional


class SemanticScholarClient:
    """Client pour l'API Semantic Scholar (tier gratuit, 100 req/5min)"""

    BASE_URL = "https://api.semanticscholar.org/graph/v1"
    # Champs récupérés pour chaque article
    PAPER_FIELDS = (
        "paperId,externalIds,title,authors,year,publicationDate,"
        "abstract,citationCount,influentialCitationCount,"
        "fieldsOfStudy,venue,openAccessPdf,referenceCount"
    )

    def __init__(self, api_key: Optional[str] = None):
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "BIST-ScientificWatch/1.0"
        })
        if api_key:
            self.session.headers["x-api-key"] = api_key

    def _get(self, endpoint: str, params: dict, retries: int = 3) -> Optional[dict]:
        """Appel GET avec retry et gestion du rate-limit."""
        url = f"{self.BASE_URL}{endpoint}"
        for attempt in range(retries):
            try:
                resp = self.session.get(url, params=params, timeout=15)
                if resp.status_code == 200:
                    return resp.json()
                elif resp.status_code == 429:
                    # Rate limit : attendre 60s
                    wait = int(resp.headers.get("Retry-After", 60))
                    print(f"[SemanticScholar] Rate limit. Attente {wait}s...")
                    time.sleep(wait)
                else:
                    print(f"[SemanticScholar] Erreur {resp.status_code}: {resp.text[:200]}")
                    return None
            except Exception as e:
                print(f"[SemanticScholar] Exception ({attempt+1}/{retries}): {e}")
                time.sleep(2 ** attempt)
        return None

    def _parse_paper(self, raw: dict) -> Optional[Dict]:
        """Normalise un article brut de l'API en dictionnaire standard."""
        if not raw or not raw.get("paperId"):
            return None
        return {
            "s2_paper_id":   raw.get("paperId", ""),
            "doi":           (raw.get("externalIds") or {}).get("DOI", ""),
            "title":         raw.get("title", ""),
            "authors":       ", ".join(
                a.get("name", "") for a in (raw.get("authors") or [])[:5]
            ),
            "year":          raw.get("year"),
            "publication_date": raw.get("publicationDate", ""),
            "abstract":      raw.get("abstract", "") or "",
            "citation_count": raw.get("citationCount", 0) or 0,
            "influential_citation_count": raw.get("influentialCitationCount", 0) or 0,
            "fields_of_study": ", ".join(raw.get("fieldsOfStudy") or []),
            "venue":         raw.get("venue", "") or "",
            "pdf_url":       (raw.get("openAccessPdf") or {}).get("url", ""),
        }

    def fetch_trending(self, query: str = "machine learning", limit: int = 50) -> List[Dict]:
        """
        Articles les plus cités sur une requête donnée (tendances).
        Tri par citationCount descendant via plusieurs requêtes décalées.
        """
        papers = []
        batch = min(limit, 100)
        data = self._get("/paper/search", {
            "query": query,
            "fields": self.PAPER_FIELDS,
            "limit": batch,
        })
        if not data:
            return []
        for raw in data.get("data", []):
            p = self._parse_paper(raw)
            if p:
                papers.append(p)
        # Trier localement par citations décroissantes
        papers.sort(key=lambda x: x["citation_count"], reverse=True)
        return papers[:limit]

    def fetch_latest(self, query: str = "artificial intelligence",
                     limit: int = 50) -> List[Dict]:
        """
        Articles les plus récents sur une requête donnée.
        Filtre publicationDate à partir de 2024.
        """
        papers = []
        data = self._get("/paper/search", {
            "query": query,
            "fields": self.PAPER_FIELDS,
            "limit": min(limit, 100),
            "publicationDateOrYear": "2024-01-01:",
        })
        if not data:
            return []
        for raw in data.get("data", []):
            p = self._parse_paper(raw)
            if p:
                papers.append(p)
        # Trier par date de publication décroissante
        papers.sort(key=lambda x: x["publication_date"] or "", reverse=True)
        return papers[:limit]

    def fetch_by_field(self, field: str = "Computer Science",
                       limit: int = 30) -> List[Dict]:
        """Articles filtrés par domaine académique."""
        papers = []
        data = self._get("/paper/search", {
            "query": field,
            "fields": self.PAPER_FIELDS,
            "fieldsOfStudy": field,
            "limit": min(limit, 100),
        })
        if not data:
            return []
        for raw in data.get("data", []):
            p = self._parse_paper(raw)
            if p:
                papers.append(p)
        return papers[:limit]

    def sync_all(self, limit_per_query: int = 30) -> List[Dict]:
        """
        Synchronisation complète : récupère tendances + derniers articles
        sur plusieurs domaines clés du CS.
        """
        queries = [
            ("machine learning",      "trending"),
            ("deep learning",         "trending"),
            ("large language model",  "trending"),
            ("computer vision",       "trending"),
            ("artificial intelligence", "latest"),
            ("neural network",        "latest"),
            ("reinforcement learning","latest"),
            ("natural language processing", "latest"),
        ]
        all_papers = {}
        for query, mode in queries:
            time.sleep(1.2)  # Respect du rate limit
            if mode == "trending":
                papers = self.fetch_trending(query=query, limit=limit_per_query)
            else:
                papers = self.fetch_latest(query=query, limit=limit_per_query)
            for p in papers:
                # Déduplication par s2_paper_id
                if p["s2_paper_id"] not in all_papers:
                    all_papers[p["s2_paper_id"]] = p
            print(f"  [SemanticScholar] {query} ({mode}) → {len(papers)} articles")

        result = list(all_papers.values())
        print(f"[SemanticScholar] Total unique : {len(result)} articles")
        return result
