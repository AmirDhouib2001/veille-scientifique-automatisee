# B.I.S.T — Architecture Technique Complète

> **Be Informed · Science Trends**  
> Documentation destinée aux membres du groupe pour la soutenance.

---

## Table des matières

1. [Vue d'ensemble](#1-vue-densemble)
2. [Le RAG From Scratch](#2-le-rag-from-scratch)
3. [Sélection des articles : du pool au résultat final](#3-sélection-des-articles--du-pool-au-résultat-final)
4. [Système de scoring détaillé](#4-système-de-scoring-détaillé)
5. [Les agents CrewAI](#5-les-agents-crewai)
6. [Le protocole MCP (Model Context Protocol)](#6-le-protocole-mcp-model-context-protocol)
7. [Workflow complet — Exemple avec 3 articles](#7-workflow-complet--exemple-avec-3-articles)
8. [Base de données PostgreSQL](#8-base-de-données-postgresql)
9. [Dashboard Semantic Scholar](#9-dashboard-semantic-scholar)

---

## 1. Vue d'ensemble

```
Utilisateur tape "machine learning"
        │
        ▼
[Streamlit Frontend] ──POST /api/search──► [FastAPI Backend]
                                                  │
                            ┌─────────────────────┤
                            │                     │
                      [MCP arXiv]          [RelevanceScorer]
                      Récupère 3×N          Score chaque article
                      articles candidats    sur 6 critères
                            │                     │
                            └──────────┬──────────┘
                                       │
                                  Filtrage MIN_SCORE=15
                                       │
                                  [CustomRAG]
                                  Indexe les N articles retenus
                                  (BM25 + Cosinus NumPy)
                                       │
                           ┌───────────┼───────────┐
                           │           │           │
                      [Agent        [Agent      [Agent
                      Collector]  Summarizer]  Synthesizer]
                           │           │           │
                           └───────────┴───────────┘
                                       │
                                  [PDF Generator]
                                       │
                               Résultats affichés
                               + PDF téléchargeable
```

---

## 2. Le RAG From Scratch

### Pourquoi "from scratch" ?

Le RAG est construit **sans LangChain, sans pgvector, sans Chroma**.  
Uniquement **Python + NumPy**. Choix académique pour démontrer la maîtrise des algorithmes sous-jacents.

### Les 5 étapes du pipeline RAG

#### Étape 1 — Préprocesseur de texte (`TextPreprocessor`)

Chaque texte passe par :

```
Texte brut
    │
    ├─ Mise en minuscules
    ├─ Suppression des URLs, emails, chiffres
    ├─ Remplacement des tirets par des espaces
    ├─ Suppression de la ponctuation
    ├─ Filtrage des stopwords (EN + FR, ~150 mots)
    └─ Stemming léger (suppression des suffixes : -ing, -ation, -tion, -ed...)
    │
    ▼
["learn", "neural", "network", "train", "classif", ...]
```

**Exemple concret :**
```
Input  : "Deep Learning-based classification of neural networks"
Output : ["deep", "learn", "classif", "neural", "network"]
```

#### Étape 2 — Chunking avec chevauchement (`TextChunker`)

Les résumés d'articles sont découpés en **chunks de 100 tokens** avec un **chevauchement de 20 tokens**.

```
Résumé (300 tokens) → [Chunk 1: tokens 0-99]
                       [Chunk 2: tokens 80-179]   ← chevauchement de 20
                       [Chunk 3: tokens 160-259]
                       [Chunk 4: tokens 240-299]
```

**Pourquoi le chevauchement ?**  
Si une phrase clé se trouve à la frontière de deux chunks, le chevauchement garantit qu'elle sera entière dans au moins un chunk.

#### Étape 3 — Vectorisation BM25 (`BM25Index`)

BM25 (Best Match 25) est l'algorithme de référence en recherche d'information. Il améliore TF-IDF en ajoutant deux paramètres :

```
           TF(t,d) × (k1 + 1)
BM25 = ─────────────────────────────── × IDF(t)
        TF(t,d) + k1 × (1 - b + b × dl/avgdl)
```

| Paramètre | Valeur | Rôle |
|---|---|---|
| `k1 = 1.5` | Saturation du TF | Évite qu'un mot répété 100x soit 100x plus important |
| `b = 0.75` | Normalisation longueur | Pénalise les documents très longs |
| `dl` | Longueur du document | Longueur du chunk courant |
| `avgdl` | Longueur moyenne | Moyenne de tous les chunks indexés |

**Résultat :** Pour chaque chunk, un vecteur NumPy de dimension `|vocabulaire|` est créé.

#### Étape 4 — Index en mémoire + cache disque

```python
# En mémoire
self.bm25_matrix   # shape: (nb_chunks, taille_vocabulaire) — NumPy array
self.chunks        # liste des textes bruts
self.vocabulary    # dict {terme: index}

# Sur disque (.rag_cache/)
cache.pkl          # Sérialisé avec pickle, clé = hash SHA256 des articles
```

Le cache évite de recalculer l'index si les mêmes articles sont retraités.

#### Étape 5 — Retrieval par similarité cosinus

Quand un agent demande du contexte pour un article :

```
1. Requête = titre + résumé de l'article
2. Tokenisation + BM25 vectorisation de la requête
3. Similarité cosinus entre le vecteur requête et TOUS les chunks :

   cos(A,B) = (A · B) / (||A|| × ||B||)

4. np.argpartition → sélection des Top-K chunks les plus proches
5. Retour des K passages textuels comme contexte pour le LLM
```

---

## 3. Sélection des articles : du pool au résultat final

### La règle du pool 3×

L'utilisateur demande `N` articles. Le système récupère `min(N × 3, 50)` candidats.

**Exemple : l'utilisateur demande 4 articles**

```
N = 4  →  pool_size = min(4×3, 50) = 12 articles récupérés depuis arXiv
```

### Phase 1 — Récupération depuis arXiv via MCP

Le serveur MCP arXiv construit une requête ciblée :

```python
query = f'ti:"{keyword}" OR abs:"{keyword}"'
# Filtre sur les catégories Computer Science uniquement
# Tri par date de soumission (plus récents en premier)
```

ArXiv retourne donc 12 articles dont le **titre ou le résumé** contient le mot-clé.

### Phase 2 — Scoring de pertinence (sur les 12)

Chacun des 12 articles reçoit un score entre 0 et 100 (voir section 4).

**Exemple avec "machine learning" et 12 articles :**

```
Article 1 : "Machine Learning for Drug Discovery"         → 87.3/100
Article 2 : "Deep Learning Image Classification"          → 72.1/100
Article 3 : "Machine Learning in Climate Models"          → 68.4/100
Article 4 : "A Survey of Machine Learning Methods"        → 65.2/100
Article 5 : "Quantum Computing Algorithms"                → 22.1/100  ← faible
Article 6 : "Neural Networks for NLP"                     → 18.7/100
Article 7 : "Distributed Systems with Learning"           → 16.3/100
Article 8 : "Physics-Informed Neural Networks"            → 14.8/100  ← sous seuil
Article 9 : "Topology in Mathematics"                     → 12.1/100  ← rejeté
Article 10: "Chemical Learning Processes"                 → 10.4/100  ← rejeté
Article 11: "Economic Policy Learning"                    → 9.2/100   ← rejeté
Article 12: "Molecular Dynamics Simulation"               → 6.1/100   ← rejeté
```

### Phase 3 — Tri et sélection Top-N

```python
scored_articles.sort(key=lambda x: x['relevance_score'], reverse=True)
top_4 = scored_articles[:4]
```

**Résultat :** Articles 1, 2, 3, 4 sont retenus (scores 87.3, 72.1, 68.4, 65.2).

### Phase 4 — Filtre de seuil MIN_SCORE = 15

```python
MIN_RELEVANCE_SCORE = 15.0
filtered = [a for a in top_4 if a['relevance_score'] >= 15.0]
```

Les articles 8-12 (scores < 15) auraient été rejetés même s'ils avaient fini dans le Top-4.  
**Pourquoi 15 ?** En dessous de 15/100, un article n'a quasiment aucun lien sémantique avec la requête — le LLM perdrait son temps à les analyser.

**Fallback :** Si TOUS les articles sont sous le seuil, on garde quand même le meilleur (pour ne pas afficher une page vide).

---

## 4. Système de scoring détaillé

### Les 6 critères et leurs poids

| Critère | Poids | Description |
|---|---|---|
| `exact_phrase` | **30%** | La phrase exacte du mot-clé est-elle présente dans titre+résumé ? |
| `title_match` | **25%** | Correspondance dans le titre (signal très discriminant) |
| `tf_idf` | **20%** | Fréquence pondérée des termes dans le corpus |
| `category` | **15%** | L'article est-il dans une catégorie arXiv pertinente ? |
| `keyword_freq` | **7%** | Fréquence brute des termes du mot-clé |
| `recency` | **3%** | Fraîcheur de l'article (secondaire) |

### Détail de chaque critère

**Exact Phrase (30%)** — Signal le plus fort
```
"machine learning" trouvé dans le texte → 1.0 (score maximal)
"machine learning" absent               → 0.0
```

**Title Match (25%)** — Hiérarchie de correspondance
```
Phrase exacte dans le titre          → 1.00
Tous les bigrammes dans le titre     → 0.85
Tous les termes dans le titre        → 0.65
Au moins un terme dans le titre      → 0.25
Aucun terme                          → 0.00
```

**Category Score (15%)** — Mapping mot-clé → catégories arXiv
```python
KEYWORD_CATEGORY_HINTS = {
    'machine learning': ['cs.LG', 'stat.ML', 'cs.AI'],
    'docker':           ['cs.DC', 'cs.OS', 'cs.SE'],
    'computer vision':  ['cs.CV'],
    ...
}
# Match exact de catégorie → 1.0
# Même famille (cs.*) → 0.6
# Hors domaine (physique, math pures) → 0.1
```

**Score final :**
```
score = (0.30 × exact) + (0.25 × title) + (0.20 × tfidf)
      + (0.15 × category) + (0.07 × freq) + (0.03 × recency)
score_sur_100 = score × 100
```

---

## 5. Les agents CrewAI

Le framework **CrewAI** orchestre des agents IA autonomes. Chaque agent a un rôle, un objectif, et une backstory qui guide le LLM.

**LLM utilisé :** Amazon Bedrock — `amazon.nova-micro-v1:0`  
**Interface :** LiteLLM (lit automatiquement les credentials AWS depuis l'environnement Docker)

---

### Agent 1 — Collector (Collecteur d'Articles)

| Attribut | Valeur |
|---|---|
| **Rôle** | Collecteur d'Articles Scientifiques |
| **Objectif** | Récupérer les articles arXiv les plus récents sur le sujet |
| **Utilise le RAG ?** | Non — il déclenche la collecte et l'indexation RAG |
| **Tâche** | `execute_collection()` |

**Ce qu'il fait concrètement :**
1. Appelle le MCP arXiv pour récupérer le pool d'articles
2. Déclenche le `RelevanceScorer` pour scorer et trier
3. Applique le filtre MIN_SCORE = 15
4. Archive les articles retenus dans PostgreSQL
5. **Indexe les articles dans le RAG** (`custom_rag.index_articles()`)

**N'utilise pas directement le LLM** pour cette phase — c'est du code Python pur.

---

### Agent 2 — Summarizer (Résumeur d'Articles)

| Attribut | Valeur |
|---|---|
| **Rôle** | Analyseur et Résumeur d'Articles |
| **Objectif** | Créer des résumés précis en utilisant le contexte RAG |
| **Utilise le RAG ?** | **Oui** — interroge le RAG avant chaque résumé |
| **Tâche** | `execute_summarization()` (une tâche par article) |

**Ce qu'il fait concrètement (pour chaque article) :**

```
Pour l'article "Machine Learning for Drug Discovery" :
    │
    ├─ RAG Query : titre + résumé de l'article
    │   → Retrieval Top-3 chunks les plus proches par cosinus
    │   → Contexte additionnel = 3 passages d'autres articles connexes
    │
    ├─ Construction du prompt LLM :
    │   "Résume cet article en 5-8 phrases. 
    │    Titre: ...
    │    Résumé original: ...
    │    Contexte additionnel: [3 passages RAG]
    │    Règles: ne jamais inventer."
    │
    └─ Appel LLM Amazon Nova Micro
        → Résumé enrichi de 5-8 phrases
```

**Pourquoi le RAG ici ?**  
Le RAG fournit des passages d'autres articles connexes pour enrichir la compréhension. Si l'article A parle de "transfer learning" et que l'article B (déjà indexé) explique ce concept, le Summarizer peut utiliser cette explication pour contextualiser le résumé de A.

**Tâche rapide (`execute_quick_summary`) :**  
Résumé de 2-3 phrases sur l'ensemble des articles (affiché immédiatement dans l'UI).

---

### Agent 3 — Synthesizer (Synthétiseur Global)

| Attribut | Valeur |
|---|---|
| **Rôle** | Synthétiseur de Veille Scientifique |
| **Objectif** | Créer une synthèse globale cohérente des tendances |
| **Utilise le RAG ?** | **Oui** — interroge le RAG de façon thématique |
| **Tâche** | `execute_global_synthesis()` |

**Ce qu'il fait concrètement :**

```
1. Collecte tous les résumés produits par l'Agent 2
2. RAG Query thématique : "machine learning" → Top-5 chunks thématiques
   (identifie les passages les plus représentatifs du thème)
3. Construction du prompt :
   "Synthèse de 10-15 phrases sur [mot-clé].
    Résumés des articles: [tous les résumés]
    Passages clés RAG: [5 chunks thématiques]
    Identifier: tendances, innovations, convergences, perspectives."
4. Appel LLM → Synthèse globale structurée
```

**Résultat :** Un texte de 10-15 phrases présentant les tendances du domaine.

---

### Agent 4 — PDF Generator

| Attribut | Valeur |
|---|---|
| **Rôle** | Générateur de rapport |
| **Objectif** | Créer un PDF téléchargeable |
| **Utilise le RAG ?** | Non |
| **Tâche** | `generate_pdf_report()` |

Compile la synthèse globale + tous les résumés dans un PDF formaté.

---

## 6. Le protocole MCP (Model Context Protocol)

### Qu'est-ce que MCP ?

MCP est un standard open-source (Anthropic, 2024) qui permet aux LLM de communiquer avec des outils externes de façon standardisée. C'est une alternative aux "function calling" propriétaires.

### Architecture MCP dans le projet

```
[Backend FastAPI]
       │
       │  (subprocess + stdio)
       ▼
[arxiv_mcp_client.py]  ←── Client MCP (côté consommateur)
       │
       │  JSON-RPC 2.0 via stdin/stdout
       ▼
[mcp_servers/arxiv_server.py]  ←── Serveur MCP (côté fournisseur)
       │
       │  Bibliothèque Python arxiv
       ▼
[API arXiv publique]  ←── Source de données
```

### Communication JSON-RPC

**Requête du client :**
```json
{
  "jsonrpc": "2.0",
  "method": "tools/call",
  "params": {
    "name": "search_arxiv",
    "arguments": {
      "keyword": "machine learning",
      "max_results": 12
    }
  },
  "id": 1
}
```

**Réponse du serveur :**
```json
{
  "jsonrpc": "2.0",
  "result": {
    "content": [
      {
        "type": "text",
        "text": "[{\"title\": \"Machine Learning for...\", \"authors\": [...], ...}]"
      }
    ]
  },
  "id": 1
}
```

### La requête arXiv optimisée

```python
# Construction de la requête dans arxiv_server.py
query = f'ti:"{keyword}" OR abs:"{keyword}"'
# ti: = recherche dans le titre
# abs: = recherche dans le résumé (abstract)
# Filtre catégories CS : cat:cs.*
```

**Avantage :** Filtre à la source. ArXiv ne renvoie que des articles où le mot-clé est dans le titre ou le résumé — pas juste dans les métadonnées.

### Pourquoi MCP plutôt qu'un appel direct ?

| Critère | Appel direct | MCP |
|---|---|---|
| Découplage | Non | Oui — serveur remplaçable |
| Standardisation | Non | Oui — protocole JSON-RPC |
| Scalabilité | Difficile | Facile — plusieurs serveurs MCP |
| Compatibilité agents | Limitée | Native avec CrewAI/LangChain |

---

## 7. Workflow complet — Exemple avec 3 articles

**Contexte :** Utilisateur recherche `"docker"`, demande 3 articles.

```
pool_size = min(3×3, 50) = 9 articles récupérés depuis arXiv
```

### Phase 1 — MCP récupère 9 candidats

```
Candidat 1: "How does Docker affect energy consumption?"   pub: 2024-03-15  cat: cs.DC
Candidat 2: "Dockerization Impacts in Database Performance" pub: 2024-02-20  cat: cs.DB
Candidat 3: "Docker Does Not Guarantee Reproducibility"    pub: 2023-11-10  cat: cs.SE
Candidat 4: "Container Orchestration with Kubernetes"      pub: 2024-01-05  cat: cs.DC
Candidat 5: "Microservices Architecture Patterns"          pub: 2023-10-22  cat: cs.SE
Candidat 6: "Linux Kernel Namespaces and cgroups"          pub: 2023-09-18  cat: cs.OS
Candidat 7: "Cloud Cost Optimization Strategies"           pub: 2024-03-01  cat: cs.NI
Candidat 8: "Quantum Error Correction in Circuits"         pub: 2024-02-14  cat: quant-ph
Candidat 9: "Protein Folding Neural Networks"              pub: 2024-01-30  cat: q-bio
```

### Phase 2 — Scoring des 9 candidats

| Article | Phrase exacte | Titre | TF-IDF | Catégorie | Fréq | Récence | **Total** |
|---|---|---|---|---|---|---|---|
| C1 Docker energy | 1.0 | 1.0 | 0.82 | 1.0 | 0.9 | 0.95 | **90.5** |
| C2 Dockerization DB | 0.9 | 0.85 | 0.75 | 1.0 | 0.8 | 0.80 | **87.3** |
| C3 Docker Reproducibility | 1.0 | 1.0 | 0.70 | 0.6 | 0.8 | 0.60 | **83.1** |
| C4 Kubernetes | 0.0 | 0.0 | 0.25 | 1.0 | 0.3 | 0.90 | **32.5** |
| C5 Microservices | 0.0 | 0.0 | 0.15 | 0.6 | 0.2 | 0.55 | **18.4** |
| C6 Linux Kernel | 0.0 | 0.0 | 0.10 | 0.6 | 0.1 | 0.45 | **13.2** |
| C7 Cloud Cost | 0.0 | 0.0 | 0.08 | 0.6 | 0.1 | 0.88 | **12.9** |
| C8 Quantum | 0.0 | 0.0 | 0.0 | 0.1 | 0.0 | 0.82 | **2.7** |
| C9 Protein | 0.0 | 0.0 | 0.0 | 0.1 | 0.0 | 0.88 | **2.8** |

### Phase 3 — Sélection Top-3

```
Retenus : C1 (90.5), C2 (87.3), C3 (83.1)
Rejetés : C4-C9 (scores trop bas ou hors domaine)
Vérification seuil 15 : tous les 3 sont au-dessus ✓
```

### Phase 4 — Indexation RAG

```
CustomRAG.index_articles([C1, C2, C3])
   │
   ├─ Tokenisation des 3 articles
   ├─ Chunking : 3 articles → ~12 chunks (100 tokens, overlap 20)
   ├─ Vectorisation BM25 → matrice NumPy (12 × |vocab|)
   └─ Mise en cache : .rag_cache/hash_sha256.pkl
```

### Phase 5 — Agent Summarizer (pour C1)

```
Article C1 : "How does Docker affect energy consumption?"

RAG Query → titre + résumé de C1
→ Top-3 chunks similaires :
   Chunk de C2 : "...containerized workloads consume 15% more CPU..."
   Chunk de C3 : "...Docker environments show variance in execution..."
   Chunk de C1 : "...energy profiling of Docker containers shows..."

Prompt LLM :
"Résumé de C1 en 5-8 phrases.
 Titre: How does Docker affect energy consumption?
 Résumé original: [400 mots]
 Contexte RAG: [3 passages pertinents d'autres articles]
 Règle: ne pas inventer."

→ LLM (Amazon Nova Micro) génère un résumé enrichi
```

### Phase 6 — Agent Synthesizer

```
Input :
  - Résumé C1 (enrichi) : "Docker impacte la consommation énergétique..."
  - Résumé C2 (enrichi) : "La dockerisation affecte les performances DB..."
  - Résumé C3 (enrichi) : "La reproductibilité des conteneurs est limitée..."
  
RAG thématique "docker" → 5 chunks les plus représentatifs

Prompt LLM :
"Synthèse de 10-15 phrases sur 'docker'.
 Résumés: [C1, C2, C3]
 Passages RAG clés: [5 chunks]
 Identifier: tendances, innovations, convergences, perspectives."

→ Synthèse : "Les recherches récentes sur Docker révèlent trois axes majeurs :
   l'impact énergétique de la conteneurisation (+15-30% consommation CPU),
   les effets sur les performances des bases de données (-8% throughput mesuré),
   et les limites de reproductibilité dans les environnements scientifiques..."
```

### Phase 7 — PDF + Retour utilisateur

```
generate_pdf_report(synthesis, [résumé_C1, résumé_C2, résumé_C3])
    → reports/docker_2024-05-25.pdf

Frontend affiche :
  - Résumé rapide (2-3 phrases)
  - 3 cartes d'articles avec résumés enrichis
  - Bouton de téléchargement PDF
  - Archivage dans PostgreSQL
```

---

## 8. Base de données PostgreSQL

### Tables

**`articles`** — Historique des articles analysés
```sql
id, title, authors (JSON), summary, published, 
pdf_url, categories (JSON), keyword, relevance_score, created_at
```

**`feedbacks`** — Avis utilisateurs
```sql
id, email, keyword_searched, overall_rating (1-5),
relevance_rating (1-5), summary_quality_rating (1-5),
would_recommend (bool), comment, created_at
```

**`semantic_scholar_papers`** — Dashboard tendances
```sql
id, s2_paper_id (UNIQUE), doi, title, authors, year,
publication_date, abstract, citation_count,
influential_citation_count, fields_of_study, venue,
pdf_url, last_updated, created_at
```

### Stratégie UPSERT (Semantic Scholar)

```sql
INSERT INTO semantic_scholar_papers (...)
ON CONFLICT (s2_paper_id) DO UPDATE SET
    citation_count             = EXCLUDED.citation_count,
    influential_citation_count = EXCLUDED.influential_citation_count,
    last_updated               = NOW();
```

Si l'article existe déjà : on met à jour uniquement les statistiques qui changent (citations).  
Si l'article est nouveau : on l'insère complètement.

---

## 9. Dashboard Semantic Scholar

### Workflow de synchronisation

```
Cron (planifié) → POST /api/dashboard/sync
                        │
                  BackgroundTask FastAPI
                        │
                  SemanticScholarClient.sync_all()
                  8 requêtes × 20 articles :
                    - "machine learning"      (trending)
                    - "deep learning"         (trending)
                    - "large language model"  (trending)
                    - "computer vision"       (trending)
                    - "artificial intelligence" (latest)
                    - "neural network"        (latest)
                    - "reinforcement learning" (latest)
                    - "natural language processing" (latest)
                        │
                  ~160 articles uniques
                        │
                  upsert_semantic_papers()
                  → INSERT nouveaux
                  → UPDATE citations existants
                        │
                  Dashboard rechargé
```

### Métriques affichées

| Métrique | SQL | Interprétation |
|---|---|---|
| Articles indexés | `COUNT(*)` | Volume total de l'index |
| Citations moyennes | `AVG(citation_count)` | Impact moyen du corpus |
| Max citations | `MAX(citation_count)` | Article le plus influent |
| Total citations | `SUM(citation_count)` | Influence cumulée du corpus |
| Distribution domaines | `GROUP BY fields_of_study` | Répartition thématique |

---

*Document généré le 25/05/2026 — Version projet B.I.S.T*
