"""
Application Streamlit pour la veille scientifique automatisée
Style: SaaS Premium (Linear / Perplexity inspired)
Version: 2.0 - Enhanced UX
"""
import streamlit as st
import os
from dotenv import load_dotenv
import requests
import time

# Chargement des variables d'environnement
load_dotenv()

# Configuration de la page
st.set_page_config(
    page_title="B.I.S.T - Be Informed Science Trends",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded"
)

# =============================================================================
# STYLE CSS PREMIUM - SaaS Modern Design v2.0
# =============================================================================
st.markdown("""
<style>
/* ===== IMPORTS & VARIABLES ===== */
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');

:root {
    --bg-primary: #0E1117;
    --bg-secondary: #161b22;
    --bg-tertiary: #1c2128;
    --bg-card: rgba(22, 27, 34, 0.8);
    --text-primary: #e6edf3;
    --text-secondary: #8b949e;
    --text-muted: #6e7681;
    --border-color: rgba(240, 246, 252, 0.1);
    --gradient-start: #00d4ff;
    --gradient-end: #7000ff;
    --gradient: linear-gradient(135deg, #00d4ff 0%, #7000ff 100%);
    --glow-cyan: rgba(0, 212, 255, 0.4);
    --glow-violet: rgba(112, 0, 255, 0.4);
}

/* ===== GLOBAL STYLES ===== */
.stApp {
    background-color: var(--bg-primary) !important;
}

html, body, [class*="css"] {
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif !important;
}

/* Hide Streamlit branding & menu */
#MainMenu {visibility: hidden;}
footer {visibility: hidden;}
header {visibility: hidden;}
.stDeployButton {display: none;}

/* ===== HEADER STYLES ===== */
.header-section {
    text-align: center;
    padding: 3rem 2rem 2rem 2rem;
    margin-bottom: 1rem;
}

.main-title {
    font-family: 'Inter', sans-serif;
    font-size: 4.5rem;
    font-weight: 700;
    background: linear-gradient(135deg, #00d4ff 0%, #7000ff 100%);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    background-clip: text;
    text-align: center;
    margin-bottom: 0.3rem;
    letter-spacing: -2px;
    filter: drop-shadow(0 0 30px rgba(0, 212, 255, 0.3));
    animation: titleGlow 3s ease-in-out infinite alternate;
}

@keyframes titleGlow {
    from {
        filter: drop-shadow(0 0 20px rgba(0, 212, 255, 0.3));
    }
    to {
        filter: drop-shadow(0 0 40px rgba(112, 0, 255, 0.4));
    }
}

.subtitle {
    font-family: 'Inter', sans-serif;
    font-size: 1.1rem;
    color: var(--text-secondary);
    text-align: center;
    font-weight: 400;
    letter-spacing: 3px;
    text-transform: uppercase;
}

/* ===== SEARCH BOX STYLES ===== */
.stTextInput > div > div > input {
    background-color: var(--bg-secondary) !important;
    border: 1px solid var(--border-color) !important;
    border-radius: 20px !important;
    color: var(--text-primary) !important;
    padding: 1rem 1.5rem !important;
    font-size: 1rem !important;
    transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1) !important;
}

.stTextInput > div > div > input:focus {
    border: 1px solid #00d4ff !important;
    box-shadow: 0 0 0 3px rgba(0, 212, 255, 0.15),
                0 0 15px rgba(0, 212, 255, 0.2) !important;
}

.stTextInput > div > div > input::placeholder {
    color: var(--text-muted) !important;
}

/* ===== BUTTON STYLES - ENHANCED ===== */
.stFormSubmitButton > button {
    background: linear-gradient(135deg, #00d4ff 0%, #7000ff 100%) !important;
    color: #FFFFFF !important;
    -webkit-text-fill-color: #FFFFFF !important;
    border: none !important;
    border-radius: 20px !important;
    padding: 0.9rem 2.5rem !important;
    font-weight: 700 !important;
    font-size: 1.1rem !important;
    letter-spacing: 0.5px !important;
    text-shadow: 0 2px 4px rgba(0, 0, 0, 0.5) !important;
    transition: all 0.2s ease-in-out !important;
    box-shadow: 0 4px 15px rgba(0, 212, 255, 0.3), 0 2px 8px rgba(112, 0, 255, 0.2) !important;
    position: relative;
    overflow: hidden;
}

.stFormSubmitButton > button span,
.stFormSubmitButton > button p,
.stFormSubmitButton > button div {
    color: #FFFFFF !important;
    -webkit-text-fill-color: #FFFFFF !important;
    font-size: 1.1rem !important;
}

.stFormSubmitButton > button::before {
    content: '';
    position: absolute;
    top: 0;
    left: -100%;
    width: 100%;
    height: 100%;
    background: linear-gradient(90deg, transparent, rgba(255,255,255,0.2), transparent);
    transition: left 0.5s ease;
}

.stFormSubmitButton > button:hover {
    transform: scale(1.03) translateY(-3px) !important;
    box-shadow: 0 8px 30px rgba(0, 212, 255, 0.5), 0 4px 15px rgba(112, 0, 255, 0.4) !important;
}

.stFormSubmitButton > button:hover::before {
    left: 100%;
}

.stFormSubmitButton > button:active {
    transform: scale(0.98) translateY(0) !important;
    box-shadow: 0 2px 10px rgba(0, 212, 255, 0.3) !important;
}

.stDownloadButton > button {
    background: linear-gradient(135deg, #00d4ff 0%, #7000ff 100%) !important;
    color: #FFFFFF !important;
    -webkit-text-fill-color: #FFFFFF !important;
    border: none !important;
    border-radius: 16px !important;
    font-weight: 700 !important;
    font-size: 1.1rem !important;
    text-shadow: 0 2px 4px rgba(0, 0, 0, 0.5) !important;
    transition: all 0.2s ease-in-out !important;
    box-shadow: 0 4px 15px rgba(0, 212, 255, 0.3) !important;
}

.stDownloadButton > button span,
.stDownloadButton > button p,
.stDownloadButton > button div {
    color: #FFFFFF !important;
    -webkit-text-fill-color: #FFFFFF !important;
}

.stDownloadButton > button:hover {
    transform: scale(1.03) translateY(-2px) !important;
    box-shadow: 0 8px 25px rgba(0, 212, 255, 0.4), 0 4px 15px rgba(112, 0, 255, 0.3) !important;
}

/* ===== SIDEBAR STYLES - REFINED ===== */
[data-testid="stSidebar"] {
    background-color: var(--bg-primary) !important;
    border-right: 1px solid var(--border-color) !important;
    padding: 1rem !important;
}

[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] {
    color: var(--text-secondary) !important;
}

.sidebar-card {
    background-color: var(--bg-secondary);
    border: 1px solid var(--border-color);
    border-radius: 12px;
    padding: 1.6rem 1.4rem;
    margin-bottom: 1.2rem;
}

.sidebar-title {
    font-family: 'Inter', sans-serif;
    font-size: 0.8rem;
    font-weight: 600;
    color: var(--text-muted);
    text-transform: uppercase;
    letter-spacing: 1px;
    margin-bottom: 1rem;
    padding-left: 0.3rem;
    display: flex;
    align-items: center;
    gap: 10px;
    transition: color 0.3s ease;
}

.sidebar-title:hover {
    color: var(--text-secondary);
}

.sidebar-icon {
    width: 16px;
    height: 16px;
    opacity: 0.7;
}

.sidebar-text {
    font-size: 0.9rem;
    color: var(--text-secondary);
    line-height: 1.7;
    padding-left: 0.3rem;
}

.sidebar-feature {
    display: flex;
    align-items: flex-start;
    gap: 12px;
    margin-bottom: 0.8rem;
    padding: 0.6rem 0.8rem;
    border-radius: 8px;
    transition: all 0.25s cubic-bezier(0.4, 0, 0.2, 1);
}

.sidebar-feature:hover {
    background-color: var(--bg-tertiary);
    transform: translateX(4px);
}

.feature-icon {
    width: 24px;
    height: 24px;
    min-width: 24px;
    background: var(--gradient);
    border-radius: 6px;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 11px;
    box-shadow: 0 2px 8px rgba(0, 212, 255, 0.2);
}

.feature-text {
    font-size: 0.85rem;
    color: var(--text-secondary);
    line-height: 1.4;
}

.feature-text strong {
    color: var(--text-primary);
    font-weight: 600;
}

/* Slider styling */
.stSlider {
    padding: 0.5rem 0 !important;
}

.stSlider > div > div > div > div {
    background: var(--gradient) !important;
}

.stSlider [data-baseweb="slider"] {
    margin-top: 0.5rem;
}

.slider-value-display {
    background: var(--gradient);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    background-clip: text;
    font-weight: 700;
    font-size: 1.5rem;
    text-align: center;
    margin-bottom: 0.5rem;
}

/* ===== WELCOME BOX ===== */
.welcome-container {
    max-width: 700px;
    margin: 2rem auto;
    text-align: center;
    padding: 3rem;
    background: linear-gradient(180deg, var(--bg-secondary) 0%, var(--bg-primary) 100%);
    border: 1px solid var(--border-color);
    border-radius: 24px;
    position: relative;
    overflow: hidden;
}

.welcome-container::before {
    content: '';
    position: absolute;
    top: 0;
    left: 50%;
    transform: translateX(-50%);
    width: 200px;
    height: 2px;
    background: var(--gradient);
    box-shadow: 0 0 20px rgba(0, 212, 255, 0.5);
}

.welcome-title {
    font-family: 'Inter', sans-serif;
    font-size: 1.5rem;
    font-weight: 600;
    color: var(--text-primary);
    margin-bottom: 1rem;
    letter-spacing: -0.5px;
}

.welcome-text {
    font-size: 1rem;
    color: var(--text-secondary);
    line-height: 1.8;
    margin-bottom: 0.5rem;
}

.welcome-highlight {
    background: var(--gradient);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    background-clip: text;
    font-weight: 600;
}

/* ===== SUGGESTION PILLS - ENHANCED ===== */
.pills-container {
    margin-top: 2rem;
    padding-top: 1.5rem;
    border-top: 1px solid var(--border-color);
}

.pills-title {
    font-size: 0.75rem;
    color: var(--text-muted);
    text-transform: uppercase;
    letter-spacing: 2px;
    margin-bottom: 1rem;
}

.pill {
    display: inline-block;
    background: rgba(0, 212, 255, 0.08);
    color: var(--text-secondary);
    padding: 0.6rem 1.2rem;
    border-radius: 50px;
    margin: 0.3rem;
    font-size: 0.85rem;
    font-weight: 500;
    border: 1px solid rgba(0, 212, 255, 0.2);
    transition: all 0.3s ease;
    cursor: default;
}

.pill:hover {
    background: rgba(0, 212, 255, 0.2);
    border-color: rgba(0, 212, 255, 0.6);
    color: #ffffff;
    transform: scale(1.05) translateY(-3px);
    box-shadow: 0 8px 25px rgba(0, 212, 255, 0.25),
                0 0 20px rgba(0, 212, 255, 0.15),
                inset 0 0 15px rgba(0, 212, 255, 0.1);
}

/* ===== PULSAR LOADING EFFECT ===== */
@keyframes pulse {
    0%, 100% {
        transform: scale(1);
        opacity: 1;
        box-shadow: 0 0 0 0 rgba(0, 212, 255, 0.7);
    }
    50% {
        transform: scale(1.1);
        opacity: 0.8;
        box-shadow: 0 0 20px 10px rgba(0, 212, 255, 0.3);
    }
}

@keyframes ripple {
    0% {
        transform: scale(1);
        opacity: 0.6;
    }
    100% {
        transform: scale(2.5);
        opacity: 0;
    }
}

.pulsar-container {
    display: flex;
    align-items: center;
    justify-content: center;
    gap: 1rem;
    margin: 1.5rem 0;
}

.pulsar {
    position: relative;
    width: 20px;
    height: 20px;
}

.pulsar-core {
    position: absolute;
    top: 50%;
    left: 50%;
    transform: translate(-50%, -50%);
    width: 12px;
    height: 12px;
    background: linear-gradient(135deg, #00d4ff 0%, #7000ff 100%);
    border-radius: 50%;
    animation: pulse 1.5s ease-in-out infinite;
}

.pulsar-ring {
    position: absolute;
    top: 50%;
    left: 50%;
    transform: translate(-50%, -50%);
    width: 12px;
    height: 12px;
    border: 2px solid rgba(0, 212, 255, 0.5);
    border-radius: 50%;
    animation: ripple 1.5s ease-out infinite;
}

.pulsar-ring:nth-child(2) {
    animation-delay: 0.5s;
}

.pulsar-ring:nth-child(3) {
    animation-delay: 1s;
}

.loading-status {
    font-size: 1rem;
    color: var(--text-primary);
    font-weight: 500;
}

/* ===== RESULTS STYLES ===== */
.result-card {
    background-color: var(--bg-secondary);
    border: 1px solid var(--border-color);
    border-radius: 16px;
    padding: 1.5rem;
    margin: 1rem 0;
}

.success-box {
    background: linear-gradient(135deg, rgba(0, 212, 255, 0.1) 0%, rgba(112, 0, 255, 0.1) 100%);
    border: 1px solid rgba(0, 212, 255, 0.2);
    padding: 1.5rem;
    border-radius: 16px;
    margin: 1rem 0;
    color: var(--text-primary);
}

.warning-box {
    background: rgba(251, 140, 0, 0.1);
    border: 1px solid rgba(251, 140, 0, 0.3);
    padding: 1.5rem;
    border-radius: 16px;
    margin: 1rem 0;
    color: var(--text-primary);
}

/* ===== METRICS ===== */
[data-testid="stMetricValue"] {
    background: var(--gradient);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    background-clip: text;
    font-weight: 700 !important;
}

[data-testid="stMetricLabel"] {
    color: var(--text-secondary) !important;
}

/* ===== EXPANDER ===== */
.streamlit-expanderHeader {
    background-color: var(--bg-secondary) !important;
    border-radius: 12px !important;
    border: 1px solid var(--border-color) !important;
    color: var(--text-primary) !important;
}

/* ===== PROGRESS BAR ===== */
.stProgress > div > div > div > div {
    background: var(--gradient) !important;
}

/* ===== DIVIDER ===== */
hr {
    border-color: var(--border-color) !important;
    margin: 2rem 0 !important;
}

/* ===== SPACING ===== */
.block-container {
    padding: 2rem 3rem 4rem 3rem !important;
    max-width: 1200px !important;
}

/* ===== FORM STYLING ===== */
[data-testid="stForm"] {
    background-color: transparent !important;
    border: none !important;
    padding: 0 !important;
}

/* ===== TEXT COLORS ===== */
h1, h2, h3, h4, h5, h6 {
    color: var(--text-primary) !important;
}

p, span, label {
    color: var(--text-secondary) !important;
}

/* ===== SUCCESS/ERROR/WARNING/INFO ===== */
.stSuccess {
    background: rgba(0, 212, 255, 0.1) !important;
    border: 1px solid rgba(0, 212, 255, 0.3) !important;
    color: var(--text-primary) !important;
    border-radius: 12px !important;
}

.stError {
    background: rgba(255, 82, 82, 0.1) !important;
    border: 1px solid rgba(255, 82, 82, 0.3) !important;
    border-radius: 12px !important;
}

.stWarning {
    background: rgba(251, 140, 0, 0.1) !important;
    border: 1px solid rgba(251, 140, 0, 0.3) !important;
    border-radius: 12px !important;
}

.stInfo {
    background: rgba(0, 212, 255, 0.1) !important;
    border: 1px solid rgba(0, 212, 255, 0.3) !important;
    border-radius: 12px !important;
}

/* ===== FOOTER ===== */
.app-footer {
    margin-top: 4rem;
    padding-top: 2rem;
    border-top: 1px solid var(--border-color);
    text-align: center;
}

.footer-text {
    font-size: 0.8rem;
    color: var(--text-muted);
    letter-spacing: 0.5px;
}

.footer-sources {
    display: inline-flex;
    align-items: center;
    gap: 8px;
    margin-top: 0.5rem;
}

.footer-badge {
    display: inline-block;
    background: var(--bg-secondary);
    border: 1px solid var(--border-color);
    padding: 0.3rem 0.8rem;
    border-radius: 20px;
    font-size: 0.7rem;
    color: var(--text-muted);
    transition: all 0.2s ease;
}

.footer-badge:hover {
    border-color: rgba(0, 212, 255, 0.3);
    color: var(--text-secondary);
}

</style>
""", unsafe_allow_html=True)


