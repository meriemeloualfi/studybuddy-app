"""
views/organize.py — Focus Pomodoro, planning (tâches, examens, emploi du temps),
notes rapides et calculateur de moyenne.
"""
import html as _html
import json
from datetime import date, time
from pathlib import Path

import pandas as pd
import streamlit as st

import database as db
from i18n import is_rtl, jour_court, jour_long, t
from study_tools import CONSEILS
from ui import (matieres_user, chart_bars, color, days_left, empty, esc, fmt_minutes, header, html,
                icon, label_matiere, row, section_title)

POMODORO_HTML = (Path(__file__).parent.parent / "pomodoro.html").read_text(encoding="utf-8")

# Textes du minuteur (pomodoro.html), traduits avant d'être injectés dans la page
POMODORO_TEXTES = {
    "focus": "🍅 Focus", "short": "☕ Pause courte", "long": "🌿 Pause longue",
    "ready": "Prêt·e à te concentrer ?", "restart": "Recommencer", "start": "▶ Démarrer", "skip": "Passer",
    "pause": "⏸ Pause", "resume": "▶ Reprendre", "paused": "En pause", "running": "{mode} en cours…",
    "done_today": "Sessions de focus terminées aujourd'hui : ", "bravo": "🎉 Bravo ! Enregistre ta session à droite.",
    "lab_focus": "Concentration", "lab_short": "Petite pause", "lab_long": "Grande pause",
    "silence": "🔇 Silence", "brown": "🌊 Bruit brun", "pink": "🌧️ Pluie douce", "white": "💨 Bruit blanc",
}


def _pomodoro(focus, short, long_):
    textes = {k: t(v) for k, v in POMODORO_TEXTES.items()}
    page = (POMODORO_HTML.replace("__FOCUS__", str(int(focus))).replace("__SHORT__", str(int(short)))
            .replace("__LONG__", str(int(long_))).replace("__DIR__", "rtl" if is_rtl() else "ltr")
            .replace("__T__", json.dumps(textes, ensure_ascii=False)))
    for k, v in textes.items():
        page = page.replace("{{" + k + "}}", _html.escape(v))
    return page


# ===========================================================================
# FOCUS POMODORO
# ===========================================================================
def page_focus():
    uid = st.session_state.user["id"]
    header("🍅", t("Focus Pomodoro"), t("25 minutes de concentration, 5 minutes de pause. Répète, et regarde tes heures grimper."))

    left, right = st.columns([1.15, 1], gap="large")
    with left:
        with st.expander(t("⚙️ Durées du minuteur")):
            a, b, c = st.columns(3)
            focus = a.number_input(t("Focus (min)"), 5, 90, 25, key="pomo_f")
            short = b.number_input(t("Pause courte"), 1, 30, 5, key="pomo_s")
            long_ = c.number_input(t("Pause longue"), 5, 60, 15, key="pomo_l")
        st.iframe(_pomodoro(focus, short, long_), height=640)

    with right:
        with st.form("session", clear_on_submit=True):
            section_title(t("✅ Enregistrer une session"), t("Note le temps passé pour suivre tes progrès"))
            matiere = st.selectbox(t("Matière travaillée"), matieres_user(), format_func=label_matiere)
            a, b = st.columns(2)
            minutes = a.number_input(t("Durée (minutes)"), 5, 600, int(focus), step=5)
            jour = b.date_input(t("Date"), date.today(), max_value=date.today(), format="DD/MM/YYYY")
            if st.form_submit_button(t("💾 Enregistrer"), type="primary", width="stretch"):
                db.add_session(uid, matiere, int(minutes), jour.isoformat())
                st.toast(t("+{n} min en {matiere} 💪", n=minutes, matiere=t(matiere)))
                st.rerun()

        st.write("")
        sessions = [s for s in db.get_sessions(uid, date.today().isoformat())]
        total = sum(s["minutes"] for s in sessions)
        with st.container(key="card_today"):
            section_title(t("Aujourd'hui"), t("{duree} de travail · {n} session(s)", duree=fmt_minutes(total), n=len(sessions)))
            if not sessions:
                empty("🌱", t("Aucune session aujourd'hui"), t("Lance le minuteur, puis enregistre ta session ici."))
            for s in reversed(sessions):
                row(icon(s["matiere"]), esc(t(s["matiere"])), t("Session de travail"), fmt_minutes(s["minutes"]),
                    color(s["matiere"]))

    st.write("")
    section_title(t("💡 Conseils pour mieux te concentrer"))
    for col, (ic, titre, p) in zip(st.columns(4), CONSEILS[:4]):
        with col:
            html(f'<div class="sb-card" style="--c:#ef8a3e"><div class="ic">{ic}</div><h4>{t(titre)}</h4><p>{t(p)}</p></div>')


