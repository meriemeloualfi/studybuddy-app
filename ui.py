"""
ui.py — Petits composants visuels réutilisés par toutes les pages.
"""
import html as _html
from datetime import date, timedelta

import altair as alt
import pandas as pd
import streamlit as st

from i18n import jour_court, t

NIVEAUX = ["Collège", "Lycée", "Université", "Classe prépa", "BTS / DUT", "Master / Doctorat"]

# Chaque matière a sa couleur (palette StudyBuddy) et son emoji
MATIERES = {
    # --- IA & Data Science ---
    "Intelligence Artificielle": ("#7c6fd6", "🤖"),
    "Machine Learning": ("#8a8ff0", "🧠"),
    "Deep Learning": ("#6f74d8", "🕸️"),
    "Data Science": ("#1fc48a", "📈"),
    "Big Data": ("#0c9b69", "🗄️"),
    "Statistiques & Probabilités": ("#dba52c", "🎲"),
    "Bases de données / SQL": ("#4fa3d9", "🛢️"),
    "Programmation (Python)": ("#ef8a3e", "🐍"),
    "Cloud & DevOps": ("#5b8fd0", "☁️"),
    "Vision par ordinateur / NLP": ("#c77dba", "👁️"),
    # --- Autres matières ---
    "Mathématiques": ("#8a8ff0", "📐"),
    "Physique-Chimie": ("#ef8a3e", "⚛️"),
    "SVT / Biologie": ("#1fc48a", "🧬"),
    "Informatique": ("#0c9b69", "💻"),
    "Histoire-Géo": ("#dba52c", "🏛️"),
    "Français / Lettres": ("#c77dba", "📖"),
    "Langues": ("#4fa3d9", "🌍"),
    "Philosophie": ("#7c6fd6", "🦉"),
    "Économie / Gestion": ("#d9724f", "📊"),
    "Droit": ("#5f7b70", "⚖️"),
    "Médecine / Santé": ("#e0607e", "🩺"),
    "Autre": ("#6b8a7e", "📦"),
}
LISTE_MATIERES = list(MATIERES)
AVATARS = ["🦊", "🐼", "🦉", "🐯", "🐨", "🦁", "🐸", "🐙", "🦄", "🐧", "🚀", "🌟", "🎧", "📚"]


def esc(s):
    """Échappe le texte saisi par l'utilisateur avant de l'insérer dans du HTML."""
    return _html.escape(str(s or "")).replace("\n", "<br>")


def color(matiere):
    return MATIERES.get(matiere, MATIERES["Autre"])[0]


def icon(matiere):
    return MATIERES.get(matiere, MATIERES["Autre"])[1]


def matieres_user():
    """Matières proposées : celles de l'application + celles que l'étudiant a saisies lui-même (via « Autre »).
    Les matières personnelles viennent juste avant « Autre »."""
    import database as db
    perso = [m for m in db.get_custom_subjects(st.session_state.user["id"]) if m not in MATIERES]
    return [m for m in LISTE_MATIERES if m != "Autre"] + perso + ["Autre"]


def choisir_matiere(libelle=None, key="matiere"):
    """Liste des matières avec, quand « Autre » est choisi, une zone de texte pour écrire le nom d'une nouvelle matière.
    Cette matière est ajoutée à la liste dès qu'un cours, une flashcard… est enregistré avec elle.
    À utiliser HORS d'un st.form : dans un formulaire, la zone de texte n'apparaîtrait pas tout de suite."""
    choix = st.selectbox(libelle or t("Matière"), matieres_user(), format_func=label_matiere, key=key,
                         index=None, placeholder=t("Choisis une matière…"))  # aucune matière imposée au départ
    if choix is None:
        return "Autre"
    if choix != "Autre":
        return choix
    nouvelle = st.text_input(t("Nom de la matière"), key=f"{key}_nouvelle",
                             placeholder=t("Ex. Physique quantique")).strip()
    return nouvelle[:60] or "Autre"


def label_matiere(m):
    return f"{icon(m)} {t(m)}"


def html(s):
    st.markdown(s, unsafe_allow_html=True)


def go(page, **state):
    st.session_state.page = page
    for k, v in state.items():
        st.session_state[k] = v
    st.rerun()