def init_session_state():
    """Initialise les variables de session"""
    if 'results' not in st.session_state:
        st.session_state.results = None
    if 'processing' not in st.session_state:
        st.session_state.processing = False
    if 'keyword_history' not in st.session_state:
        st.session_state.keyword_history = []


def display_header():
    """Affiche l'en-tête premium de l'application"""
    st.markdown('''
        <div class="header-section">
            <h1 class="main-title">B.I.S.T</h1>
            <p class="subtitle">Be Informed · Science Trends</p>
        </div>
    ''', unsafe_allow_html=True)


def display_sidebar():
    """Affiche la barre latérale épurée avec style premium"""
    with st.sidebar:
        # Section À propos
        st.markdown('''
            <div class="sidebar-card">
                <div class="sidebar-title">
                    <svg class="sidebar-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                        <circle cx="12" cy="12" r="10"></circle>
                        <line x1="12" y1="16" x2="12" y2="12"></line>
                        <line x1="12" y1="8" x2="12.01" y2="8"></line>
                    </svg>
                    À propos
                </div>
                <p class="sidebar-text">
                    <strong style="color: #e6edf3;">B.I.S.T</strong> est votre assistant intelligent
                    pour la veille scientifique. Découvrez, analysez et synthétisez
                    les dernières publications académiques en quelques secondes.
                </p>
            </div>
        ''', unsafe_allow_html=True)

        # Section Fonctionnalités
        st.markdown('''
            <div class="sidebar-card">
                <div class="sidebar-title">
                    <svg class="sidebar-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                        <polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2"></polygon>
                    </svg>
                    Fonctionnalités
                </div>
                <div class="sidebar-feature">
                    <div class="feature-icon">🔍</div>
                    <span class="feature-text"><strong>Recherche</strong> — Articles pertinents sur arXiv</span>
                </div>
                <div class="sidebar-feature">
                    <div class="feature-icon">⚡</div>
                    <span class="feature-text"><strong>Synthèse IA</strong> — Résumés intelligents</span>
                </div>
                <div class="sidebar-feature">
                    <div class="feature-icon">📊</div>
                    <span class="feature-text"><strong>Analyse</strong> — Vue d'ensemble des tendances</span>
                </div>
                <div class="sidebar-feature">
                    <div class="feature-icon">📄</div>
                    <span class="feature-text"><strong>Export</strong> — Rapport PDF complet</span>
                </div>
            </div>
        ''', unsafe_allow_html=True)

        st.markdown("<br>", unsafe_allow_html=True)

        # Paramètres avec affichage dynamique de la valeur
        st.markdown('''
            <div class="sidebar-title">
                <svg class="sidebar-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                    <circle cx="12" cy="12" r="3"></circle>
                    <path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 0 1 0 2.83 2 2 0 0 1-2.83 0l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 0 1-2 2 2 2 0 0 1-2-2v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 0 1-2.83 0 2 2 0 0 1 0-2.83l.06-.06a1.65 1.65 0 0 0 .33-1.82 1.65 1.65 0 0 0-1.51-1H3a2 2 0 0 1-2-2 2 2 0 0 1 2-2h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 0 1 0-2.83 2 2 0 0 1 2.83 0l.06.06a1.65 1.65 0 0 0 1.82.33H9a1.65 1.65 0 0 0 1-1.51V3a2 2 0 0 1 2-2 2 2 0 0 1 2 2v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 0 1 2.83 0 2 2 0 0 1 0 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82V9a1.65 1.65 0 0 0 1.51 1H21a2 2 0 0 1 2 2 2 2 0 0 1-2 2h-.09a1.65 1.65 0 0 0-1.51 1z"></path>
                </svg>
                Paramètres
            </div>
        ''', unsafe_allow_html=True)

        max_articles = st.slider(
            "Nombre d'articles à analyser",
            min_value=3,
            max_value=20,
            value=10,
            help="Nombre maximum d'articles à récupérer et analyser"
        )

        # Affichage dynamique de la valeur
        st.markdown(f'''
            <div class="slider-value-display">{max_articles} articles</div>
        ''', unsafe_allow_html=True)

        st.session_state.max_articles = max_articles

        # Historique
        if st.session_state.keyword_history:
            st.markdown("<br>", unsafe_allow_html=True)
            st.markdown('''
                <div class="sidebar-title">
                    <svg class="sidebar-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                        <circle cx="12" cy="12" r="10"></circle>
                        <polyline points="12 6 12 12 16 14"></polyline>
                    </svg>
                    Historique
                </div>
            ''', unsafe_allow_html=True)
            for keyword in st.session_state.keyword_history[-5:]:
                st.markdown(f'''
                    <div style="padding: 0.5rem 1rem; margin: 0.3rem 0; background: var(--bg-tertiary);
                                border-radius: 8px; font-size: 0.85rem; color: var(--text-secondary);
                                border-left: 2px solid var(--gradient-start);">
                        {keyword}
                    </div>
                ''', unsafe_allow_html=True)



