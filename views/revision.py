"""
views/revision.py — Flashcards (système de Leitner) et quiz.
"""
import random

import pandas as pd
import streamlit as st

import ai
import database as db
import study_tools as tools
from quiz_extras import apres_quiz
from i18n import LANGUES, langue, t
from ui import (matieres_user, chart_line, color, empty, esc, go, header, html, icon,
                label_matiere, section_title, stat)
from views.courses import _quiz_trous, _resultat, propositions_flashcards

BOITES = {1: "Nouvelle", 2: "J+1", 3: "J+3", 4: "J+7", 5: "Maîtrisée"}


def _filtre_matiere(m):
    return t(m) if m == "Toutes" else label_matiere(m)


# ===========================================================================
# FLASHCARDS
# ===========================================================================
def page_flashcards():
    uid = st.session_state.user["id"]
    header("🃏", t("Flashcards"), t("La répétition espacée : chaque carte revient juste avant que tu l'oublies."))

    cartes = db.get_flashcards(uid)
    dues = db.get_due_flashcards(uid)
    maitrisees = sum(c["boite"] >= 4 for c in cartes)
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        stat("🃏", len(cartes), t("cartes au total"), "#1fc48a")
    with c2:
        stat("⏰", len(dues), t("à réviser aujourd'hui"), "#ef8a3e")
    with c3:
        stat("🏆", maitrisees, t("cartes maîtrisées"), "#dba52c",
             progress=maitrisees * 100 / len(cartes) if cartes else 0)
    with c4:
        stat("📦", len({c["matiere"] for c in cartes}), t("paquets (matières)"), "#8a8ff0")
    st.write("")

    t1, t_ia, t2, t3 = st.tabs([t("🧠 Réviser"), t("✨ Générer avec l'IA"), t("➕ Ajouter à la main"),
                                t("🗂️ Mes cartes")])
    with t1:
        _revision(uid, dues)
    with t_ia:
        _generation_ia(uid)
    with t2:
        _ajout(uid)
    with t3:
        _liste(uid, cartes)


def _revision(uid, dues):
    if "rev" not in st.session_state:
        matieres = sorted({c["matiere"] for c in dues})
        if not dues:
            empty("🎉", t("Tout est révisé pour aujourd'hui !"),
                  t("Reviens demain, ou ajoute de nouvelles cartes pour continuer."))
            return
        with st.container(key="card_revstart"):
            section_title(t("Prêt·e pour ta session ?"), t("{n} carte(s) t'attendent", n=len(dues)))
            choix = st.pills(t("Paquet"), ["Toutes"] + matieres, default="Toutes", format_func=_filtre_matiere)
            melanger = st.toggle(t("Mélanger les cartes"), value=True)
            if st.button(t("🚀 Commencer la révision"), type="primary"):
                file = [c for c in dues if choix in (None, "Toutes") or c["matiere"] == choix]
                if melanger:
                    random.shuffle(file)
                st.session_state.rev = {"file": file, "i": 0, "flip": False, "ok": 0, "ko": 0}
                st.rerun()
        return

    rev = st.session_state.rev
    if rev["i"] >= len(rev["file"]):
        total = rev["ok"] + rev["ko"]
        if not rev.get("fete_faite"):
            st.balloons()
            rev["fete_faite"] = True
        html(f'<div class="sb-card" style="text-align:center;max-width:560px;margin:0 auto">'
             f'<div style="font-size:54px">🎉</div><h4 style="font-size:24px">{t("Session terminée !")}</h4>'
             f'<p>{t("{ok} carte(s) sue(s) sur {total}. Les cartes ratées reviendront plus vite.", ok=rev["ok"], total=total)}</p></div>')
        _, m, _ = st.columns([1, 1, 1])
        if m.button(t("Terminer"), type="primary", width="stretch"):
            del st.session_state.rev
            st.rerun()
        return

    carte = rev["file"][rev["i"]]
    st.progress(rev["i"] / len(rev["file"]),
                text=t("Carte {i} / {n}", i=rev["i"] + 1, n=len(rev["file"])) + f"  ·  ✅ {rev['ok']}   🔁 {rev['ko']}")
    face = "back" if rev["flip"] else "front"
    contenu = carte["verso"] if rev["flip"] else carte["recto"]
    html(f'<div class="sb-flash"><div class="face {face}">'
         f'<span class="lbl">{t("Réponse") if rev["flip"] else t("Question")} · {icon(carte["matiere"])} {esc(t(carte["matiere"]))}</span>'
         f'<span class="box">{t("Boîte {n}", n=carte["boite"])} · {t(BOITES[carte["boite"]])}</span>'
         f'<div class="txt" dir="auto">{esc(contenu)}</div></div></div>')

    _, mid, _ = st.columns([1, 2, 1])
    with mid:
        if not rev["flip"]:
            if st.button(t("🔄 Retourner la carte"), type="primary", width="stretch"):
                rev["flip"] = True
                st.rerun()
        else:
            a, b = st.columns(2)
            if a.button(t("🔁 À revoir"), width="stretch"):
                db.review_flashcard(carte["id"], uid, False)
                rev.update(i=rev["i"] + 1, flip=False, ko=rev["ko"] + 1)
                st.rerun()
            if b.button(t("✅ Je savais"), type="primary", width="stretch"):
                db.review_flashcard(carte["id"], uid, True)
                rev.update(i=rev["i"] + 1, flip=False, ok=rev["ok"] + 1)
                st.rerun()
        if st.button(t("Arrêter la session"), type="tertiary", width="stretch"):
            del st.session_state.rev
            st.rerun()


