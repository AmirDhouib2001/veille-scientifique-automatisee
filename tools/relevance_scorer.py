"""
Système de scoring de pertinence pour les articles scientifiques
"""
from typing import List, Dict
import re
from collections import Counter
import math


class RelevanceScorer:
    """Calcule un score de pertinence pour chaque article"""
    
    def __init__(self, keyword: str):
        """
        Initialise le scorer avec le mot-clé de recherche
        
        Args:
            keyword: Mot-clé de recherche de l'utilisateur
        """
        self.keyword = keyword.lower()
        self.keyword_terms = self._extract_terms(keyword)
    
    def _extract_terms(self, text: str) -> List[str]:
        """
        Extrait les termes d'un texte (tokenization simple)
        
        Args:
            text: Texte à analyser
            
        Returns:
            Liste des termes extraits
        """
        # Nettoyage et extraction des mots
        text = text.lower()
        text = re.sub(r'[^\w\s]', ' ', text)
        terms = [term for term in text.split() if len(term) > 2]
        return terms
    
    def _calculate_keyword_frequency_score(self, text: str) -> float:
        """
        Calcule le score basé sur la fréquence des termes du mot-clé
        
        Args:
            text: Texte à analyser (titre + résumé)
            
        Returns:
            Score de fréquence normalisé (0-1)
        """
        text_terms = self._extract_terms(text)
        
        if not text_terms:
            return 0.0
        
        # Comptage des occurrences des termes du mot-clé
        matches = sum(1 for term in text_terms if term in self.keyword_terms)
        
        # Normalisation par la longueur du texte
        score = matches / len(text_terms)
        
        # Bonus si tous les termes du mot-clé sont présents
        all_terms_present = all(term in text_terms for term in self.keyword_terms)
        if all_terms_present:
            score *= 1.5
        
        return min(score, 1.0)
    
    def _calculate_title_match_score(self, title: str) -> float:
        """
        Calcule un score basé sur la présence du mot-clé dans le titre
        
        Args:
            title: Titre de l'article
            
        Returns:
            Score de correspondance du titre (0-1)
        """
        title_lower = title.lower()
        title_terms = self._extract_terms(title)
        
        # Score de base si le mot-clé exact est dans le titre
        exact_match = self.keyword in title_lower
        
        # Score si tous les termes du mot-clé sont dans le titre
        all_terms_in_title = all(term in title_terms for term in self.keyword_terms)
        
        # Score si au moins un terme est présent
        any_term_in_title = any(term in title_terms for term in self.keyword_terms)
        
        if exact_match:
            return 1.0
        elif all_terms_in_title:
            return 0.8
        elif any_term_in_title:
            return 0.5
        else:
            return 0.0
    
    def _calculate_tf_idf_score(self, article: Dict, all_articles: List[Dict]) -> float:
        """
        Calcule un score TF-IDF simplifié
        
        Args:
            article: Article à scorer
            all_articles: Tous les articles pour calculer l'IDF
            
        Returns:
            Score TF-IDF normalisé (0-1)
        """
        # Texte de l'article
        article_text = f"{article['title']} {article['summary']}".lower()
        article_terms = self._extract_terms(article_text)
        
        if not article_terms:
            return 0.0
        
        # Fréquence des termes (TF)
        term_freq = Counter(article_terms)
        
        # Calcul du score pour les termes du mot-clé
        score = 0.0
        for keyword_term in self.keyword_terms:
            if keyword_term in term_freq:
                # TF : fréquence du terme dans l'article
                tf = term_freq[keyword_term] / len(article_terms)
                
                # IDF : inverse de la fréquence dans tous les articles
                doc_count = sum(
                    1 for art in all_articles 
                    if keyword_term in self._extract_terms(
                        f"{art['title']} {art['summary']}".lower()
                    )
                )
                idf = math.log(len(all_articles) / max(doc_count, 1))
                
                score += tf * idf
        
        # Normalisation
        return min(score / len(self.keyword_terms), 1.0)
    
    def _calculate_recency_score(self, published_date: str, newest_date: str) -> float:
        """
        Calcule un score basé sur la récence de l'article
        
        Args:
            published_date: Date de publication de l'article (YYYY-MM-DD)
            newest_date: Date du plus récent article
            
        Returns:
            Score de récence (0-1, 1 = plus récent)
        """
        try:
            from datetime import datetime
            
            article_date = datetime.strptime(published_date, '%Y-%m-%d')
            newest = datetime.strptime(newest_date, '%Y-%m-%d')
            
            # Différence en jours
            days_diff = (newest - article_date).days
            
            # Score décroissant sur 365 jours (articles de plus d'un an = score faible)
            score = max(0, 1 - (days_diff / 365))
            
            return score
            
        except Exception:
            return 0.5  # Score neutre si erreur
    
    def calculate_relevance_score(
        self, 
        article: Dict, 
        all_articles: List[Dict],
        newest_date: str
    ) -> float:
        """
        Calcule le score de pertinence global d'un article
        
        Args:
            article: Article à scorer
            all_articles: Tous les articles pour le contexte
            newest_date: Date du plus récent article
            
        Returns:
            Score de pertinence final (0-100)
        """
        # Poids des différents critères
        WEIGHTS = {
            'title_match': 0.35,      # 35% - Présence dans le titre
            'keyword_freq': 0.25,     # 25% - Fréquence des mots-clés
            'tf_idf': 0.25,           # 25% - Pertinence TF-IDF
            'recency': 0.15           # 15% - Récence
        }
        
        # Calcul des scores individuels
        text = f"{article['title']} {article['summary']}"
        
        title_score = self._calculate_title_match_score(article['title'])
        freq_score = self._calculate_keyword_frequency_score(text)
        tfidf_score = self._calculate_tf_idf_score(article, all_articles)
        recency_score = self._calculate_recency_score(article['published'], newest_date)
        
        # Score pondéré final
        final_score = (
            title_score * WEIGHTS['title_match'] +
            freq_score * WEIGHTS['keyword_freq'] +
            tfidf_score * WEIGHTS['tf_idf'] +
            recency_score * WEIGHTS['recency']
        )
        
        # Conversion en score sur 100
        return round(final_score * 100, 2)
    
    def rank_articles(self, articles: List[Dict], top_n: int = 10) -> List[Dict]:
        """
        Classe les articles par pertinence et retourne les N meilleurs
        
        Args:
            articles: Liste des articles à classer
            top_n: Nombre d'articles à retourner
            
        Returns:
            Liste des N articles les plus pertinents avec leur score
        """
        if not articles:
            return []
        
        # Date du plus récent article
        newest_date = max(article['published'] for article in articles)
        
        # Calcul des scores pour tous les articles
        scored_articles = []
        for article in articles:
            score = self.calculate_relevance_score(article, articles, newest_date)
            article_with_score = article.copy()
            article_with_score['relevance_score'] = score
            scored_articles.append(article_with_score)
        
        # Tri par score décroissant
        scored_articles.sort(key=lambda x: x['relevance_score'], reverse=True)
        
        # Retour des N meilleurs
        return scored_articles[:top_n]
    
    def explain_score(self, article: Dict, all_articles: List[Dict], newest_date: str) -> Dict:
        """
        Explique le score de pertinence d'un article (debug)
        
        Args:
            article: Article à analyser
            all_articles: Tous les articles
            newest_date: Date du plus récent
            
        Returns:
            Détail des scores
        """
        text = f"{article['title']} {article['summary']}"
        
        return {
            'title': article['title'][:60] + '...',
            'title_match_score': self._calculate_title_match_score(article['title']),
            'keyword_freq_score': self._calculate_keyword_frequency_score(text),
            'tf_idf_score': self._calculate_tf_idf_score(article, all_articles),
            'recency_score': self._calculate_recency_score(article['published'], newest_date),
            'final_score': self.calculate_relevance_score(article, all_articles, newest_date)
        }