def process_search(keyword: str, max_articles: int):
    """Traite la recherche de veille scientifique via l'API Backend"""
    try:
        backend_url = os.getenv('BACKEND_API_URL', 'http://backend:8000')

        response = requests.post(
            f"{backend_url}/api/search",
            json={
                "keyword": keyword,
                "max_articles": max_articles
            },
            timeout=300
        )

        if response.status_code == 200:
            results = response.json()
            st.session_state.results = results
            if keyword not in st.session_state.keyword_history:
                st.session_state.keyword_history.append(keyword)
            return results
        else:
            error_detail = response.json().get('detail', 'Erreur inconnue')
            st.error(f"Erreur API ({response.status_code}): {error_detail}")
            return None

    except requests.exceptions.Timeout:
        st.error("Timeout : La requête a pris trop de temps (> 5 minutes)")
        return None
    except requests.exceptions.ConnectionError:
        st.error("Erreur de connexion : Impossible de joindre le backend")
        st.info("Vérifiez que le backend est démarré (docker-compose)")
        return None
    except Exception as e:
        st.error(f"Erreur lors du traitement : {str(e)}")
        return None


def display_results(results: dict):
    """Affiche les résultats avec le style premium"""
    if not results or not results.get('success'):
        st.markdown(
            '<div class="warning-box">Aucun article trouvé pour ce mot-clé. Essayez un autre terme.</div>',
            unsafe_allow_html=True
        )
        return

    # Résumé rapide
    st.markdown("### ⚡ Résumé Rapide")
    st.markdown(
        f'<div class="success-box">{results["quick_summary"]}</div>',
        unsafe_allow_html=True
    )

    # Statistiques
    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("Articles trouvés", results['articles_count'])
    with col2:
        st.metric("Articles analysés", len(results.get('article_summaries', [])))
    with col3:
        if results.get('pdf_path'):
            st.metric("Rapport PDF", "Prêt")
        else:
            st.metric("Rapport PDF", "Erreur")

    # Bouton de téléchargement
    if results.get('pdf_path') and os.path.exists(results['pdf_path']):
        st.markdown("---")
        st.markdown("### 📄 Télécharger le Rapport")

        with open(results['pdf_path'], 'rb') as pdf_file:
            pdf_bytes = pdf_file.read()
            st.download_button(
                label="Télécharger le rapport PDF",
                data=pdf_bytes,
                file_name=os.path.basename(results['pdf_path']),
                mime="application/pdf",
                use_container_width=True
            )

    # Synthèse détaillée
    with st.expander("📊 Synthèse globale détaillée"):
        st.markdown(results.get('global_synthesis', 'Non disponible'))

    # Liste des articles
    with st.expander("📚 Liste des articles"):
        for idx, article in enumerate(results.get('article_summaries', []), 1):
            st.markdown(f"**{idx}. {article['title']}**")
            st.markdown(f"*{', '.join(article['authors'][:3])}{'...' if len(article['authors']) > 3 else ''}*")
            st.markdown(f"*{article['published']}*")
            st.markdown(f"[Voir sur arXiv]({article['pdf_url']})")
            st.markdown("---")