def _generation_ia(uid):
    """Gemini lit un cours et propose des flashcards ; l'étudiant garde celles qu'il veut."""
    with st.container(key="card_fc_ia"):
        section_title(t("✨ Flashcards générées par l'IA"),
                      t("Choisis un cours : l'assistant repère les notions importantes et en fait des cartes."))
        cours = db.get_courses(uid)
        if not cours:
            empty("📚", t("Aucun cours"), t("Ajoute un cours pour générer des flashcards."))
            if st.button(t("➕ Ajouter un cours"), type="primary", key="fc_ia_cours"):
                go("cours", cours_tab="ajout")
            return
        if not ai.disponible():
            st.info(t("Crée une clé gratuite sur aistudio.google.com, puis ajoute dans .streamlit/secrets.toml "
                      "la ligne :  GEMINI_API_KEY = \"ta-clé\"  et relance l'application."),
                    title=t("Assistant IA non configuré"), icon="🔑")
            return

        langues = list(LANGUES)
        a, b, c = st.columns([1.6, 1, 1], vertical_alignment="bottom")
        choix = a.selectbox(t("Cours"), cours, format_func=lambda x: f"{icon(x['matiere'])} {x['titre']}",
                            key="fc_ia_choix")
        nombre = b.slider(t("Nombre de cartes"), 5, 30, 10, key="fc_ia_n")
        langue_cartes = c.selectbox(t("Langue des cartes"), langues, format_func=LANGUES.get,
                                    index=langues.index(langue()), key="fc_ia_lang")
        if st.button(t("✨ Générer les flashcards"), type="primary", key="fc_ia_go"):
            with st.spinner(t("Préparation de tes flashcards…")):
                try:
                    cartes = ai.generer_flashcards(choix["titre"], choix["contenu"], nombre, langue_cartes)
                except ai.AIError as e:
                    st.error(str(e))
                    return
            if not cartes:
                st.error(t("Aucune carte n'a pu être créée. Réessaie."))
                return
            st.session_state.fc_ia = {"cours": choix, "cartes": cartes, "v": random.randint(0, 10**9)}

        n = st.session_state.pop("fc_ia_ok", None)
        if n:
            st.success(t("{n} carte(s) ajoutée(s) 🃏", n=n))
        propositions_flashcards(uid, "fc_ia")


