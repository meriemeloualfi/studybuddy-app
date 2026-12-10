"""
views/public.py — Pages visibles sans être connecté : accueil, inscription, connexion.
"""
import re

import streamlit as st

import database as db
from i18n import LANGUES, lang_switcher, t
from style import logo
from ui import NIVEAUX, go, html


def navbar():
    c1, c2, c3, c4, c5 = st.columns([2.4, 4, 1.5, 1.1, 1.4], vertical_alignment="center")
    with c1:
        if st.session_state.page == "accueil":
            logo()
        elif st.button(t("← Accueil"), type="tertiary"):
            go("accueil")
    with c2:
        html(f'<div class="sb-nav"><span>✨ {t("Fonctionnalités")}</span><span>🧠 {t("Méthodes")}</span>'
             f'<span>💚 {t("100 % gratuit")}</span></div>')
    with c3:
        lang_switcher("lang_public")
    with c4:
        if st.button(t("Connexion"), width="stretch"):
            go("connexion")
    with c5:
        if st.button(t("Commencer"), type="primary", width="stretch"):
            go("inscription")


FEATURES = [
    ("📚", "Bibliothèque de cours", "#1fc48a", "PDF, Word, PowerPoint ou texte : tout est rangé par matière et cherchable."),
    ("✨", "Résumé automatique", "#8a8ff0", "Les phrases essentielles et les mots-clés de chaque cours extraits en un clic."),
    ("🃏", "Flashcards intelligentes", "#ef8a3e", "Répétition espacée (Leitner) : tu revois chaque carte au bon moment."),
    ("🎯", "Quiz générés", "#dba52c", "QCM depuis tes flashcards et textes à trous depuis tes cours, corrigés aussitôt."),
    ("🍅", "Minuteur Pomodoro", "#ef8a3e", "Sessions de focus chronométrées, enregistrées dans tes statistiques."),
    ("📅", "Planning & examens", "#1fc48a", "Tâches, emploi du temps et compte à rebours avant chaque examen."),
    ("🧮", "Calculateur de moyenne", "#8a8ff0", "Moyenne pondérée par matière et note à viser pour atteindre ton objectif."),
    ("📈", "Statistiques & série", "#dba52c", "Temps d'étude, progression des quiz et calendrier d'activité."),
]

METHODES = [
    ("🔁", "Répétition espacée", "Revoir une notion juste avant de l'oublier : J+1, J+3, J+7, J+15."),
    ("🧪", "Test actif", "Se tester retient bien mieux que relire. Quiz et flashcards en sont le cœur."),
    ("🍅", "Pomodoro", "25 minutes de concentration totale, puis 5 minutes de pause."),
    ("🎯", "Objectifs mesurables", "Un objectif hebdomadaire et une série de jours pour rester régulier."),
]

ETAPES = [
    ("01", "Ajoute tes cours", "Dépose un fichier ou colle ton texte. StudyBuddy en extrait le contenu."),
    ("02", "Révise activement", "Résumé, flashcards et quiz sont générés à partir de tes propres cours."),
    ("03", "Suis tes progrès", "Pomodoro, planning et statistiques pour garder le rythme jusqu'à l'examen."),
]