def fmt_minutes(m):
    m = int(m or 0)
    if m < 60:
        return t("{m} min", m=m)
    return t("{h} h {m}", h=m // 60, m=f"{m % 60:02d}")


def days_left(iso):
    return (date.fromisoformat(iso) - date.today()).days


def header(ic, titre, sous_titre=""):
    html(f'<div class="sb-head"><div class="ico">{ic}</div><div><h1>{titre}</h1>'
         f'<p>{sous_titre}</p></div></div>')


def stat(ic, valeur, label, c="#1fc48a", sub="", progress=None):
    bar = ""
    if progress is not None:
        bar = f'<div class="sb-bar"><i style="width:{max(0, min(100, progress)):.0f}%"></i></div>'
    html(f'<div class="sb-stat" style="--c:{c}"><div class="top"><div class="ic">{ic}</div>'
         f'<span class="s">{sub}</span></div><div class="n">{valeur}</div><div class="l">{label}</div>{bar}</div>')


def ring(pct, centre, label, c="#1fc48a"):
    html(f'<div class="sb-ring" style="--p:{max(0, min(100, pct)):.0f};--c:{c}">'
         f'<div><b>{centre}</b><span>{label}</span></div></div>')


def empty(ic, titre, texte):
    html(f'<div class="sb-empty"><div class="e">{ic}</div><h4>{titre}</h4><p>{texte}</p></div>')


def row(ic, titre, sous, badge="", c="#1fc48a"):
    b = f'<span class="badge">{badge}</span>' if badge else ""
    html(f'<div class="sb-row" style="--c:{c}"><div class="dot">{ic}</div>'
         f'<div class="t"><b>{titre}</b><span>{sous}</span></div>{b}</div>')


def section_title(titre, sous=""):
    s = f'<div class="sb-muted" style="margin-top:-6px;margin-bottom:10px">{sous}</div>' if sous else ""
    html(f'<h3 style="margin:0 0 10px;font-size:24px">{titre}</h3>{s}')


# ---------------------------------------------------------------------------
# Graphiques Altair aux couleurs de StudyBuddy
# ---------------------------------------------------------------------------
def _tooltip(df):
    """Infobulles avec des titres de colonnes traduits."""
    return [alt.Tooltip(c, title=t(c)) for c in df.columns]


def _style(chart, height=240):
    return (chart.properties(height=height)
            .configure_view(strokeWidth=0)
            .configure_axis(labelColor="#5f7b70", titleColor="#5f7b70", gridColor="#e3eee9",
                            domain=False, ticks=False, labelFont="DM Sans", titleFont="DM Sans",
                            labelFontSize=12)
            .configure_legend(labelColor="#10241c", labelFont="DM Sans", titleFont="DM Sans",
                              orient="bottom", title=None))


def chart_bars(df, x, y, height=240, x_title=None, y_title=None, c="#1fc48a", x_sort=None):
    ch = alt.Chart(df).mark_bar(cornerRadiusTopLeft=8, cornerRadiusTopRight=8, size=28).encode(
        x=alt.X(x, title=x_title, sort=x_sort, axis=alt.Axis(labelAngle=0)),
        y=alt.Y(y, title=y_title),
        color=alt.value(c),
        tooltip=_tooltip(df),
    )
    st.altair_chart(_style(ch, height), width="stretch")


def chart_stacked(df, x, y, colour_field, height=240, x_sort=None):
    doms = sorted(df[colour_field].unique())
    couleurs = [color(m) for m in doms]  # couleurs calculées avant de traduire les noms
    df = df.assign(**{colour_field: df[colour_field].map(t)})
    doms = [t(m) for m in doms]
    ch = alt.Chart(df).mark_bar(cornerRadiusTopLeft=6, cornerRadiusTopRight=6, size=28).encode(
        x=alt.X(x, title=None, sort=x_sort, axis=alt.Axis(labelAngle=0)),
        y=alt.Y(f"sum({y})", title=t("minutes")),
        color=alt.Color(colour_field, scale=alt.Scale(domain=doms, range=couleurs)),
        tooltip=[alt.Tooltip(colour_field, title=t(colour_field)), alt.Tooltip(f"sum({y})", title=t("minutes"))],
    )
    st.altair_chart(_style(ch, height), width="stretch")


def chart_donut(df, theta, colour_field, height=260):
    couleurs = [color(m) for m in df[colour_field]]
    df = df.assign(**{colour_field: df[colour_field].map(t)})
    doms = list(df[colour_field])
    ch = alt.Chart(df).mark_arc(innerRadius=70, cornerRadius=6, padAngle=0.02).encode(
        theta=alt.Theta(theta, type="quantitative"),
        color=alt.Color(colour_field, scale=alt.Scale(domain=doms, range=couleurs),
                        legend=alt.Legend(columns=2)),
        tooltip=_tooltip(df),
    )
    st.altair_chart(_style(ch, height), width="stretch")


def chart_line(df, x, y, height=240, y_title=None):
    base = alt.Chart(df).encode(x=alt.X(x, title=None, sort=None, axis=alt.Axis(labelAngle=0)), y=alt.Y(y, title=y_title, scale=alt.Scale(domain=[0, 100])),
                                tooltip=_tooltip(df))
    area = base.mark_area(line={"color": "#8a8ff0", "strokeWidth": 3}, interpolate="monotone",
                          color=alt.Gradient(gradient="linear", x1=1, x2=1, y1=1, y2=0,
                                             stops=[alt.GradientStop(color="rgba(138,143,240,0.02)", offset=0),
                                                    alt.GradientStop(color="rgba(138,143,240,0.35)", offset=1)]))
    pts = base.mark_circle(size=70, color="#8a8ff0", opacity=1)
    st.altair_chart(_style(alt.layer(area, pts), height), width="stretch")


def week_df(sessions, jours=7):
    """Minutes étudiées par jour sur les `jours` derniers jours."""
    today = date.today()
    idx = [today - timedelta(days=i) for i in range(jours - 1, -1, -1)]
    tot = {d.isoformat(): 0 for d in idx}
    for s in sessions:
        if s["jour"] in tot:
            tot[s["jour"]] += s["minutes"]
    return pd.DataFrame({"jour": [f"{jour_court(d.weekday())} {d.day}" for d in idx],
                         "minutes": [tot[d.isoformat()] for d in idx]})