"""
app.py — Plateforme StudyBuddy (Streamlit).

Lancer :  streamlit run app.py
"""
import streamlit as st

import database as db
from chat_widget import chat_widget
from style import apply_style
from views.courses import page_cours, page_etude
from views.dashboard import page_tableau, sidebar
from views.organize import page_focus, page_moyenne, page_notes, page_planning
from views.progress import page_profil, page_stats
from views.public import navbar, page_accueil, page_connexion, page_inscription
from views.revision import page_flashcards, page_quiz

st.set_page_config(page_title="StudyBuddy", page_icon="🎓", layout="wide")
db.init_db()  # crée le fichier studybuddy.db et les tables s'ils n'existent pas

# Mémoire de la session : qui est connecté, quelle page afficher et dans quelle langue
if "user" not in st.session_state:
    st.session_state.user = None
if "page" not in st.session_state:
    st.session_state.page = "accueil"
if "lang" not in st.session_state:
    st.session_state.lang = "fr"

if st.session_state.user is not None:
    # On recharge l'utilisateur pour avoir les colonnes ajoutées (avatar, objectif, langue…)
    st.session_state.user = db.get_user(st.session_state.user["id"])
    if st.session_state.user is None:
        st.session_state.page = "accueil"
        st.rerun()
    st.session_state.lang = st.session_state.user["langue"]

apply_style()  # après la langue : l'arabe s'affiche de droite à gauche

PAGES_PUBLIQUES = {"connexion": page_connexion, "inscription": page_inscription}
PAGES_ETUDIANT = {
    "tableau": page_tableau, "cours": page_cours, "etude": page_etude,
    "flashcards": page_flashcards, "quiz": page_quiz, "focus": page_focus,
    "planning": page_planning, "notes": page_notes, "moyenne": page_moyenne,
    "stats": page_stats, "profil": page_profil,
}

if st.session_state.user is None:
    navbar()
    PAGES_PUBLIQUES.get(st.session_state.page, page_accueil)()
else:
    sidebar()
    PAGES_ETUDIANT.get(st.session_state.page, page_tableau)()

chat_widget()  # assistant IA : bulle + fenêtre de chat, visible sur toutes les pages