# ===========================================================================
# PLANNING
# ===========================================================================
def page_planning():
    uid = st.session_state.user["id"]
    header("📅", t("Planning"), t("Tes devoirs, tes examens et ton emploi du temps, au même endroit."))
    t1, t2, t3 = st.tabs([t("✅ Tâches"), t("🎯 Examens"), t("🗓️ Emploi du temps")])
    with t1:
        _taches(uid)
    with t2:
        _examens(uid)
    with t3:
        _edt(uid)


def _taches(uid):
    taches = db.get_tasks(uid)
    faites = sum(x["fait"] for x in taches)
    left, right = st.columns([1, 1.6], gap="large")
    with left:
        with st.form("tache", clear_on_submit=True):
            section_title(t("Nouvelle tâche"))
            titre = st.text_input(t("Quoi ?"), placeholder=t("Ex. Exercices 4 à 9 page 112"))
            matiere = st.selectbox(t("Matière"), matieres_user(), format_func=label_matiere)
            a, b = st.columns(2)
            prio = a.selectbox(t("Priorité"), ["Haute", "Moyenne", "Basse"], index=1, format_func=t)
            ech = b.date_input(t("Échéance"), value=None, format="DD/MM/YYYY")
            if st.form_submit_button(t("➕ Ajouter"), type="primary", width="stretch"):
                if titre.strip():
                    db.add_task(uid, titre.strip(), matiere, ech.isoformat() if ech else None, prio)
                    st.rerun()
                else:
                    st.error(t("Décris la tâche."))
    with right:
        st.markdown("""<style>
.st-key-card_tasks_list { overflow:hidden; }
.st-key-card_tasks_list [data-testid="stColumn"] { min-width:0; }
.st-key-card_tasks_list [data-testid="stCheckbox"] { margin:0; padding-left:2px; }
.st-key-card_tasks_list .stButton button { padding:0 8px; min-height:36px; }
</style>""", unsafe_allow_html=True)
        with st.container(key="card_tasks_list"):
            section_title(t("Ma liste"), t("{faites} / {n} terminée(s)", faites=faites, n=len(taches)))
            if taches:
                st.progress(faites / len(taches))
            vue = st.segmented_control(t("Afficher"), ["À faire", "Terminées", "Toutes"], default="À faire",
                                       format_func=t, label_visibility="collapsed")
            liste = [x for x in taches if vue == "Toutes" or (vue == "Terminées") == bool(x["fait"])]
            if not liste:
                empty("🌴", t("Rien ici"), t("Ajoute une tâche avec le formulaire."))
            prio_c = {"Haute": "#ef8a3e", "Moyenne": "#dba52c", "Basse": "#1fc48a"}
            for tache in liste:
                x, y, z = st.columns([0.1, 0.78, 0.12], vertical_alignment="center")
                if x.checkbox(" ", value=bool(tache["fait"]), key=f"t_{tache['id']}",
                              label_visibility="collapsed") != bool(tache["fait"]):
                    db.toggle_task(tache["id"], uid)
                    st.rerun()
                ech = ""
                if tache["echeance"]:
                    j = days_left(tache["echeance"])
                    ech = (t("⚠️ en retard") if j < 0 and not tache["fait"] else t("aujourd’hui") if j == 0
                           else t("dans {j} j", j=j) if j > 0 else tache["echeance"])
                titre = f"<s style='opacity:.5'>{esc(tache['titre'])}</s>" if tache["fait"] else esc(tache["titre"])
                with y:
                    html(f'<div class="sb-row" style="--c:{prio_c[tache["priorite"]]};margin:0"><div class="dot">{icon(tache["matiere"])}</div>'
                         f'<div class="t"><b>{titre}</b><span>{esc(t(tache["matiere"]))}{" · " + ech if ech else ""}</span></div>'
                         f'<span class="badge">{t(tache["priorite"])}</span></div>')
                if z.button("🗑️", key=f"dt_{tache['id']}"):
                    db.delete_task(tache["id"], uid)
                    st.rerun()