def _ajout(uid):
    a, b = st.columns(2, gap="medium")
    with a:
        with st.form("ajout_carte", clear_on_submit=True):
            section_title(t("Nouvelle carte"))
            matiere = st.selectbox(t("Matière"), matieres_user(), format_func=label_matiere, key="carte_matiere")
            recto = st.text_area(t("Recto (question)"), height=90, placeholder=t("Ex. Qu'est-ce que la photosynthèse ?"))
            verso = st.text_area(t("Verso (réponse)"), height=90,
                                 placeholder=t("Ex. La fabrication de matière organique à partir de lumière, d'eau et de CO₂."))
            if st.form_submit_button(t("➕ Ajouter la carte"), type="primary", width="stretch"):
                if recto.strip() and verso.strip():
                    db.add_flashcard(uid, matiere, recto.strip(), verso.strip())
                    st.toast(t("Carte ajoutée 🃏"))
                else:
                    st.error(t("Remplis le recto et le verso."))
    with b:
        with st.form("import_cartes", clear_on_submit=True):
            section_title(t("Import rapide"), t("Une carte par ligne : question ; réponse"))
            matiere = st.selectbox(t("Matière"), matieres_user(), format_func=label_matiere, key="import_matiere")
            bloc = st.text_area(t("Cartes"), height=190,
                                placeholder=t("Capitale de l'Espagne ; Madrid\nH2O ; Formule de l'eau\n"
                                              "Dérivée de x² ; 2x"))
            if st.form_submit_button(t("📥 Importer"), type="primary", width="stretch"):
                n = 0
                for ligne in bloc.splitlines():
                    sep = next((s for s in (";", "؛", "\t", " - ", ":") if s in ligne), None)
                    if sep:
                        r, v = ligne.split(sep, 1)
                        if r.strip() and v.strip():
                            db.add_flashcard(uid, matiere, r.strip(), v.strip())
                            n += 1
                if n:
                    st.toast(t("{n} carte(s) importée(s) 📥", n=n))
                else:
                    st.error(t("Aucune ligne valide. Utilise le format « question ; réponse »."))


def _liste(uid, cartes):
    if not cartes:
        empty("🗂️", t("Aucune carte"), t("Ajoute tes cartes à la main ou importe-les en une fois."))
        return
    a, b = st.columns([1.2, 2], vertical_alignment="bottom")
    recherche = a.text_input(t("🔎 Rechercher une carte"))
    filtre = b.pills(t("Matière"), ["Toutes"] + sorted({c["matiere"] for c in cartes}), default="Toutes",
                     format_func=_filtre_matiere, key="liste_matiere")
    vues = [c for c in cartes if (filtre in (None, "Toutes") or c["matiere"] == filtre)
            and recherche.lower() in (c["recto"] + c["verso"]).lower()]

    repart = pd.Series([c["boite"] for c in cartes]).value_counts()
    html('<div class="sb-chips" style="margin:6px 0 14px">' + "".join(
        f'<span class="sb-chip">{t("Boîte {n}", n=b)} · {t(BOITES[b])} : <b>{repart.get(b, 0)}</b></span>'
        for b in BOITES) + "</div>")

    for c in vues[:100]:
        x, y = st.columns([0.92, 0.08], vertical_alignment="center")
        with x:
            html(f'<div class="sb-row" style="--c:{color(c["matiere"])}"><div class="dot">{icon(c["matiere"])}</div>'
                 f'<div class="t" dir="auto"><b>{esc(c["recto"])}</b><span>{esc(c["verso"][:160])}</span></div>'
                 f'<span class="badge">{"★" * c["boite"]}{"☆" * (5 - c["boite"])}</span></div>')
        if y.button("🗑️", key=f"delc_{c['id']}", help=t("Supprimer")):
            db.delete_flashcard(c["id"], uid)
            st.rerun()