def page_accueil():
    st.write("")
    left, right = st.columns([1.15, 1], gap="large", vertical_alignment="center")
    with left:
        html(f'<div class="sb-hero"><span class="sb-pill"><span class="dot"></span>{t("Ta plateforme de révision tout-en-un")}</span>'
             f'<h1>{t("Apprends <em class=sb-grad>vraiment</em><br>ce que tu lis.")}</h1>'
             f'<p class="lead">{t("Range tes cours, génère des résumés, des flashcards et des quiz, planifie tes examens et suis tes progrès — tout au même endroit.")}</p></div>')
        b1, b2, _ = st.columns([1.9, 1.3, 0.6])
        with b1:
            if st.button(t("🚀 Commencer gratuitement"), type="primary", width="stretch", key="hero_go"):
                go("inscription")
        with b2:
            if st.button(t("J'ai un compte"), width="stretch", key="hero_login"):
                go("connexion")
        html(f'<p class="sb-muted" style="margin:22px 0 8px;font-weight:600">{t("Formats acceptés")}</p>'
             '<div class="sb-chips"><span class="sb-chip">📄 PDF</span><span class="sb-chip">📊 PPTX</span>'
             '<span class="sb-chip">📝 DOCX</span><span class="sb-chip">📃 TXT</span>'
             f'<span class="sb-chip">✍️ {t("Texte collé")}</span></div>')
    with right:
        html('<div class="sb-mock">'
             '<div class="w w1"><div style="display:flex;justify-content:space-between;align-items:center">'
             f'<small>{t("Temps d’étude · cette semaine")}</small><span class="sb-tag">+32 %</span></div>'
             '<div class="bars"><i style="height:40%"></i><i style="height:65%"></i><i style="height:52%"></i>'
             '<i style="height:88%"></i><i style="height:70%"></i><i style="height:95%"></i><i style="height:60%"></i></div></div>'
             f'<div class="w w2"><small>🃏 {t("Flashcard · Biologie")}</small>'
             f'<div style="font-family:\'DM Serif Display\',\'Tajawal\',serif;font-size:21px;margin-top:8px">{t("Qu’est-ce que la mitose ?")}</div>'
             f'<div style="display:flex;gap:6px;margin-top:12px"><span class="sb-tag">{t("✅ Je savais")}</span>'
             f'<span class="sb-tag" style="background:#fdf0e7;color:#c96a22">{t("🔁 À revoir")}</span></div></div>'
             f'<div class="w w3"><small>🔥 {t("Série en cours")}</small><div class="big">{t("12 jours")}</div>'
             f'<small>{t("Objectif : 10 h / semaine")}</small></div>'
             '<div class="w w4"><div style="display:flex;align-items:center;gap:12px">'
             f'<div style="font-size:26px">🎯</div><div style="flex:1"><b>{t("Examen de Maths")}</b><br>'
             f'<small>{t("Dérivées et intégrales")}</small></div><span class="sb-tag" style="background:#eeeffd;color:#5d62c9">{t("J-{j}", j=5)}</span>'
             '</div></div></div>')

    html(f'<div class="sb-strip"><div><b>10+</b><span>{t("outils d’étude")}</span></div>'
         f'<div><b>5</b><span>{t("formats de fichiers")}</span></div>'
         f'<div><b>100 %</b><span>{t("gratuit, sans pub")}</span></div>'
         f'<div><b>∞</b><span>{t("cours, flashcards et notes")}</span></div></div>')

    html(f'<div class="sb-section"><div class="k">{t("Fonctionnalités")}</div>'
         f'<h2>{t("Tout ce qu’il faut pour <span class=sb-grad>réussir</span>")}</h2>'
         f'<p>{t("Des outils pensés pour le collège, le lycée et l’université.")}</p></div>')
    for i in range(0, len(FEATURES), 4):
        for col, (ic, titre, c, texte) in zip(st.columns(4), FEATURES[i:i + 4]):
            with col:
                html(f'<div class="sb-card" style="--c:{c};animation-delay:{i * 40}ms"><div class="ic">{ic}</div>'
                     f'<h4>{t(titre)}</h4><p>{t(texte)}</p></div>')
        st.write("")

    html(f'<div class="sb-section"><div class="k">{t("Comment ça marche")}</div><h2>{t("Trois étapes, c’est tout")}</h2></div>')
    for col, (n, titre, p) in zip(st.columns(3), ETAPES):
        with col:
            html(f'<div class="sb-card sb-step"><div class="num">{n}</div><h4>{t(titre)}</h4><p>{t(p)}</p></div>')

    html(f'<div class="sb-section"><div class="k">{t("Basé sur la science")}</div><h2>{t("Des méthodes qui ont fait leurs preuves")}</h2></div>')
    for col, (ic, titre, p) in zip(st.columns(4), METHODES):
        with col:
            html(f'<div class="sb-card" style="--c:#8a8ff0"><div class="ic">{ic}</div><h4>{t(titre)}</h4><p>{t(p)}</p></div>')

    html(f'<div class="sb-cta"><h2>{t("Prêt·e à réviser plus intelligemment ?")}</h2>'
         f'<p>{t("Crée ton compte en 30 secondes. C’est gratuit.")}</p></div>')
    _, mid, _ = st.columns([2, 1.2, 2])
    with mid:
        st.write("")
        if st.button(t("Créer mon compte →"), type="primary", width="stretch", key="cta_go"):
            go("inscription")

    html(f'<div class="sb-foot">© 2026 StudyBuddy · {t("Conçu pour apprendre, pas pour copier.")} 💚</div>')