def _examens(uid):
    left, right = st.columns([1, 1.6], gap="large")
    with left:
        with st.form("exam", clear_on_submit=True):
            section_title(t("Nouvel examen"))
            titre = st.text_input(t("Intitulé"), placeholder=t("Ex. Partiel d'analyse"))
            matiere = st.selectbox(t("Matière"), matieres_user(), format_func=label_matiere)
            jour = st.date_input(t("Date"), min_value=date.today(), format="DD/MM/YYYY")
            if st.form_submit_button(t("➕ Ajouter"), type="primary", width="stretch"):
                if titre.strip():
                    db.add_exam(uid, titre.strip(), matiere, jour.isoformat())
                    st.rerun()
                else:
                    st.error(t("Donne un intitulé à l'examen."))
    with right:
        exams = db.get_exams(uid)
        if not exams:
            empty("🎯", t("Aucun examen à venir"), t("Ajoute tes examens pour voir le compte à rebours."))
        cols = st.columns(2, gap="medium")
        for i, e in enumerate(exams):
            j = days_left(e["jour"])
            c_ = "#ef8a3e" if j <= 3 else "#dba52c" if j <= 10 else "#1fc48a"
            sous = t("C'est aujourd'hui !") if j == 0 else t("jour restant") if j == 1 else t("jours restants")
            with cols[i % 2]:
                html(f'<div class="sb-card sb-exam" style="--c:{c_};padding:18px;margin-bottom:6px">'
                     f'<div style="display:flex;justify-content:space-between;align-items:center">'
                     f'<div class="ic">{icon(e["matiere"])}</div><div style="text-align:end">'
                     f'<div style="font-family:\'DM Serif Display\',\'Tajawal\',serif;font-size:40px;line-height:1;color:{c_}">'
                     f'{t("J-{j}", j=j)}</div><span class="sb-muted">{sous}</span></div></div>'
                     f'<h4>{esc(e["titre"])}</h4><p>{esc(t(e["matiere"]))} · {date.fromisoformat(e["jour"]).strftime("%d/%m/%Y")}</p></div>')
                if st.button(t("Supprimer"), key=f"de_{e['id']}", type="tertiary"):
                    db.delete_exam(e["id"], uid)
                    st.rerun()


def _edt(uid):
    slots = db.get_timetable(uid)
    with st.expander(t("➕ Ajouter un créneau"), expanded=not slots):
        with st.form("slot", clear_on_submit=True):
            a, b, c, d, e = st.columns([1.2, 1, 1, 1.6, 1.2])
            jour = a.selectbox(t("Jour"), range(7), format_func=jour_long)
            debut = b.time_input(t("Début"), time(8, 0), step=900)
            fin = c.time_input(t("Fin"), time(10, 0), step=900)
            matiere = d.selectbox(t("Matière"), matieres_user(), format_func=label_matiere)
            salle = e.text_input(t("Salle"), placeholder="B204")
            if st.form_submit_button(t("Ajouter le créneau"), type="primary"):
                if fin <= debut:
                    st.error(t("L'heure de fin doit être après l'heure de début."))
                else:
                    db.add_slot(uid, jour, debut.strftime("%H:%M"), fin.strftime("%H:%M"), matiere, salle.strip())
                    st.rerun()
    if not slots:
        empty("🗓️", t("Emploi du temps vide"), t("Ajoute tes cours de la semaine pour les voir ici."))
        return
    auj = date.today().weekday()
    cols = []
    for j in range(7):
        items = "".join(f'<div class="slot" style="--c:{color(s["matiere"])}"><b>{icon(s["matiere"])} {esc(t(s["matiere"]))}</b>'
                        f'{s["debut"]} – {s["fin"]}{" · " + esc(s["salle"]) if s["salle"] else ""}</div>'
                        for s in slots if s["jour"] == j)
        cols.append(f'<div class="col{" today" if j == auj else ""}"><div class="day">{jour_court(j)}</div>{items}</div>')
    html(f'<div class="sb-tt">{"".join(cols)}</div>')
    with st.expander(t("🗑️ Gérer les créneaux")):
        for s in slots:
            x, y = st.columns([0.85, 0.15], vertical_alignment="center")
            x.markdown(f"{jour_long(s['jour'])} · {s['debut']}–{s['fin']} · **{t(s['matiere'])}** {s['salle'] or ''}")
            if y.button(t("Supprimer"), key=f"ds_{s['id']}"):
                db.delete_slot(s["id"], uid)
                st.rerun()


