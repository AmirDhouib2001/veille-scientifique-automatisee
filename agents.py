"""
Agents CrewAI pour la veille scientifique automatisée
"""
from crewai import Agent, Task, Crew, Process, LLM
from tools.custom_rag import CustomRAG          # ✅ RAG From Scratch (BM25 + Cosinus NumPy)
from tools.database import DatabaseManager      # ✅ Archivage RDS PostgreSQL
from tools.pdf_generator import generate_pdf_report
from tools.relevance_scorer import RelevanceScorer
from config import Config                       # ✅ Import de la configuration sécurisée
from typing import List, Dict
import os

# Désactiver la télémétrie CrewAI
os.environ['CREWAI_TELEMETRY_OPT_OUT'] = 'true'

# Configuration : utiliser MCP ou appel direct
USE_MCP_ARXIV = os.getenv('USE_MCP_ARXIV', 'true').lower() == 'true'

if USE_MCP_ARXIV:
    from tools.arxiv_mcp_client import search_arxiv_sync as search_arxiv
    print("🔌 Utilisation du serveur MCP arXiv")
else:
    from tools.arxiv_tool import search_arxiv
    print("📚 Utilisation de l'appel direct arXiv")


class VeilleScientifiqueCrew:
    """Équipe d'agents pour la veille scientifique"""
    
    def __init__(self, keyword: str, max_articles: int = 10):
        """
        Initialise l'équipe d'agents
        
        Args:
            keyword: Mot-clé de recherche
            max_articles: Nombre maximum d'articles à récupérer
        """
        self.keyword = keyword
        self.max_articles = max_articles

        # ✅ RAG From Scratch — BM25 + Similarité Cosinus NumPy (pas de LangChain, pas de pgvector)
        self.custom_rag = CustomRAG(cache_dir=".rag_cache")
        
        # ✅ Chargement des secrets (AWS ou .env)
        Config.load_secrets()
        
        # On s'assure d'utiliser le premier modèle si c'est une liste séparée par des virgules
        model_name = Config.OPENAI_MODEL.split(',')[0] if ',' in Config.OPENAI_MODEL else Config.OPENAI_MODEL

        if not model_name:
            model_name = "bedrock/amazon.nova-micro-v1:0"

        # ✅ LLM via LiteLLM / CrewAI — Amazon Bedrock
        # LiteLLM lit automatiquement AWS_ACCESS_KEY_ID, AWS_SECRET_ACCESS_KEY,
        # AWS_DEFAULT_REGION depuis l'environnement Docker (injecté via .env)
        # Format du modèle : bedrock/<model_id>
        self.llm = LLM(
            model=model_name,
            aws_access_key_id=os.getenv("AWS_ACCESS_KEY_ID"),
            aws_secret_access_key=os.getenv("AWS_SECRET_ACCESS_KEY"),
            aws_region_name=os.getenv("AWS_DEFAULT_REGION", "us-east-1")
        )
        
        # Stockage des résultats intermédiaires
        self.articles = []
        self.article_summaries = []
    
    def create_collector_agent(self) -> Agent:
        """
        Crée l'agent Collector qui récupère les articles arXiv
        
        Returns:
            Agent Collector configuré
        """
        return Agent(
            role='Collecteur d\'Articles Scientifiques',
            goal=f'Récupérer les articles scientifiques les plus récents sur arXiv concernant le sujet : {self.keyword}',
            backstory=(
                'Expert en recherche scientifique avec une grande expérience '
                'dans la collecte et l\'organisation d\'articles académiques. '
                'Tu es capable d\'identifier rapidement les publications pertinentes '
                'et de les structurer pour une analyse ultérieure.'
            ),
            verbose=False,
            allow_delegation=False,
            llm=self.llm
        )
    
    def create_summarizer_agent(self) -> Agent:
        """
        Crée l'agent Summarizer qui résume les articles
        
        Returns:
            Agent Summarizer configuré
        """
        return Agent(
            role='Analyseur et Résumeur d\'Articles',
            goal='Créer des résumés précis et concis des articles scientifiques en utilisant le contexte RAG',
            backstory=(
                'Chercheur scientifique spécialisé dans l\'analyse et la synthèse '
                'd\'articles académiques. Tu excelles dans l\'extraction des points clés '
                'et la création de résumés fidèles au contenu original, sans ajout d\'information.'
            ),
            verbose=False,
            allow_delegation=False,
            llm=self.llm
        )
    
    def create_synthesizer_agent(self) -> Agent:
        """
        Crée l'agent Synthesizer qui crée la synthèse globale
        
        Returns:
            Agent Synthesizer configuré
        """
        return Agent(
            role='Synthétiseur de Veille Scientifique',
            goal='Créer une synthèse globale cohérente des tendances et découvertes scientifiques',
            backstory=(
                'Expert en veille scientifique avec une vision d\'ensemble exceptionnelle. '
                'Tu es capable d\'identifier les tendances émergentes, les points communs '
                'et les découvertes importantes à travers plusieurs articles scientifiques.'
            ),
            verbose=False,
            allow_delegation=False,
            llm=self.llm
        )
    
    def create_collection_task(self, agent: Agent) -> Task:
        """
        Crée la tâche de collecte d'articles
        
        Args:
            agent: Agent Collector
            
        Returns:
            Tâche de collecte configurée
        """
        return Task(
            description=(
                f'Rechercher et récupérer {self.max_articles} articles scientifiques récents '
                f'sur arXiv concernant le sujet : "{self.keyword}". '
                f'Pour chaque article, extraire : titre, auteurs, résumé, date de publication, et lien PDF.'
            ),
            agent=agent,
            expected_output=(
                f'Liste de {self.max_articles} articles avec leurs métadonnées complètes.'
            )
        )
    
    def create_summarization_task(self, agent: Agent) -> Task:
        """
        Crée la tâche de résumé des articles
        
        Args:
            agent: Agent Summarizer
            
        Returns:
            Tâche de résumé configurée
        """
        return Task(
            description=(
                f'Pour chaque article collecté sur le sujet "{self.keyword}" : '
                f'1. Utiliser le contexte récupéré par le moteur RAG BM25 (from scratch) pour enrichir la compréhension. '
                f'2. Créer un résumé détaillé (5-8 phrases) basé UNIQUEMENT sur le contenu de l\'article. '
                f'3. Ne jamais inventer ou ajouter d\'informations non présentes dans l\'article. '
                f'4. Structurer le résumé de manière claire et cohérente.'
            ),
            agent=agent,
            expected_output=(
                'Liste de résumés détaillés pour chaque article, '
                'avec titre, auteurs, date, et résumé enrichi par le contexte RAG from scratch.'
            )
        )
    
    def create_quick_summary_task(self, agent: Agent) -> Task:
        """
        Crée la tâche de résumé rapide (2-3 phrases)
        
        Args:
            agent: Agent Summarizer
            
        Returns:
            Tâche de résumé rapide configurée
        """
        return Task(
            description=(
                f'Créer un résumé ultra-concis (2-3 phrases maximum) des principales découvertes '
                f'concernant le sujet "{self.keyword}" basé sur les articles collectés. '
                f'Ce résumé doit être immédiatement compréhensible et informatif.'
            ),
            agent=agent,
            expected_output=(
                'Un résumé de 2-3 phrases présentant les points clés de la veille scientifique.'
            )
        )
    
    def create_synthesis_task(self, agent: Agent) -> Task:
        """
        Crée la tâche de synthèse globale
        
        Args:
            agent: Agent Synthesizer
            
        Returns:
            Tâche de synthèse configurée
        """
        return Task(
            description=(
                f'Créer une synthèse globale complète sur le sujet "{self.keyword}" en analysant '
                f'tous les résumés d\'articles enrichis par le moteur RAG (BM25 + Cosinus). Identifier : '
                f'1. Les tendances principales et thèmes récurrents. '
                f'2. Les découvertes ou innovations importantes. '
                f'3. Les points de convergence entre les différents articles. '
                f'4. Les perspectives futures et implications. '
                f'La synthèse doit être structurée et d\'environ 10-15 phrases.'
            ),
            agent=agent,
            expected_output=(
                'Une synthèse globale structurée présentant les tendances, '
                'découvertes et implications de la veille scientifique.'
            )
        )
    
    def execute_collection(self) -> List[Dict]:
        """
        Exécute la collecte d'articles depuis arXiv avec scoring de pertinence
        
        Returns:
            Liste des articles les plus pertinents
        """
        print(f"🔍 Recherche d'articles sur arXiv pour : {self.keyword}")
        
        # Récupération d'un pool plus large d'articles (3x le nombre demandé, max 50)
        pool_size = min(self.max_articles * 3, 50)
        print(f"   📥 Récupération de {pool_size} articles pour analyse...")

        candidate_articles = search_arxiv(self.keyword, pool_size)

        if not candidate_articles:
            print("❌ Aucun article trouvé")
            return []

        print(f"✅ {len(candidate_articles)} articles récupérés")

        # Calcul des scores de pertinence
        print("🎯 Analyse de la pertinence des articles...")
        scorer = RelevanceScorer(self.keyword)

        # Tri et sélection des meilleurs articles
        self.articles = scorer.rank_articles(candidate_articles, top_n=self.max_articles)

        # Affichage des scores (top 3 pour debug)
        print("\n   📊 Top 3 des articles les plus pertinents :")
        for i, article in enumerate(self.articles[:3], 1):
            score = article.get('relevance_score', 0)
            title_preview = article['title'][:60] + ('...' if len(article['title']) > 60 else '')
            print(f"      {i}. [{score:.1f}/100] {title_preview}")

        print(f"\n✅ {len(self.articles)} articles les plus pertinents sélectionnés")

        # ✅ Filtre de seuil : on ne garde que les articles réellement pertinents
        MIN_RELEVANCE_SCORE = 15.0
        filtered = [a for a in self.articles if a.get('relevance_score', 0) >= MIN_RELEVANCE_SCORE]
        if len(filtered) < len(self.articles):
            rejected = len(self.articles) - len(filtered)
            print(f"⚠️  {rejected} article(s) rejetés (score < {MIN_RELEVANCE_SCORE}/100) — trop peu pertinents.")
        if filtered:
            self.articles = filtered
        else:
            # Aucun article au-dessus du seuil : on garde quand même le meilleur
            print("⚠️  Aucun article très pertinent trouvé — affichage du meilleur résultat disponible.")
            self.articles = self.articles[:1] if self.articles else []

        print(f"✅ {len(self.articles)} article(s) retenus pour l'analyse LLM")

        # ✅ Archivage Cloud (AWS RDS PostgreSQL) — Stockage froid
        print("💾 Sauvegarde de l'historique dans PostgreSQL...")
        try:
            db = DatabaseManager()
            stored_count = db.store_multiple_articles(self.articles, self.keyword)
            print(f"✅ {stored_count} articles archivés dans PostgreSQL.")
        except Exception as e:
            print(f"⚠️ Archivage ignoré (PostgreSQL non disponible en local) : {e}")

        # ✅ RAG From Scratch : Indexation en mémoire (BM25 + NumPy)
        print("🧠 Indexation des articles dans le moteur RAG from scratch...")
        self.custom_rag.index_articles(self.articles)
        stats = self.custom_rag.get_statistics()
        print(f"✅ Index RAG construit : {stats['nombre_chunks']} chunks, vocabulaire de {stats['taille_vocabulaire']} termes")
        
        return self.articles

    
    def execute_summarization(self) -> List[Dict]:
        """
        Exécute le résumé des articles avec le RAG From Scratch (BM25 + Cosinus NumPy)
        
        Returns:
            Liste des articles avec leurs résumés
        """
        if not self.articles:
            print("❌ Aucun article à résumer")
            return []
        
        print(f"📝 Résumé de {len(self.articles)} articles avec RAG...")
        
        summarizer_agent = self.create_summarizer_agent()
        
        for idx, article in enumerate(self.articles, 1):
            print(f"  📄 [{idx}/{len(self.articles)}] Traitement : {article['title'][:60]}...")
            
            # ✅ RAG From Scratch : Recherche par similarité cosinus (BM25 + NumPy)
            context = self.custom_rag.get_context_for_summarizer(
                article_title=article['title'],
                article_summary=article['summary'],
                top_k=3
            )
            
            # Création de la tâche de résumé pour cet article
            summary_task = Task(
                description=(
                    f'Résumer l\'article suivant en 5-8 phrases basées UNIQUEMENT sur le contenu fourni :\n\n'
                    f'Titre : {article["title"]}\n'
                    f'Résumé original : {article["summary"]}\n\n'
                    f'Contexte additionnel (si pertinent) :\n{context}\n\n'
                    f'Règles strictes :\n'
                    f'- Ne jamais inventer ou ajouter d\'informations\n'
                    f'- Rester fidèle au contenu de l\'article\n'
                    f'- Être clair et concis'
                ),
                agent=summarizer_agent,
                expected_output='Un résumé détaillé de 5-8 phrases'
            )
            
            # Création d'un crew temporaire pour cette tâche
            temp_crew = Crew(
                agents=[summarizer_agent],
                tasks=[summary_task],
                process=Process.sequential,
                verbose=False
            )
            
            # Exécution
            result = temp_crew.kickoff()
            print(f"  ✅ [{idx}/{len(self.articles)}] Résumé terminé")
            
            # Ajout du résumé à l'article
            self.article_summaries.append({
                'title': article['title'],
                'authors': article['authors'],
                'published': article['published'],
                'pdf_url': article['pdf_url'],
                'summary': str(result)
            })
        
        print(f"✅ {len(self.article_summaries)} articles résumés")
        return self.article_summaries
    
    def execute_quick_summary(self) -> str:
        """
        Génère un résumé rapide (2-3 phrases) pour affichage immédiat
        
        Returns:
            Résumé rapide
        """
        if not self.articles:
            return "Aucun article trouvé pour ce mot-clé."
        
        print("⚡ Génération du résumé rapide...")
        
        # Création du contexte pour le résumé rapide
        titles_and_summaries = "\n\n".join([
            f"- {article['title']}: {article['summary'][:200]}..."
            for article in self.articles[:3]  # Utilise les 3 premiers articles
        ])
        
        summarizer_agent = self.create_summarizer_agent()
        quick_task = Task(
            description=(
                f'Créer un résumé ultra-concis de 2-3 phrases maximum sur les principales découvertes '
                f'concernant "{self.keyword}" basé sur ces articles :\n\n'
                f'{titles_and_summaries}\n\n'
                f'Le résumé doit être immédiatement compréhensible et informatif.'
            ),
            agent=summarizer_agent,
            expected_output='Un résumé de 2-3 phrases maximum'
        )
        
        crew = Crew(
            agents=[summarizer_agent],
            tasks=[quick_task],
            process=Process.sequential,
            verbose=False
        )
        
        result = crew.kickoff()
        quick_summary = str(result)
        
        print("✅ Résumé rapide généré")
        return quick_summary
    
    def execute_global_synthesis(self) -> str:
        """
        Génère la synthèse globale détaillée
        
        Returns:
            Synthèse globale
        """
        if not self.article_summaries:
            return "Aucun résumé disponible pour créer une synthèse."
        
        print("📊 Génération de la synthèse globale...")
        
        # ✅ RAG From Scratch : Enrichissement thématique avant synthèse
        # On interroge le RAG pour regrouper les passages par sous-thème
        rag_context_thematic = self.custom_rag.get_context_for_synthesizer(
            theme_query=self.keyword,
            top_k=5
        )

        # Contexte classique : tous les résumés
        all_summaries = "\n\n".join([
            f"Article : {article['title']}\nRésumé : {article['summary']}"
            for article in self.article_summaries
        ])
        
        synthesizer_agent = self.create_synthesizer_agent()
        synthesis_task = Task(
            description=(
                f'Créer une synthèse globale complète sur "{self.keyword}" en analysant '
                f'les résumés suivants :\n\n{all_summaries}\n\n'
                f'Passages clés identifiés par le moteur RAG (BM25 + Cosinus) :\n{rag_context_thematic}\n\n'
                f'Identifier :\n'
                f'1. Les tendances principales et thèmes récurrents\n'
                f'2. Les découvertes ou innovations importantes\n'
                f'3. Les points de convergence entre les articles\n'
                f'4. Les perspectives futures et implications\n\n'
                f'Synthèse de 10-15 phrases, structurée et cohérente.'
            ),
            agent=synthesizer_agent,
            expected_output='Une synthèse globale structurée de 10-15 phrases'
        )
        
        crew = Crew(
            agents=[synthesizer_agent],
            tasks=[synthesis_task],
            process=Process.sequential,
            verbose=False
        )
        
        result = crew.kickoff()
        global_synthesis = str(result)
        
        print("✅ Synthèse globale générée")
        return global_synthesis
    
    def generate_pdf_report(self, global_synthesis: str, output_dir: str = "reports") -> str:
        """
        Génère le rapport PDF final
        
        Args:
            global_synthesis: Synthèse globale
            output_dir: Répertoire de sortie
            
        Returns:
            Chemin du fichier PDF généré
        """
        print("📄 Génération du rapport PDF...")
        
        pdf_path = generate_pdf_report(
            keyword=self.keyword,
            global_summary=global_synthesis,
            article_summaries=self.article_summaries,
            output_dir=output_dir
        )
        
        if pdf_path:
            print(f"✅ Rapport PDF généré : {pdf_path}")
        else:
            print("❌ Erreur lors de la génération du PDF")
        
        return pdf_path
    
    def run_complete_workflow(self) -> Dict:
        """
        Exécute le workflow complet de veille scientifique
        
        Returns:
            Dictionnaire contenant tous les résultats
        """
        print(f"\n{'='*60}")
        print("🚀 DÉMARRAGE DE LA VEILLE SCIENTIFIQUE")
        print(f"   Mot-clé : {self.keyword}")
        print(f"   Nombre d'articles : {self.max_articles}")
        print(f"{'='*60}\n")
        
        # 1. Collecte des articles
        articles = self.execute_collection()
        
        if not articles:
            return {
                'success': False,
                'error': 'Aucun article trouvé',
                'quick_summary': 'Aucun article trouvé pour ce mot-clé.',
                'pdf_path': None
            }
        
        # 2. Génération du résumé rapide
        quick_summary = self.execute_quick_summary()
        
        # 3. Résumé des articles avec RAG
        article_summaries = self.execute_summarization()
        
        # 4. Synthèse globale
        global_synthesis = self.execute_global_synthesis()
        
        # 5. Génération du PDF
        pdf_path = self.generate_pdf_report(global_synthesis)
        
        print(f"\n{'='*60}")
        print("✅ VEILLE SCIENTIFIQUE TERMINÉE AVEC SUCCÈS")
        print(f"{'='*60}\n")
        
        return {
            'success': True,
            'keyword': self.keyword,
            'articles_count': len(articles),
            'quick_summary': quick_summary,
            'global_synthesis': global_synthesis,
            'article_summaries': article_summaries,
            'pdf_path': pdf_path
        }