def _panneau(titre, points, citation):
    lis = "".join(f"<li><span>{ic}</span><div>{t(txt)}</div></li>" for ic, txt in points)
    html(f'<div class="sb-auth"><div class="sb-logo" style="color:#fff"><span class="mark">🎓</span>'
         f'<span>Study<b style="color:#8ff0c8">Buddy</b></span></div>'
         f'<h2 style="margin-top:34px !important">{t(titre)}</h2><ul>{lis}</ul>'
         f'<div class="q">{t(citation)}</div></div>')


def page_inscription():
    st.write("")
    left, right = st.columns([1, 1.05], gap="large")
    with left:
        _panneau("Rejoins StudyBuddy et donne un coup de boost à tes révisions.",
                 [("📚", "Tous tes cours rangés et cherchables"), ("🃏", "Flashcards à répétition espacée"),
                  ("🎯", "Quiz générés automatiquement"), ("📈", "Statistiques et série de jours")],
                 "« Chaque expert a d'abord été un débutant. » — Helen Hayes")
    with right:
        html(f'<h2 style="font-size:38px;margin-bottom:0">{t("Crée ton compte ✨")}</h2>'
             f'<p class="sb-muted" style="font-size:15px">{t("C’est gratuit et ça prend 30 secondes.")}</p>')
        with st.form("inscription"):
            nom = st.text_input(t("Nom complet"), placeholder=t("Ex. Sara Benali"))
            email = st.text_input(t("E-mail"), placeholder=t("toi@exemple.com"))
            a, b = st.columns(2)
            niveau = a.selectbox(t("Niveau d'études"), NIVEAUX, index=2, format_func=t)
            langues = list(LANGUES)
            langue = b.selectbox(t("Langue de l'application"), langues, format_func=LANGUES.get,
                                 index=langues.index(st.session_state.lang))
            a, b = st.columns(2)
            mdp = a.text_input(t("Mot de passe"), type="password", placeholder=t("6 caractères min."))
            mdp2 = b.text_input(t("Confirmation"), type="password")
            ok = st.form_submit_button(t("Créer mon compte"), type="primary", width="stretch")

        if ok:
            if not nom.strip():
                st.error(t("Indique ton nom."))
            elif not re.match(r"^\S+@\S+\.\S+$", email.strip()):
                st.error(t("Cet e-mail n'est pas valide."))
            elif len(mdp) < 6:
                st.error(t("Le mot de passe doit contenir au moins 6 caractères."))
            elif mdp != mdp2:
                st.error(t("Les deux mots de passe ne sont pas identiques."))
            else:
                success, result = db.create_user(nom.strip(), email.strip(), niveau, mdp, langue)
                if success:
                    st.session_state.user = result
                    st.session_state._deconnecte = False
                    st.session_state._cookie_poser = db.create_login_token(result["id"])
                    st.session_state.bienvenue = True
                    go("tableau")
                else:
                    st.error(t(result))

        if st.button(t("J'ai déjà un compte → Se connecter"), width="stretch", type="tertiary"):
            go("connexion")


def page_connexion():
    st.write("")
    left, right = st.columns([1, 1.05], gap="large")
    with left:
        _panneau("Content·e de te revoir ! Tes révisions t'attendent.",
                 [("🔥", "Garde ta série de jours en vie"), ("🃏", "Tes flashcards du jour sont prêtes"),
                  ("⏱️", "Lance une session Pomodoro"), ("🎯", "Vérifie le compte à rebours de tes examens")],
                 "« La motivation te fait démarrer, l'habitude te fait continuer. » — Jim Ryun")
    with right:
        st.write("")
        html(f'<h2 style="font-size:38px;margin-bottom:0">{t("Bon retour 👋")}</h2>'
             f'<p class="sb-muted" style="font-size:15px">{t("Connecte-toi pour continuer tes révisions.")}</p>')
        with st.form("connexion"):
            email = st.text_input(t("E-mail"), placeholder=t("toi@exemple.com"))
            mdp = st.text_input(t("Mot de passe"), type="password")
            ok = st.form_submit_button(t("Se connecter"), type="primary", width="stretch")

        if ok:
            user = db.check_login(email.strip(), mdp)
            if user:
                st.session_state.user = user
                st.session_state._deconnecte = False
                st.session_state._cookie_poser = db.create_login_token(user["id"])
                go("tableau")
            else:
                st.error(t("E-mail ou mot de passe incorrect."))

        if st.button(t("Pas encore de compte → S'inscrire"), width="stretch", type="tertiary"):
            go("inscription")