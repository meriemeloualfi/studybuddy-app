"""
views/dashboard.py — Barre latérale et tableau de bord de l'étudiant.
"""
import random
from datetime import date, datetime, timedelta

import streamlit as st

import session_cookie

import database as db
from i18n import date_longue, t
from study_tools import CITATIONS, CONSEILS
from style import logo
from ui import (color, days_left, empty, esc, fmt_minutes, go, html, icon, ring, row,
                section_title, stat, week_df, chart_bars)

NAV = [
    ("Principal", [("tableau", "🏠", "Tableau de bord"), ("cours", "📚", "Mes cours")]),
    ("Réviser", [("flashcards", "🃏", "Flashcards"), ("quiz", "🎯", "Quiz"), ("focus", "🍅", "Focus Pomodoro")]),
    ("Organiser", [("planning", "📅", "Planning"), ("notes", "🗒️", "Notes rapides"), ("moyenne", "🧮", "Ma moyenne")]),
    ("Progresser", [("stats", "📈", "Statistiques"), ("profil", "👤", "Mon profil")]),
]

def sidebar():
    user = st.session_state.user
    stats = db.get_stats(user["id"])
    actuelle = "cours" if st.session_state.page == "etude" else st.session_state.page
    with st.sidebar:
        logo()
        st.write("")
        html(f'<div class="sb-me"><div class="av">{user["avatar"]}</div><div><b>{esc(user["nom"])}</b>'
             f'<span>{esc(t(user["niveau"]))}</span></div></div>'
             f'<div class="sb-mini"><div><b>🔥 {stats["streak"]}</b>{t("jours")}</div>'
             f'<div><b>{stats["a_reviser"]}</b>{t("cartes")}</div>'
             f'<div><b>{fmt_minutes(stats["minutes_jour"])}</b>{t("aujourd’hui")}</div></div>')
        for groupe, pages in NAV:
            html(f'<div class="sb-navlabel">{t(groupe)}</div>')
            for key, ic, label in pages:
                kind = "primary" if actuelle == key else "secondary"
                if st.button(t(label), icon=ic, key="nav_" + key, type=kind, width="stretch"):
                    go(key)
        st.divider()
        if st.button(t("Déconnexion"), icon=":material/logout:", width="stretch"):
            langue = st.session_state.lang
            db.delete_login_token(session_cookie.lire())
            st.session_state.clear()
            st.session_state._deconnecte = True  # empêche la reconnexion automatique
            st.session_state._cookie_effacer = True
            st.session_state.lang = langue
            st.session_state.page = "accueil"
            st.session_state.user = None
            st.rerun()