def display_footer():
    """Affiche le footer avec les sources de données"""
    st.markdown('''
        <div class="app-footer">
            <p class="footer-text">Données sourcées via des bases académiques de référence</p>
            <div class="footer-sources">
                <span class="footer-badge">arXiv</span>
                <span class="footer-badge">Semantic Scholar</span>
                <span class="footer-badge">PubMed</span>
            </div>
        </div>
    ''', unsafe_allow_html=True)


def display_nav_header():
    """Header de navigation : Home | Dashboard | Feedback."""

    st.markdown("""
    <style>
    /* ═══ Sidebar : toujours visible, bouton de réduction masqué ═══ */
    section[data-testid="stSidebar"] {
        min-width: 250px !important;
        max-width: 280px !important;
        transform: translateX(0) !important;
        visibility: visible !important;
    }
    /* Cache le bouton ">" de réduction dans la sidebar */
    [data-testid="stSidebarCollapseButton"] {
        display: none !important;
    }
    /* Cache le bouton "<" de réouverture flottant */
    [data-testid="collapsedControl"] {
        display: none !important;
    }

    /* ═══ Header de navigation ═══ */
    .nav-header {
        display: flex;
        align-items: center;
        justify-content: space-between;
        padding: 0.6rem 1.5rem;
        background: rgba(15,15,25,0.95);
        border-bottom: 1px solid rgba(99,102,241,0.25);
        backdrop-filter: blur(12px);
        margin-bottom: 1.2rem;
        border-radius: 12px;
    }
    .nav-logo {
        font-size: 1.15rem;
        font-weight: 700;
        background: linear-gradient(90deg,#6366f1,#a78bfa);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        letter-spacing: 2px;
    }
    .nav-subtitle { color:#64748b; font-size:0.7rem; letter-spacing:3px; }
    </style>
    <div class="nav-header">
        <div>
            <div class="nav-logo">B.I.S.T</div>
            <div class="nav-subtitle">BE INFORMED · SCIENCE TRENDS</div>
        </div>
        <div></div>
    </div>
    """, unsafe_allow_html=True)

    # 3 boutons homogènes alignés à droite
    _, col_home, col_dash, col_feedback = st.columns([4, 1, 1, 1])
    with col_home:
        if st.button("Home", key="nav_home", use_container_width=True):
            st.session_state["page"] = "home"
            st.rerun()
    with col_dash:
        if st.button("Dashboard", key="nav_dashboard", use_container_width=True):
            st.session_state["page"] = "dashboard"
            st.rerun()
    with col_feedback:
        if st.button("Feedback", key="nav_feedback", use_container_width=True):
            st.session_state["show_feedback"] = True
            st.rerun()


