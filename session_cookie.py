"""
session_cookie.py — « Rester connecté » : un cookie garde un jeton aléatoire dans le navigateur ; au rechargement de la page,
l'application lit ce cookie et reconnecte l'étudiant.

- connexion / inscription : ss._cookie_poser = jeton (créé avec db.create_login_token), puis app.py appelle appliquer()
- déconnexion : on supprime le jeton en base et on met ss._cookie_effacer = True
"""
import streamlit as st
import streamlit.components.v1 as components

NOM = "sb_token"
DUREE = 30 * 24 * 3600  # 30 jours


def lire():
    """Le jeton du cookie envoyé par le navigateur (None s'il n'y en a pas)."""
    try:
        return st.context.cookies.get(NOM)
    except Exception:
        return None


def _executer(js):
    components.html(f"<script>{js}</script>", height=0)


def appliquer():
    """À appeler à la fin de app.py : pose ou efface le cookie si une connexion / déconnexion vient d'avoir lieu."""
    ss = st.session_state
    jeton = ss.pop("_cookie_poser", None)
    if jeton:
        _executer(f"const p=window.parent; const sec=(p.location.protocol==='https:')?';Secure':''; "
                  f"p.document.cookie='{NOM}={jeton};path=/;max-age={DUREE};SameSite=Lax'+sec;")
    if ss.pop("_cookie_effacer", False):
        _executer(f"window.parent.document.cookie='{NOM}=;path=/;max-age=0;SameSite=Lax';")