def page_tableau():
    user = st.session_state.user
    uid = user["id"]
    stats = db.get_stats(uid)

    if st.session_state.pop("bienvenue", False):
        st.balloons()
        st.toast(t("Bienvenue sur StudyBuddy ! Commence par ajouter un cours 📚"))

    h = datetime.now().hour
    salut = t("Bonjour") if 5 <= h < 18 else t("Bonsoir")
    cit, auteur = CITATIONS[date.today().toordinal() % len(CITATIONS)]
    flamme = "🔥" if stats["streak"] else "🌱"
    html(f'<div class="sb-banner"><div class="blob"></div><div class="in"><div>'
         f'<div class="date">{date_longue()}</div><h1>{salut}, {esc(user["nom"].split()[0])} {user["avatar"]}</h1>'
         f'<q>{t(cit)}</q><small>— {t(auteur)}</small></div>'
         f'<div class="sb-flame"><span class="f">{flamme}</span><b>{stats["streak"]}</b>'
         f'<span>{t("jours de série") if stats["streak"] > 1 else t("jour de série")}</span></div></div></div>')

    objectif = user["objectif_minutes"] or 600
    pct = stats["minutes_semaine"] * 100 / objectif
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        stat("⏱️", fmt_minutes(stats["minutes_semaine"]), t("étudiées cette semaine"), "#1fc48a",
             f"{pct:.0f} %", progress=pct)
    with c2:
        stat("🃏", stats["a_reviser"], t("flashcards à réviser"), "#ef8a3e",
             t("{n} au total", n=stats['cartes']))
    with c3:
        score = f"{stats['score_moyen']}%" if stats["score_moyen"] is not None else "–"
        stat("🎯", score, t("score moyen aux quiz"), "#8a8ff0", t("{n} quiz", n=stats['quiz']))
    with c4:
        stat("📚", stats["cours"], t("cours dans ta bibliothèque"), "#dba52c",
             t("{n} matière(s)", n=stats['matieres']))

    st.write("")
    left, right = st.columns([1.65, 1], gap="medium")
    with left:
        with st.container(key="card_week"):
            section_title(t("Ton activité"), t("Minutes de travail sur les 7 derniers jours"))
            df = week_df(db.get_sessions(uid, (date.today() - timedelta(days=6)).isoformat()))
            if df["minutes"].sum() == 0:
                empty("🍅", t("Pas encore de session cette semaine"),
                      t("Lance un Pomodoro ou enregistre une session pour voir ton graphique."))
            else:
                chart_bars(df, "jour", "minutes", height=220, x_sort=None)
    with right:
        with st.container(key="card_goal"):
            section_title(t("Objectif hebdo"), t("{duree} par semaine", duree=fmt_minutes(objectif)))
            ring(pct, f"{min(pct, 999):.0f}%", fmt_minutes(stats["minutes_semaine"]))
            reste = max(0, objectif - stats["minutes_semaine"])
            jours_restants = 7 - date.today().weekday()
            if reste:
                html('<p class="sb-muted" style="text-align:center;margin:6px 0 10px">'
                     + t("Encore <b>{reste}</b>, soit ≈ {jour} par jour.", reste=fmt_minutes(reste),
                         jour=fmt_minutes(reste / jours_restants)) + '</p>')
            else:
                html('<p style="text-align:center;margin:6px 0 10px;color:#0c9b69;font-weight:700">'
                     + t("Objectif atteint, bravo ! 🎉") + '</p>')
            if st.button(t("🍅 Lancer un Pomodoro"), type="primary", width="stretch"):
                go("focus")

    st.write("")
    a, b, c = st.columns(3, gap="medium")
    with a:
        with st.container(key="card_exams"):
            section_title(t("🎯 Examens à venir"))
            exams = db.get_exams(uid)[:4]
            if not exams:
                empty("🗓️", t("Aucun examen prévu"), t("Ajoute-les dans le planning."))
            for e in exams:
                j = days_left(e["jour"])
                c_ = "#ef8a3e" if j <= 3 else "#dba52c" if j <= 7 else "#1fc48a"
                badge = t("Aujourd'hui") if j == 0 else t("J-{j}", j=j)
                row(icon(e["matiere"]), esc(e["titre"]), esc(t(e["matiere"])), badge, c_)
    with b:
        with st.container(key="card_tasks"):
            section_title(t("✅ À faire"))
            taches = [x for x in db.get_tasks(uid) if not x["fait"]][:5]
            if not taches:
                empty("🌴", t("Rien à faire"), t("Profite ou ajoute une tâche dans le planning."))
            for tache in taches:
                x, y = st.columns([0.12, 0.88], vertical_alignment="center")
                if x.checkbox(" ", key=f"dash_t{tache['id']}", label_visibility="collapsed"):
                    db.toggle_task(tache["id"], uid)
                    st.toast(t("Tâche terminée ✅"))
                    st.rerun()
                ech = ""
                if tache["echeance"]:
                    j = days_left(tache["echeance"])
                    ech = (" · <b style='color:#ef8a3e'>" + t("en retard") + "</b>" if j < 0
                           else " · " + t("dans {j} j", j=j) if j else " · " + t("aujourd’hui"))
                y.markdown(f"**{esc(tache['titre'])}**<br><span class='sb-muted'>{esc(t(tache['matiere']))}{ech}</span>",
                           unsafe_allow_html=True)
    with c:
        with st.container(key="card_quick"):
            section_title(t("⚡ Actions rapides"))
            if st.button(t("🃏 Réviser {n} carte(s)", n=stats['a_reviser']), width="stretch",
                         type="primary" if stats["a_reviser"] else "secondary"):
                go("flashcards")
            if st.button(t("➕ Ajouter un cours"), width="stretch"):
                go("cours", cours_tab="ajout")
            if st.button(t("🎯 Faire un quiz"), width="stretch"):
                go("quiz")
            if st.button(t("🗒️ Prendre une note"), width="stretch"):
                go("notes")

    st.write("")
    left, right = st.columns([1.65, 1], gap="medium")
    with left:
        with st.container(key="card_recent"):
            section_title(t("📚 Derniers cours"))
            cours = db.get_courses(uid)[:4]
            if not cours:
                empty("📚", t("Ta bibliothèque est vide"), t("Ajoute ton premier cours pour débloquer résumés, quiz et flashcards."))
            for cr in cours:
                x, y = st.columns([0.8, 0.2], vertical_alignment="center")
                with x:
                    row(icon(cr["matiere"]), esc(cr["titre"]),
                        f"{esc(t(cr['matiere']))} · " + t("ajouté le {date}", date=cr['date_ajout'][:10]), c=color(cr["matiere"]))
                if y.button(t("Étudier"), key=f"dash_c{cr['id']}", width="stretch"):
                    go("etude", course_id=cr["id"])
    with right:
        ic, titre, texte = random.Random(date.today().toordinal()).choice(CONSEILS)
        html(f'<div class="sb-card" style="--c:#8a8ff0"><div class="ic">{ic}</div>'
             f'<span class="sb-tag" style="margin-top:12px;background:#eeeffd;color:#5d62c9">{t("Conseil du jour")}</span>'
             f'<h4>{t(titre)}</h4><p>{t(texte)}</p></div>')