def show_dashboard():
    """Page Dashboard — Tendances Scientifiques (Semantic Scholar)."""
    BACKEND_URL = os.getenv("BACKEND_URL", "http://backend:8000")

    st.markdown("## Dashboard — Tendances Scientifiques")
    st.markdown(
        "*Source : [Semantic Scholar](https://www.semanticscholar.org/) "
        "— synchronisation automatique planifiée*"
    )

    st.divider()

    # ── Chargement des données ─────────────────────────────────────────────────
    try:
        stats_resp  = requests.get(f"{BACKEND_URL}/api/dashboard/stats",       timeout=10)
        top_resp    = requests.get(f"{BACKEND_URL}/api/dashboard/top-cited?limit=15", timeout=10)
        latest_resp = requests.get(f"{BACKEND_URL}/api/dashboard/latest?limit=15",   timeout=10)

        stats_data  = stats_resp.json()  if stats_resp.status_code  == 200 else {}
        top_papers  = top_resp.json().get("papers",  []) if top_resp.status_code  == 200 else []
        last_papers = latest_resp.json().get("papers",[]) if latest_resp.status_code == 200 else []
    except Exception as e:
        st.warning(f"Impossible de charger les données ({e}).")
        return

    stats  = stats_data.get("stats", {})
    fields = stats_data.get("fields", [])

    if stats.get("total_papers", 0) == 0:
        st.info("Aucune donnée disponible. La synchronisation automatique alimentera ce tableau de bord.")
        return

    # ── KPIs ───────────────────────────────────────────────────────────────────
    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("Articles indexés",  stats.get("total_papers", 0))
    c2.metric("Citations moyennes", stats.get("avg_citations", 0))
    c3.metric("Max citations",      f"{stats.get('max_citations', 0):,}")
    c4.metric("Total citations",    f"{stats.get('total_citations', 0):,}")
    c5.metric("Derniere sync",      stats.get("last_sync", "—")[:16])

    st.divider()

    # ── Tableau Top Cités + Graphique Domaines ─────────────────────────────────
    col_left, col_right = st.columns([3, 2])

    with col_left:
        st.markdown("### Top 15 — Articles les plus cités")
        if top_papers:
            for i, p in enumerate(top_papers, 1):
                with st.container():
                    title_link = (
                        f"[{p['title'][:80]}...]({p['pdf_url']})"
                        if p.get("pdf_url") else p["title"][:80]
                    )
                    st.markdown(
                        f"**{i}.** {title_link}  \n"
                        f"<span style='color:#64748b;font-size:0.82rem'>"
                        f"{(p.get('authors') or 'N/A')[:55]} &nbsp;|&nbsp; "
                        f"{p.get('publication_date') or p.get('year','?')} &nbsp;|&nbsp; "
                        f"{p.get('fields_of_study') or '—'}"
                        f"</span>",
                        unsafe_allow_html=True
                    )
                    col_cit, col_inf, _ = st.columns([1, 1, 3])
                    col_cit.metric("Citations",  f"{p.get('citation_count', 0):,}")
                    col_inf.metric("Influentes", f"{p.get('influential_citation_count', 0):,}")
                    st.markdown("---")
        else:
            st.info("Aucun article disponible.")

    with col_right:
        st.markdown("### Distribution par domaine")
        if fields:
            field_data = {f["field"]: f["count"] for f in fields[:12]}
            st.bar_chart(field_data, use_container_width=True, height=320)
        else:
            st.info("Aucune donnée de domaine disponible.")

        st.divider()

        st.markdown("### Derniers articles publiés")
        if last_papers:
            for p in last_papers[:8]:
                title_display = p["title"][:65] + "..." if len(p["title"]) > 65 else p["title"]
                link = f"[{title_display}]({p['pdf_url']})" if p.get("pdf_url") else title_display
                st.markdown(
                    f"**{link}**  \n"
                    f"<span style='color:#64748b;font-size:0.8rem'>"
                    f"{p.get('publication_date') or p.get('year','?')} &nbsp;·&nbsp; "
                    f"{p.get('citation_count', 0)} citations"
                    f"</span>",
                    unsafe_allow_html=True
                )
                st.markdown("---")
        else:
            st.info("Aucun article recent disponible.")