# ===========================================================================
# QUIZ
# ===========================================================================
def page_quiz():
    uid = st.session_state.user["id"]
    header("🎯", t("Quiz"), t("Teste-toi : c'est la façon la plus efficace de mémoriser."))

    res = db.get_quiz_results(uid)
    c1, c2, c3 = st.columns(3)
    with c1:
        stat("📝", len(res), t("quiz terminés"), "#8a8ff0")
    with c2:
        moy = sum(r["score"] * 100 / r["total"] for r in res) / len(res) if res else None
        stat("🎯", f"{moy:.0f}%" if moy is not None else "–", t("score moyen"), "#1fc48a")
    with c3:
        best = max((r["score"] * 100 / r["total"] for r in res), default=None)
        stat("🏆", f"{best:.0f}%" if best is not None else "–", t("meilleur score"), "#dba52c")
    st.write("")

    t1, t2, t3 = st.tabs([t("🃏 QCM depuis mes flashcards"), t("📄 Quiz à trous depuis un cours"), t("📈 Historique")])
    with t1:
        _qcm(uid)
    with t2:
        cours = db.get_courses(uid)
        if not cours:
            empty("📚", t("Aucun cours"), t("Ajoute un cours pour générer un quiz à trous."))
            if st.button(t("➕ Ajouter un cours"), type="primary"):
                go("cours", cours_tab="ajout")
        else:
            choix = st.selectbox(t("Cours"), cours, format_func=lambda c: f"{icon(c['matiere'])} {c['titre']}")
            _quiz_trous(choix)
    with t3:
        if not res:
            empty("📈", t("Pas encore d'historique"), t("Tes scores apparaîtront ici après ton premier quiz."))
        else:
            with st.container(key="card_hist"):
                section_title(t("Évolution de tes scores"))
                df = pd.DataFrame({"quiz": [f"#{i}" for i in range(1, len(res) + 1)],
                                   "score (%)": [round(r["score"] * 100 / r["total"]) for r in res],
                                   "date": [r["date"] for r in res],
                                   "source": [r["cours"] or t("Flashcards") for r in res]})
                chart_line(df, "quiz:N", "score (%)", y_title=t("score (%)"))
            for r in reversed(res[-8:]):
                p = r["score"] * 100 / r["total"]
                c_ = "#1fc48a" if p >= 70 else "#dba52c" if p >= 50 else "#ef8a3e"
                html(f'<div class="sb-row" style="--c:{c_}"><div class="dot">🎯</div><div class="t">'
                     f'<b>{esc(r["cours"] or t("QCM flashcards"))}</b><span>{r["date"]}</span></div>'
                     f'<span class="badge">{r["score"]}/{r["total"]} · {p:.0f}%</span></div>')


def _qcm(uid):
    cartes = db.get_flashcards(uid)
    if len(cartes) < 4:
        empty("🃏", t("Il te faut au moins 4 flashcards"),
              t("Les mauvaises réponses du QCM sont prises parmi tes autres cartes."))
        if st.button(t("➕ Créer des flashcards"), type="primary"):
            go("flashcards")
        return
    with st.container(key="card_qcm"):
        a, b, c = st.columns([1.4, 1, 1], vertical_alignment="bottom")
        matieres = sorted({x["matiere"] for x in cartes})
        m = a.selectbox(t("Matière"), ["Toutes"] + matieres, format_func=_filtre_matiere, key="qcm_matiere")
        n = b.slider(t("Questions"), 4, 20, 10)
        if c.button(t("🎲 Nouveau QCM"), type="primary", width="stretch") or "qcm" not in st.session_state:
            pool = [x for x in cartes if m == "Toutes" or x["matiere"] == m]
            if len(pool) < 4:
                pool = cartes
            st.session_state.qcm = {"qs": tools.mcq_from_cards(pool, n, seed=random.random()),
                                    "fini": False, "v": random.randint(0, 10**9)}
    quiz = st.session_state.qcm
    with st.form("form_qcm"):
        reps = []
        for i, q in enumerate(quiz["qs"], 1):
            st.markdown(f"**{i}. {q['question']}**  \n<span class='sb-muted'>{icon(q['matiere'])} {t(q['matiere'])}</span>",
                        unsafe_allow_html=True)
            reps.append(st.radio(f"qcm{i}", q["options"], index=None, key=f"qcm_{i}_{quiz['v']}",
                                 label_visibility="collapsed"))
            if quiz["fini"]:
                ok = reps[-1] == q["reponse"]
                html(f'<div class="sb-qa {"ok" if ok else "ko"}">{t("✅ Bonne réponse") if ok else t("❌ Bonne réponse")} : '
                     f'<b>{esc(q["reponse"])}</b></div>')
        fin = st.form_submit_button(t("Valider mes réponses"), type="primary")
    if fin and not quiz["fini"]:
        quiz["score"] = sum(r == q["reponse"] for r, q in zip(reps, quiz["qs"]))
        quiz["fini"] = True
        quiz["reps"] = list(reps)
        quiz["fete"] = True
        db.save_quiz_result(uid, quiz["score"], len(quiz["qs"]))
        st.rerun()
    if quiz["fini"]:
        _resultat(quiz["score"], len(quiz["qs"]), quiz.pop("fete", False))
        apres_quiz(st.session_state.user, quiz, "QCM flashcards")