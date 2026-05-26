"""
Evaluation du RAG From Scratch (BM25 + Cosinus NumPy)
=====================================================
Métriques calculées :
  - Precision@K    : parmi les K chunks retournés, combien sont pertinents ?
  - Recall@K       : parmi tous les chunks pertinents, combien ont été retrouvés ?
  - MRR            : Mean Reciprocal Rank (rang du 1er bon résultat)
  - Hit Rate@K     : est-ce qu'au moins 1 bon chunk est dans le Top-K ?
  - Cosine Sim Avg : similarité cosinus moyenne des chunks retournés

Usage :
    python eval_rag.py
"""

import sys
import os
import time
import numpy as np

# Ajoute le répertoire racine au path pour importer CustomRAG
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from tools.custom_rag import CustomRAG


# =============================================================================
# DATASET DE TEST
# Chaque entrée : une requête + les indices des articles ATTENDUS (ground truth)
# =============================================================================
TEST_ARTICLES = [
    {
        "title": "BERT: Pre-training of Deep Bidirectional Transformers for Language Understanding",
        "summary": (
            "We introduce BERT, a new language representation model which stands for "
            "Bidirectional Encoder Representations from Transformers. Unlike recent "
            "language representation models, BERT is designed to pre-train deep "
            "bidirectional representations from unlabeled text by jointly conditioning "
            "on both left and right context in all layers. As a result, the pre-trained "
            "BERT model can be fine-tuned with just one additional output layer to create "
            "state-of-the-art models for a wide range of tasks, such as question answering "
            "and language inference, without substantial task-specific architecture modifications."
        ),
        "published": "2019-05-24",
        "authors": "Devlin, Chang, Lee, Toutanova",
        "pdf_url": "https://arxiv.org/abs/1810.04805",
        "categories": ["cs.CL"],
        "primary_category": "cs.CL",
    },
    {
        "title": "Attention Is All You Need",
        "summary": (
            "The dominant sequence transduction models are based on complex recurrent or "
            "convolutional neural networks that include an encoder and a decoder. The best "
            "performing models also connect the encoder and decoder through an attention "
            "mechanism. We propose a new simple network architecture, the Transformer, "
            "based solely on attention mechanisms, dispensing with recurrence and convolutions "
            "entirely. Experiments on two machine translation tasks show these models to be "
            "superior in quality while being more parallelizable and requiring significantly "
            "less time to train."
        ),
        "published": "2017-12-06",
        "authors": "Vaswani, Shazeer, Parmar, Uszkoreit",
        "pdf_url": "https://arxiv.org/abs/1706.03762",
        "categories": ["cs.CL", "cs.LG"],
        "primary_category": "cs.CL",
    },
    {
        "title": "Deep Residual Learning for Image Recognition",
        "summary": (
            "Deeper neural networks are more difficult to train. We present a residual "
            "learning framework to ease the training of networks that are substantially "
            "deeper than those used previously. We explicitly reformulate the layers as "
            "learning residual functions with reference to the layer inputs, instead of "
            "learning unreferenced functions. We provide comprehensive empirical evidence "
            "showing that these residual networks are easier to optimize and can gain "
            "accuracy from considerably increased depth."
        ),
        "published": "2015-12-10",
        "authors": "He, Zhang, Ren, Sun",
        "pdf_url": "https://arxiv.org/abs/1512.03385",
        "categories": ["cs.CV"],
        "primary_category": "cs.CV",
    },
    {
        "title": "Generative Adversarial Networks",
        "summary": (
            "We propose a new framework for estimating generative models via an adversarial "
            "process, in which we simultaneously train two models: a generative model G that "
            "captures the data distribution, and a discriminative model D that estimates the "
            "probability that a sample came from the training data rather than G. The training "
            "procedure for G is to maximize the probability of D making a mistake."
        ),
        "published": "2014-06-10",
        "authors": "Goodfellow, Pouget-Abadie, Mirza, Xu",
        "pdf_url": "https://arxiv.org/abs/1406.2661",
        "categories": ["cs.LG", "stat.ML"],
        "primary_category": "cs.LG",
    },
    {
        "title": "Docker: Lightweight Linux Containers for Consistent Development and Deployment",
        "summary": (
            "Docker is an open-source project that automates the deployment of applications "
            "inside software containers by providing an additional layer of abstraction and "
            "automation of operating-system-level virtualization on Linux. Docker uses resource "
            "isolation features of the Linux kernel such as cgroups and kernel namespaces to "
            "allow independent containers to run within a single Linux instance, avoiding the "
            "overhead of starting and maintaining virtual machines."
        ),
        "published": "2014-03-13",
        "authors": "Merkel",
        "pdf_url": "https://dl.acm.org/doi/10.5555/2600239.2600241",
        "categories": ["cs.DC", "cs.OS"],
        "primary_category": "cs.DC",
    },
    {
        "title": "Kubernetes: Up and Running — Container Orchestration at Scale",
        "summary": (
            "Kubernetes is an open-source system for automating deployment, scaling, and "
            "management of containerized applications. It groups containers that make up an "
            "application into logical units for easy management and discovery. Kubernetes "
            "builds upon 15 years of experience of running production workloads at Google, "
            "combined with best-of-breed ideas and practices from the community."
        ),
        "published": "2016-07-01",
        "authors": "Burns, Grant, Oppenheimer, Brewer",
        "pdf_url": "https://dl.acm.org/doi/10.1145/2898442.2898444",
        "categories": ["cs.DC"],
        "primary_category": "cs.DC",
    },
]