def main():
    """Fonction principale — routage entre Home et Dashboard."""
    init_session_state()

    # ── Sidebar (toutes les pages) ─────────────────────────────────────────────
    display_sidebar()

    # ── Navigation header ──────────────────────────────────────────────────────
    display_nav_header()

    # ── Toast de feedback ──────────────────────────────────────────────────────
    if st.session_state.get("feedback_just_sent", False):
        st.session_state["feedback_just_sent"] = False
        st.toast(
            "Feedback enregistre ! Merci pour votre retour, il nous aide a ameliorer B.I.S.T.",
            icon="📬"
        )

    # ── Routing ────────────────────────────────────────────────────────────────
    page = st.session_state.get("page", "home")

    if page == "dashboard":
        show_dashboard()
        return  # Ne pas afficher le contenu Home sur le dashboard

    # ── Page Home ─────────────────────────────────────────────────────────────

    # Formulaire de recherche
    with st.form(key='search_form'):
        keyword = st.text_input(
            "Rechercher des articles scientifiques",
            placeholder="Ex: machine learning, quantum computing, neural networks...",
            help="Entrez un mot-clé ou une expression pour lancer la recherche"
        )

        col1, col2, col3 = st.columns([1, 2, 1])
        with col2:
            submit_button = st.form_submit_button(
                label="Lancer la recherche",
                use_container_width=True
            )

    # Traitement
    if submit_button:
        if not keyword or keyword.strip() == "":
            st.warning("Veuillez entrer un mot-clé de recherche")
        else:
            api_key = os.getenv('OPENAI_API_KEY')
            if not api_key:
                st.error("Clé API non configurée. Ajoutez votre clé dans le fichier .env")
                return

            st.markdown("---")

            # Barre de progression avec effet Pulsar
            progress_container = st.container()
            with progress_container:
                progress_bar = st.progress(0)
                pulsar_placeholder = st.empty()

                steps = [
                    ("Recherche d'articles sur arXiv", 20),
                    ("Indexation des documents", 40),
                    ("Analyse avec l'IA", 60),
                    ("Génération de la synthèse", 80),
                    ("Création du rapport PDF", 100)
                ]

                for step_text, progress in steps:
                    pulsar_placeholder.markdown(f'''
                        <div class="pulsar-container">
                            <div class="pulsar">
                                <div class="pulsar-ring"></div>
                                <div class="pulsar-ring"></div>
                                <div class="pulsar-ring"></div>
                                <div class="pulsar-core"></div>
                            </div>
                            <span class="loading-status">{step_text}...</span>
                        </div>
                    ''', unsafe_allow_html=True)
                    progress_bar.progress(progress)
                    time.sleep(0.5)

            # Exécution réelle
            max_articles = st.session_state.get('max_articles', 10)
            results = process_search(keyword.strip(), max_articles)

            # Nettoyage
            progress_bar.empty()
            pulsar_placeholder.empty()

            # Affichage des résultats
            if results:
                st.success("✓ Analyse terminée avec succès")
                st.markdown("---")
                display_results(results)

    elif st.session_state.results:
        st.markdown("---")
        st.markdown("### 📊 Derniers résultats")
        display_results(st.session_state.results)

    else:
        # Message de bienvenue
        examples = [
            "machine learning",
            "quantum computing",
            "climate change",
            "neural networks",
            "renewable energy",
            "biotechnology"
        ]
        pills_html = " ".join([f'<span class="pill">{ex}</span>' for ex in examples])

        st.markdown(f'''
            <div class="welcome-container">
                <h2 class="welcome-title">Commencez votre exploration</h2>
                <p class="welcome-text">
                    Entrez un <span class="welcome-highlight">mot-clé</span> dans le champ ci-dessus
                    pour découvrir les dernières publications scientifiques.
                </p>
                <p class="welcome-text">
                    B.I.S.T analysera automatiquement les articles et vous fournira
                    une synthèse complète avec un rapport téléchargeable.
                </p>
                <div class="pills-container">
                    <div class="pills-title">Suggestions populaires</div>
                    {pills_html}
                </div>
            </div>
        ''', unsafe_allow_html=True)

    # Footer
    display_footer()

    # Dialog feedback (déclenché par le bouton de la navbar)
    if st.session_state.get("show_feedback", False):
        _show_feedback_dialog()


