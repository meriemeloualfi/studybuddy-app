"""
views/progress.py — Statistiques détaillées et profil de l'étudiant.
"""
from datetime import date, timedelta

import pandas as pd
import streamlit as st

import database as db
from i18n import lang_switcher, t
from ui import (AVATARS, NIVEAUX, chart_bars, chart_donut, chart_stacked, empty, fmt_minutes,
                header, html, section_title, stat)


def page_stats():
    uid = st.session_state.user["id"]
    header("📈", t("Statistiques"), t("Regarde le chemin parcouru — la régularité paie toujours."))
    s = db.get_stats(uid)
    sessions = db.get_sessions(uid)

    jours_actifs = len({x["jour"] for x in sessions})
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        stat("⏱️", fmt_minutes(s["minutes_total"]), t("de travail au total"), "#1fc48a")
    with c2:
        stat("📆", jours_actifs, t("jours actifs"), "#8a8ff0",
             t("≈ {duree}/jour", duree=fmt_minutes(s['minutes_total'] / jours_actifs if jours_actifs else 0)))
    with c3:
        stat("🔥", s["streak"], t("jours de série"), "#ef8a3e")
    with c4:
        stat("✅", f"{s['taches_faites']}/{s['taches']}", t("tâches terminées"), "#dba52c",
             progress=s["taches_faites"] * 100 / s["taches"] if s["taches"] else 0)
    st.write("")

    if not sessions:
        empty("📈", t("Pas encore de données"), t("Enregistre tes sessions de travail (page Focus) pour voir tes statistiques."))
        return

    # Calendrier d'activité façon GitHub (17 dernières semaines)
    with st.container(key="card_heat"):
        section_title(t("🗓️ Calendrier d'activité"), t("Chaque case = un jour. Plus c'est vert, plus tu as travaillé."))
        par_jour = {}
        for x in sessions:
            par_jour[x["jour"]] = par_jour.get(x["jour"], 0) + x["minutes"]
        debut = date.today() - timedelta(days=date.today().weekday() + 7 * 16)
        cases = []
        d = debut
        while d <= date.today():
            m = par_jour.get(d.isoformat(), 0)
            a = 0 if m == 0 else .3 if m < 30 else .55 if m < 60 else .8 if m < 120 else 1
            bg = f"rgba(31,196,138,{a})" if a else ""
            cases.append(f'<i title="{d.strftime("%d/%m")} : {fmt_minutes(m)}" style="{"background:" + bg if bg else ""}"></i>')
            d += timedelta(days=1)
        html(f'<div class="sb-heat">{"".join(cases)}</div>'
             '<div class="sb-muted" style="display:flex;gap:6px;align-items:center;margin-top:8px">' + t("Moins") + ' '
             + "".join(f'<i style="width:12px;height:12px;border-radius:3px;display:inline-block;background:{c}"></i>'
                       for c in ["#eaf4f0", "rgba(31,196,138,.3)", "rgba(31,196,138,.55)", "rgba(31,196,138,.8)", "#1fc48a"])
             + ' ' + t("Plus") + '</div>')

    st.write("")
    a, b = st.columns([1.6, 1], gap="medium")
    df = pd.DataFrame(sessions)
    with a:
        with st.container(key="card_stack"):
            section_title(t("Temps par matière"), t("14 derniers jours"))
            depuis = (date.today() - timedelta(days=13)).isoformat()
            d14 = df[df["jour"] >= depuis].copy()
            if d14.empty:
                st.caption(t("Aucune session ces 14 derniers jours."))
            else:
                d14["date"] = pd.to_datetime(d14["jour"]).dt.strftime("%d/%m")
                ordre = sorted(d14["jour"].unique())
                d14 = d14.sort_values("jour")
                chart_stacked(d14, "date", "minutes", "matiere", height=260,
                              x_sort=[pd.Timestamp(j).strftime("%d/%m") for j in ordre])
    with b:
        with st.container(key="card_donut"):
            section_title(t("Répartition"), t("Depuis le début"))
            rep = df.groupby("matiere", as_index=False)["minutes"].sum().sort_values("minutes", ascending=False)
            chart_donut(rep, "minutes", "matiere", height=260)

    st.write("")
    cartes = db.get_flashcards(uid)
    a, b = st.columns(2, gap="medium")
    with a:
        with st.container(key="card_leitner"):
            section_title(t("🃏 Mémorisation des flashcards"), t("Nombre de cartes dans chaque boîte de Leitner"))
            if cartes:
                rep = pd.Series([c["boite"] for c in cartes]).value_counts()
                dfb = pd.DataFrame({"boîte": [t("Boîte {n}", n=i) for i in range(1, 6)],
                                    "cartes": [int(rep.get(i, 0)) for i in range(1, 6)]})
                chart_bars(dfb, "boîte", "cartes", height=220, c="#ef8a3e")
            else:
                st.caption(t("Aucune flashcard pour l'instant."))
    with b:
        with st.container(key="card_week_cmp"):
            section_title(t("📊 Semaine par semaine"), t("Total de minutes sur les 8 dernières semaines"))
            df["semaine"] = pd.to_datetime(df["jour"]).dt.to_period("W-SUN").dt.start_time
            sem = df[df["semaine"] >= pd.Timestamp(date.today() - timedelta(weeks=8))]
            sem = sem.groupby("semaine", as_index=False)["minutes"].sum()
            sem["semaine"] = sem["semaine"].dt.strftime("%d/%m")
            chart_bars(sem, "semaine", "minutes", height=220, c="#8a8ff0", x_sort=None)