# ===========================================================================
# NOTES RAPIDES
# ===========================================================================
COULEURS_NOTES = {"Menthe": "#e3f7ee", "Lavande": "#ecedfd", "Pêche": "#fdeee3", "Miel": "#fbf2d9", "Neige": "#ffffff"}


def page_notes():
    uid = st.session_state.user["id"]
    header("🗒️", t("Notes rapides"), t("Une idée, une formule, un rappel ? Note-le avant de l'oublier."))
    left, right = st.columns([1, 2.2], gap="large")
    with left:
        with st.form("note", clear_on_submit=True):
            section_title(t("Nouvelle note"))
            titre = st.text_input(t("Titre"), placeholder=t("Ex. Formules de trigo"))
            contenu = st.text_area(t("Contenu"), height=150)
            couleur = st.radio(t("Couleur"), list(COULEURS_NOTES), horizontal=True, format_func=t)
            if st.form_submit_button(t("📌 Ajouter"), type="primary", width="stretch"):
                if contenu.strip() or titre.strip():
                    db.add_note(uid, titre.strip() or t("Sans titre"), contenu.strip(), COULEURS_NOTES[couleur])
                    st.rerun()
                else:
                    st.error(t("La note est vide."))
    with right:
        recherche = st.text_input(t("🔎 Rechercher dans mes notes"), label_visibility="collapsed",
                                  placeholder=t("🔎 Rechercher dans mes notes…"))
        notes = db.get_notes(uid, recherche.strip())
        if not notes:
            empty("🗒️", t("Aucune note"), t("Tes notes apparaîtront ici sous forme de post-it."))
        cols = st.columns(3, gap="medium")
        for i, n in enumerate(notes):
            with cols[i % 3]:
                html(f'<div class="sb-note" dir="auto" style="background:{n["couleur"]}">'
                     f'{"<span class=pin>📌</span>" if n["epingle"] else ""}<h5>{esc(n["titre"])}</h5>'
                     f'<p>{esc(n["contenu"])}</p><div class="d">{n["date"]}</div></div>')
                a, b = st.columns(2, gap="small")
                if a.button("📍" if n["epingle"] else "📌", key=f"pn_{n['id']}", type="tertiary", width="stretch",
                            help=t("Désépingler") if n["epingle"] else t("Épingler")):
                    db.toggle_pin(n["id"], uid)
                    st.rerun()
                if b.button("🗑️", key=f"dn_{n['id']}", type="tertiary", width="stretch", help=t("Supprimer")):
                    db.delete_note(n["id"], uid)
                    st.rerun()


# ===========================================================================
# CALCULATEUR DE MOYENNE
# ===========================================================================
def mention(m):
    if m >= 16:
        return t("Très bien 🏆"), "#1fc48a"
    if m >= 14:
        return t("Bien 🌟"), "#0c9b69"
    if m >= 12:
        return t("Assez bien 👍"), "#8a8ff0"
    if m >= 10:
        return t("Passable ✅"), "#dba52c"
    return t("En dessous de 10 💪"), "#ef8a3e"