@st.dialog("📝 Votre avis sur B.I.S.T", width="large")
def _show_feedback_dialog():
    """Dialog de feedback utilisateur custom pour la veille scientifique."""

    BACKEND_URL = os.getenv("BACKEND_URL", "http://backend:8000")

    st.markdown("""
    <div style="padding:8px 0 16px 0; color:#94a3b8; font-size:0.92rem; line-height:1.6;">
        Votre retour nous aide à améliorer la qualité de la veille scientifique.
        <br>Tous les champs marqués <span style="color:#f43f5e">★</span> sont obligatoires.
    </div>
    """, unsafe_allow_html=True)

    # --- Email ---
    email = st.text_input(
        "📧 Votre email ★",
        placeholder="prenom.nom@exemple.com",
        key="fb_email"
    )

    # --- Dernier mot-clé recherché (pré-rempli si dispo) ---
    last_keyword = st.session_state.get("last_keyword", "")
    keyword_searched = st.text_input(
        "🔍 Mot-clé que vous avez recherché",
        value=last_keyword,
        placeholder="ex: machine learning, docker...",
        key="fb_keyword"
    )

    st.divider()

    # --- Notes ---
    st.markdown("#### ⭐ Évaluations")

    col1, col2, col3 = st.columns(3)

    with col1:
        overall_rating = st.select_slider(
            "Note globale ★",
            options=[1, 2, 3, 4, 5],
            value=4,
            format_func=lambda x: "⭐" * x,
            key="fb_overall"
        )
        st.caption("Expérience générale")

    with col2:
        relevance_rating = st.select_slider(
            "Pertinence des articles ★",
            options=[1, 2, 3, 4, 5],
            value=4,
            format_func=lambda x: "⭐" * x,
            key="fb_relevance"
        )
        st.caption("Articles bien ciblés ?")

    with col3:
        summary_quality_rating = st.select_slider(
            "Qualité des résumés ★",
            options=[1, 2, 3, 4, 5],
            value=4,
            format_func=lambda x: "⭐" * x,
            key="fb_summary"
        )
        st.caption("Résumés clairs et utiles ?")

    st.divider()

    # --- Recommandation ---
    would_recommend = st.radio(
        "🤝 Recommanderiez-vous B.I.S.T à un collègue ou camarade ? ★",
        options=["✅ Oui, absolument !", "❌ Non, pas pour l'instant"],
        index=0,
        horizontal=True,
        key="fb_recommend"
    )

    # --- Commentaire libre ---
    comment = st.text_area(
        "💬 Commentaire libre",
        placeholder="Partagez vos suggestions, points positifs, axes d'amélioration...",
        height=120,
        key="fb_comment"
    )

    st.divider()

    # --- Boutons ---
    col_cancel, col_submit = st.columns([1, 2])

    with col_cancel:
        if st.button("Annuler", key="fb_cancel", use_container_width=True):
            st.session_state["show_feedback"] = False
            st.rerun()

    with col_submit:
        if st.button("✉️ Envoyer mon feedback", key="fb_submit",
                     type="primary", use_container_width=True):

            # Validation minimale
            if not email or "@" not in email:
                st.error("⚠️ Veuillez entrer un email valide.")
            else:
                payload = {
                    "email": email.strip(),
                    "keyword_searched": keyword_searched.strip(),
                    "overall_rating": int(overall_rating),
                    "relevance_rating": int(relevance_rating),
                    "summary_quality_rating": int(summary_quality_rating),
                    "would_recommend": would_recommend.startswith("✅"),
                    "comment": comment.strip(),
                }
                try:
                    resp = requests.post(
                        f"{BACKEND_URL}/api/feedback",
                        json=payload,
                        timeout=10
                    )
                    if resp.status_code == 200:
                        # ✅ On ferme le dialog ET on signale le succès via session_state
                        # (st.success/balloons dans le dialog sont effacés par st.rerun)
                        st.session_state["show_feedback"] = False
                        st.session_state["feedback_just_sent"] = True
                        st.rerun()
                    else:
                        st.error(f"❌ Erreur serveur ({resp.status_code}) : {resp.text}")
                except Exception as e:
                    st.error(f"❌ Impossible de joindre le serveur : {e}")


if __name__ == "__main__":
    main()