def page_profil():
    user = st.session_state.user
    header(user["avatar"], t("Mon profil"), t("Membre depuis le {date}", date=user['date_inscription'][:10]))

    left, right = st.columns([1.3, 1], gap="large")
    with left:
        with st.form("profil"):
            section_title(t("Informations"))
            avatar = st.pills(t("Avatar"), AVATARS, default=user["avatar"])
            nom = st.text_input(t("Nom complet"), value=user["nom"])
            st.text_input(t("E-mail"), value=user["email"], disabled=True)
            niveau = st.selectbox(t("Niveau"), NIVEAUX, format_func=t,
                                  index=NIVEAUX.index(user["niveau"]) if user["niveau"] in NIVEAUX else 0)
            heures = st.slider(t("🎯 Objectif de travail par semaine (heures)"), 1, 40,
                               max(1, round((user["objectif_minutes"] or 600) / 60)))
            if st.form_submit_button(t("💾 Enregistrer"), type="primary", width="stretch"):
                st.session_state.user = db.update_user(user["id"], nom.strip() or user["nom"], niveau,
                                                       heures * 60, avatar or user["avatar"], user["langue"])
                st.toast(t("Profil mis à jour ✅"))
                st.rerun()

    with right:
        with st.container(key="card_lang"):
            section_title(t("🌐 Langue de l'application"), t("Le changement est immédiat et enregistré dans ton compte."))
            lang_switcher("lang_profil", lambda v: db.set_language(user["id"], v))
        st.write("")
        with st.form("mdp", clear_on_submit=True):
            section_title(t("🔒 Mot de passe"))
            ancien = st.text_input(t("Mot de passe actuel"), type="password")
            nouveau = st.text_input(t("Nouveau mot de passe"), type="password")
            confirm = st.text_input(t("Confirmation"), type="password")
            if st.form_submit_button(t("Changer le mot de passe"), width="stretch"):
                if len(nouveau) < 6:
                    st.error(t("Au moins 6 caractères."))
                elif nouveau != confirm:
                    st.error(t("Les deux mots de passe ne correspondent pas."))
                elif not db.change_password(user["id"], ancien, nouveau):
                    st.error(t("Mot de passe actuel incorrect."))
                else:
                    st.success(t("Mot de passe modifié."))

        st.write("")
        with st.expander(t("⚠️ Zone de danger")):
            st.write(t("Supprimer ton compte efface **définitivement** tes cours, flashcards, notes et statistiques."))
            conf = st.text_input(t("Tape SUPPRIMER pour confirmer"))
            if st.button(t("Supprimer mon compte"), disabled=conf != "SUPPRIMER"):
                db.delete_user(user["id"])
                langue = st.session_state.lang
                st.session_state.clear()
                st.session_state.lang = langue
                st.session_state.user = None
                st.session_state.page = "accueil"
                st.rerun()