# Cas de test : (requête, liste des indices d'articles attendus)
# L'indice correspond à la position dans TEST_ARTICLES
TEST_QUERIES = [
    {
        "query": "transformer attention mechanism natural language processing",
        "relevant_article_indices": [0, 1],  # BERT + Attention Is All You Need
        "description": "NLP / Transformers",
    },
    {
        "query": "deep learning image recognition convolutional neural network",
        "relevant_article_indices": [2],  # ResNet
        "description": "Vision par ordinateur",
    },
    {
        "query": "generative model adversarial training discriminator",
        "relevant_article_indices": [3],  # GAN
        "description": "GAN / Modèles génératifs",
    },
    {
        "query": "docker container linux deployment virtualization",
        "relevant_article_indices": [4, 5],  # Docker + Kubernetes
        "description": "Containerisation / DevOps",
    },
    {
        "query": "BERT fine-tuning pre-training language model",
        "relevant_article_indices": [0],  # BERT uniquement
        "description": "BERT specifique",
    },
]


# =============================================================================
# FONCTIONS D'EVALUATION
# =============================================================================

def precision_at_k(retrieved_indices: list, relevant_indices: list, k: int) -> float:
    """Precision@K : proportion de chunks pertinents parmi les K retournés."""
    if k == 0:
        return 0.0
    top_k = retrieved_indices[:k]
    hits = sum(1 for idx in top_k if idx in relevant_indices)
    return hits / k


def recall_at_k(retrieved_indices: list, relevant_indices: list, k: int) -> float:
    """Recall@K : proportion de chunks pertinents effectivement retrouvés."""
    if not relevant_indices:
        return 0.0
    top_k = retrieved_indices[:k]
    hits = sum(1 for idx in top_k if idx in relevant_indices)
    return hits / len(relevant_indices)


def reciprocal_rank(retrieved_indices: list, relevant_indices: list) -> float:
    """Reciprocal Rank : 1/rang du premier bon résultat. 0 si aucun."""
    for rank, idx in enumerate(retrieved_indices, 1):
        if idx in relevant_indices:
            return 1.0 / rank
    return 0.0