def page_moyenne():
    uid = st.session_state.user["id"]
    header("🧮", t("Ma moyenne"), t("Saisis tes notes avec leurs coefficients : la moyenne pondérée se calcule toute seule."))

    notes = db.get_grades(uid)
    df = pd.DataFrame(notes)
    if not df.empty:
        df["sur20"] = df["note"] * 20 / df["sur"]
        df["pts"] = df["sur20"] * df["coef"]
        par_matiere = df.groupby("matiere").agg(moyenne=("pts", "sum"), coef=("coef", "sum"), nb=("id", "count"))
        par_matiere["moyenne"] = par_matiere["moyenne"] / par_matiere["coef"]
        generale = df["pts"].sum() / df["coef"].sum()
    left, right = st.columns([1, 1.7], gap="large")

    with left:
        with st.form("note_obtenue", clear_on_submit=True):
            section_title(t("Ajouter une note"))
            matiere = st.selectbox(t("Matière"), matieres_user(), format_func=label_matiere)
            libelle = st.text_input(t("Évaluation"), placeholder=t("Ex. Contrôle n°2"))
            a, b, c = st.columns(3)
            note = a.number_input(t("Note"), 0.0, 100.0, 12.0, 0.25)
            sur = b.number_input(t("Sur"), 1.0, 100.0, 20.0, 1.0)
            coef = c.number_input(t("Coef"), 0.5, 20.0, 1.0, 0.5)
            if st.form_submit_button(t("➕ Ajouter"), type="primary", width="stretch"):
                if note > sur:
                    st.error(t("La note ne peut pas dépasser le barème."))
                else:
                    db.add_grade(uid, matiere, libelle.strip() or t("Évaluation"), note, sur, coef)
                    st.rerun()

        if not df.empty:
            st.write("")
            with st.container(key="card_simu"):
                section_title(t("🔮 Simulateur"), t("Quelle note viser au prochain devoir ?"))
                a, b = st.columns(2)
                cible = a.number_input(t("Moyenne visée"), 0.0, 20.0, float(min(20, round(generale) + 1)), 0.5)
                c_next = b.number_input(t("Coef du devoir"), 0.5, 20.0, 1.0, 0.5)
                besoin = (cible * (df["coef"].sum() + c_next) - df["pts"].sum()) / c_next
                if besoin <= 0:
                    html(f'<div class="sb-qa ok">{t("🎉 Objectif déjà assuré, même avec 0/20 !")}</div>')
                elif besoin > 20:
                    html('<div class="sb-qa ko">' + t("Il faudrait <b>{note}/20</b> : objectif hors de portée en un seul devoir. "
                                                      "Vise plusieurs bonnes notes !", note=f"{besoin:.2f}") + '</div>')
                else:
                    html('<div class="sb-qa ok">' + t("Il te faut au moins <b>{note} / 20</b> au prochain devoir.",
                                                      note=f"{besoin:.2f}") + '</div>')

    with right:
        if df.empty:
            empty("🧮", t("Aucune note pour l'instant"), t("Ajoute ta première note pour voir ta moyenne."))
            return
        txt, c_ = mention(generale)
        a, b = st.columns([1, 1.3], gap="medium")
        with a:
            with st.container(key="card_avg"):
                section_title(t("Moyenne générale"))
                html(f'<div class="sb-ring" style="--p:{generale * 5:.0f};--c:{c_}"><div><b>{generale:.2f}</b>'
                     f'<span>/ 20</span></div></div><p style="text-align:center;font-weight:700;color:{c_};margin:8px 0 0">{txt}</p>')
        with b:
            with st.container(key="card_avg_m"):
                section_title(t("Par matière"))
                for m, r in par_matiere.sort_values("moyenne", ascending=False).iterrows():
                    row(icon(m), esc(t(m)), t("{n} note(s) · coef total {coef}", n=int(r['nb']), coef=f"{r['coef']:g}"),
                        f"{r['moyenne']:.2f}", mention(r["moyenne"])[1])
        with st.container(key="card_avg_chart"):
            section_title(t("Moyennes par matière"))
            moyennes = par_matiere.reset_index()[["matiere", "moyenne"]].round(2)
            moyennes["matiere"] = moyennes["matiere"].map(t)
            chart_bars(moyennes, "matiere", "moyenne", height=220, c="#8a8ff0")
        with st.expander(t("📋 Toutes mes notes ({n})", n=len(df))):
            for n in notes:
                x, y = st.columns([0.85, 0.15], vertical_alignment="center")
                x.markdown(f"{icon(n['matiere'])} **{n['libelle']}** · {t(n['matiere'])} — "
                           f"{n['note']:g}/{n['sur']:g} (" + t("coef {coef}", coef=f"{n['coef']:g}") + ")")
                if y.button("🗑️", key=f"dg_{n['id']}"):
                    db.delete_grade(n["id"], uid)
                    st.rerun()