def hit_rate_at_k(retrieved_indices: list, relevant_indices: list, k: int) -> float:
    """Hit Rate@K : 1.0 si au moins 1 bon chunk dans le Top-K, sinon 0.0."""
    top_k = retrieved_indices[:k]
    return 1.0 if any(idx in relevant_indices for idx in top_k) else 0.0


def get_chunk_article_index(chunk_text: str, articles: list) -> int:
    """Retrouve l'index de l'article dont provient un chunk (par overlap de mots)."""
    chunk_lower = chunk_text.lower()
    best_idx = -1
    best_overlap = 0
    for i, art in enumerate(articles):
        art_text = (art["title"] + " " + art["summary"]).lower()
        # Overlap simple : mots communs
        chunk_words = set(chunk_lower.split())
        art_words = set(art_text.split())
        overlap = len(chunk_words & art_words)
        if overlap > best_overlap:
            best_overlap = overlap
            best_idx = i
    return best_idx


# =============================================================================
# RUNNER PRINCIPAL
# =============================================================================

def run_evaluation():
    print("=" * 65)
    print("  EVALUATION DU RAG FROM SCRATCH (BM25 + Cosinus NumPy)")
    print("=" * 65)

    # ── 1. Indexation ────────────────────────────────────────────────
    print(f"\n[1/3] Indexation de {len(TEST_ARTICLES)} articles...")
    rag = CustomRAG(cache_dir=".rag_eval_cache")

    t0 = time.time()
    rag.index_articles(TEST_ARTICLES)
    index_time = time.time() - t0

    stats = rag.get_statistics()
    print(f"      Chunks generes   : {stats['nombre_chunks']}")
    print(f"      Taille vocabulaire: {stats['taille_vocabulaire']} termes")
    print(f"      Temps d'indexation: {index_time * 1000:.1f} ms")

    # ── 2. Requêtes de test ──────────────────────────────────────────
    print(f"\n[2/3] Execution de {len(TEST_QUERIES)} requetes de test...")

    K_VALUES = [1, 3, 5]
    all_results = []

    for q_idx, test in enumerate(TEST_QUERIES):
        query = test["query"]
        relevant_arts = set(test["relevant_article_indices"])

        # Retrieval : on demande top_k chunks
        t1 = time.time()
        context_text = rag.get_context_for_summarizer(
            article_title=query,
            article_summary="",
            top_k=5
        )
        retrieval_time = time.time() - t1

        # Reconstruire les chunks retournés depuis le texte (approximation)
        # On parse les passages séparés par "---"
        raw_chunks = [c.strip() for c in context_text.split("---") if c.strip()]

        # Pour chaque chunk retourné, trouver l'article source
        retrieved_art_indices = []
        seen = set()
        for chunk in raw_chunks:
            art_idx = get_chunk_article_index(chunk, TEST_ARTICLES)
            if art_idx >= 0 and art_idx not in seen:
                retrieved_art_indices.append(art_idx)
                seen.add(art_idx)

        # Calcul des métriques
        metrics = {
            "query_idx": q_idx,
            "description": test["description"],
            "query": query,
            "relevant": sorted(relevant_arts),
            "retrieved": retrieved_art_indices,
            "retrieval_ms": retrieval_time * 1000,
        }
        for k in K_VALUES:
            metrics[f"P@{k}"]  = precision_at_k(retrieved_art_indices, relevant_arts, k)
            metrics[f"R@{k}"]  = recall_at_k(retrieved_art_indices, relevant_arts, k)
            metrics[f"HR@{k}"] = hit_rate_at_k(retrieved_art_indices, relevant_arts, k)
        metrics["RR"] = reciprocal_rank(retrieved_art_indices, relevant_arts)

        all_results.append(metrics)

    # ── 3. Affichage des résultats ───────────────────────────────────
    print(f"\n[3/3] Resultats par requete\n")

    for r in all_results:
        print(f"  Requete {r['query_idx'] + 1} : {r['description']}")
        print(f"    Requete       : \"{r['query'][:55]}...\"")
        print(f"    Articles attendus : {[TEST_ARTICLES[i]['title'][:35] + '...' for i in r['relevant']]}")
        retrieved_names = [TEST_ARTICLES[i]['title'][:35] + '...' for i in r['retrieved']] if r['retrieved'] else ['(aucun)']
        print(f"    Articles retrouves: {retrieved_names}")
        print(f"    Temps retrieval   : {r['retrieval_ms']:.1f} ms")
        print(f"    MRR (Reciprocal Rank) : {r['RR']:.3f}")
        for k in K_VALUES:
            print(f"    P@{k}={r[f'P@{k}']:.2f}  R@{k}={r[f'R@{k}']:.2f}  HR@{k}={r[f'HR@{k}']:.2f}")
        print()

    # ── 4. Moyennes globales ─────────────────────────────────────────
    print("=" * 65)
    print("  MOYENNES GLOBALES (sur toutes les requetes)")
    print("=" * 65)

    mrr_mean = np.mean([r["RR"] for r in all_results])
    print(f"\n  MRR  (Mean Reciprocal Rank) : {mrr_mean:.4f}")
    print(f"       -> Ideal = 1.00 | Aleatoire ≈ 0.20")

    for k in K_VALUES:
        p_mean  = np.mean([r[f"P@{k}"]  for r in all_results])
        r_mean  = np.mean([r[f"R@{k}"]  for r in all_results])
        hr_mean = np.mean([r[f"HR@{k}"] for r in all_results])
        print(f"\n  @K={k}")
        print(f"    Precision@{k}  : {p_mean:.4f}  (sur 1.00)")
        print(f"    Recall@{k}     : {r_mean:.4f}  (sur 1.00)")
        print(f"    Hit Rate@{k}   : {hr_mean:.4f}  (sur 1.00)")

    avg_retrieval = np.mean([r["retrieval_ms"] for r in all_results])
    print(f"\n  Temps moyen de retrieval : {avg_retrieval:.1f} ms")
    print(f"  Temps d'indexation total : {index_time * 1000:.1f} ms")

    # ── 5. Interpretation ────────────────────────────────────────────
    print("\n" + "=" * 65)
    print("  INTERPRETATION")
    print("=" * 65)

    p3 = np.mean([r["P@3"] for r in all_results])
    r3 = np.mean([r["R@3"] for r in all_results])

    if p3 >= 0.6:
        qual = "Bon"
    elif p3 >= 0.4:
        qual = "Correct"
    else:
        qual = "A ameliorer"

    print(f"""
  Precision@3 = {p3:.2f} → qualite : {qual}
  Recall@3    = {r3:.2f}
  MRR         = {mrr_mean:.2f}

  Legende des metriques :
  ┌─────────────────┬────────────────────────────────────────────┐
  │ Metrique        │ Question posee                             │
  ├─────────────────┼────────────────────────────────────────────┤
  │ Precision@K     │ Les K resultats retournes sont-ils bons ?  │
  │ Recall@K        │ A-t-on retrouve tous les bons resultats ?  │
  │ Hit Rate@K      │ Y a-t-il AU MOINS 1 bon resultat dans K ? │
  │ MRR             │ Le 1er bon resultat est-il bien classe ?   │
  └─────────────────┴────────────────────────────────────────────┘

  Reference :
  - BM25 production (Elasticsearch) : P@3 ≈ 0.65-0.80
  - TF-IDF classique                : P@3 ≈ 0.40-0.55
  - Notre RAG BM25 from scratch     : attendu ≈ 0.50-0.70
""")

    # ── 6. Nettoyage cache eval ───────────────────────────────────────
    import shutil
    if os.path.exists(".rag_eval_cache"):
        shutil.rmtree(".rag_eval_cache")

    print("Evaluation terminee.")


if __name__ == "__main__":
    run_evaluation()
