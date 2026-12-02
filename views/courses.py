"""
views/courses.py — Bibliothèque de cours et espace d'étude d'un cours.
"""
import random
import re

import streamlit as st

import ai
import chatbot
import database as db
import study_tools as tools
from quiz_extras import apres_quiz
from file_reader import extract_text
from i18n import LANGUES, langue, t
from ui import (choisir_matiere, color, empty, esc, go, header, html, icon, label_matiere,
                section_title, stat)


def _taille(octets):
    return f"{octets / 1024:.0f} Ko" if octets < 1024 * 1024 else f"{octets / (1024 * 1024):.1f} Mo"


def _formulaire_ajout(uid):
    # pas de st.form : le message « fichier bien téléchargé » et la zone « nom de la matière » doivent apparaître tout de suite
    with st.container(key="card_ajout_cours"):
        a, b = st.columns([1.6, 1])
        titre = a.text_input(t("Titre du cours"), placeholder=t("Ex. Les fonctions dérivées"), key="ajout_titre")
        with b:
            matiere = choisir_matiere(key="ajout_matiere")
        fichier = st.file_uploader(t("Fichier du cours (PDF, DOCX, PPTX, TXT)"),
                                   type=["pdf", "docx", "pptx", "txt", "png", "jpg", "jpeg"], key="ajout_fichier")
        if fichier is not None:
            st.success(t("Fichier bien téléchargé : {nom} ({taille}). Clique sur « Enregistrer le cours ».",
                         nom=fichier.name, taille=_taille(fichier.size)), icon="✅")
        texte = st.text_area(t("… ou colle le texte du cours"), height=160, key="ajout_texte",
                             placeholder=t("Astuce : plus le texte du cours est complet, meilleures seront les notes générées par l'IA."))
        ok = st.button(t("💾 Enregistrer le cours"), type="primary", width="stretch", key="ajout_ok")

    if ok:
        contenu = texte.strip()
        nom_fichier = None
        if fichier is not None:
            nom_fichier = fichier.name
            contenu = (extract_text(fichier).strip() + "\n" + contenu).strip()
        if not titre.strip():
            st.error(t("Donne un titre à ton cours."))
        elif fichier is None and not contenu:
            st.error(t("Ajoute un fichier ou colle le texte du cours."))
        else:
            cid = db.add_course(uid, titre.strip(), matiere, nom_fichier, contenu)
            chatbot.indexer_en_arriere_plan(st.session_state.user, {"id": cid, "titre": titre.strip(), "contenu": contenu})
            st.toast(t("Cours bien enregistré : « {titre} » ajouté à ta bibliothèque 📚", titre=titre.strip()), icon="✅")
            if fichier is not None and not contenu:
                st.warning(t("Le texte de ce fichier n'a pas pu être lu (image ou PDF scanné). "
                             "Tu peux coller le texte à la main."))
            else:
                go("etude", course_id=cid)


def page_cours():
    uid = st.session_state.user["id"]
    header("📚", t("Mes cours"), t("Ta bibliothèque : ajoute tes fichiers, puis étudie-les avec les outils intégrés."))

    tous = db.get_courses(uid)
    biblio, ajout = t("📚 Bibliothèque"), t("➕ Ajouter un cours")
    onglets = [biblio, ajout]
    if st.session_state.pop("cours_tab", None) == "ajout" or not tous:
        onglets.reverse()
    tabs = dict(zip(onglets, st.tabs(onglets)))

    with tabs[ajout]:
        _formulaire_ajout(uid)

    with tabs[biblio]:
        if not tous:
            empty("📚", t("Aucun cours pour l'instant"), t("Ajoute ton premier cours dans l'onglet « Ajouter un cours »."))
            return
        a, b = st.columns([1.3, 2], vertical_alignment="bottom")
        recherche = a.text_input(t("🔎 Rechercher"), placeholder=t("Titre ou mot du cours…"))
        presentes = sorted({c["matiere"] for c in tous})
        filtre = b.pills(t("Matière"), ["Toutes"] + presentes, default="Toutes",
                         format_func=lambda m: t(m) if m == "Toutes" else label_matiere(m))
        cours = db.get_courses(uid, filtre or "Toutes", recherche.strip())
        st.caption(t("{n} cours trouvé(s)", n=len(cours)))
        if not cours:
            empty("🔎", t("Aucun résultat"), t("Essaie un autre mot-clé ou une autre matière."))
        cols = st.columns(3, gap="medium")
        for i, c in enumerate(cours):
            with cols[i % 3]:
                with st.container(key=f"course_{c['id']}"):
                    mots = len(c["contenu"].split())
                    html(f'<div class="sb-cover" style="--c:{color(c["matiere"])}"><span class="em">{icon(c["matiere"])}</span>'
                         f'<span class="mt">{esc(t(c["matiere"]))}</span></div>'
                         f'<div class="sb-ctitle">{esc(c["titre"])}</div>'
                         f'<div class="sb-muted sb-cline" title="{esc(c["nom_fichier"] or t("Texte collé"))}">'
                         f'📄 {esc(c["nom_fichier"] or t("Texte collé"))}</div>'
                         f'<div class="sb-muted sb-cline">📝 {t("{n} mots", n=mots)} · '
                         f'⏱️ {t("{n} min de lecture", n=tools.reading_time(c["contenu"]))}</div>')
                    x, y = st.columns([2.2, 1])
                    if x.button(t("📖 Étudier"), key=f"open_{c['id']}", type="primary", width="stretch"):
                        go("etude", course_id=c["id"])
                    if y.button("🗑️", key=f"del_{c['id']}", width="stretch", help=t("Supprimer ce cours")):
                        st.session_state.confirm_del = c["id"]
                    if st.session_state.get("confirm_del") == c["id"]:
                        st.warning(t("Supprimer définitivement ce cours ?"))
                        p, q = st.columns(2)
                        if p.button(t("Oui, supprimer"), key=f"yes_{c['id']}", width="stretch"):
                            db.delete_course(c["id"], uid)
                            st.session_state.pop("confirm_del")
                            st.rerun()
                        if q.button(t("Annuler"), key=f"no_{c['id']}", width="stretch"):
                            st.session_state.pop("confirm_del")
                            st.rerun()


def page_etude():
    uid = st.session_state.user["id"]
    c = db.get_course(st.session_state.get("course_id"), uid)
    if not c:
        go("cours")
    texte = c["contenu"]

    if st.button(t("← Retour à la bibliothèque"), type="tertiary"):
        go("cours")
    header(icon(c["matiere"]), esc(c["titre"]),
           f'<span class="sb-tag" style="background:{color(c["matiere"])}22;color:{color(c["matiere"])}">'
           f'{esc(t(c["matiere"]))}</span> &nbsp;' + t("Ajouté le {date}", date=c["date_ajout"][:10]))

    kws = tools.keywords(texte, 14)
    notes = db.get_course_notes(c["id"], uid)
    s1, s2, s3, s4 = st.columns(4)
    with s1:
        stat("📝", len(texte.split()), t("mots"), "#1fc48a")
    with s2:
        stat("⏱️", t("{m} min", m=tools.reading_time(texte)), t("de lecture"), "#8a8ff0")
    with s3:
        stat("🔑", len(kws), t("mots-clés repérés"), "#dba52c")
    with s4:
        stat("📝", t("Prêtes") if notes else t("À générer"), t("notes IA"), "#ef8a3e")
    st.write("")

    if not texte.strip():
        empty("🫥", t("Aucun texte dans ce cours"),
              t("Le fichier n'a pas pu être lu. Supprime-le et ajoute le texte à la main pour utiliser les outils."))
        return

    _bloc_chatbot(uid, c)

    t_notes, t_lire, t_resume, t_quiz = st.tabs([t("📝 Notes IA"), t("📖 Lecture"), t("✨ Résumé & mots-clés"),
                                                 t("🎯 Quiz à trous")])

    with t_notes:
        _notes_ia(c, notes)

    with t_lire:
        with st.container(key="card_read"):
            surligne = st.text_input(t("Surligner un mot"), placeholder=t("Tape un mot pour le retrouver dans le cours…"))
            contenu = esc(texte)
            if surligne.strip():
                parts = re.split(f"({re.escape(surligne.strip())})", texte, flags=re.I)
                st.caption(t("{n} occurrence(s) de « {mot} »", n=len(parts) // 2, mot=surligne.strip()))
                contenu = "".join(f'<mark style="background:#c9f2e1;border-radius:4px">{esc(p)}</mark>' if i % 2
                                  else esc(p) for i, p in enumerate(parts))
            # dir="auto" : un cours en arabe s'affiche de droite à gauche, même dans l'interface en français
            html(f'<div dir="auto" style="max-height:520px;overflow-y:auto;font-size:15.5px;line-height:1.75;padding-right:8px">{contenu}</div>')
            st.download_button(t("⬇️ Télécharger en .txt"), texte, file_name=f"{c['titre']}.txt")

    with t_resume:
        a, b = st.columns([1.6, 1], gap="medium")
        with a:
            with st.container(key="card_sum"):
                section_title(t("✨ L'essentiel du cours"), t("Les phrases les plus importantes, choisies automatiquement"))
                longueur = st.select_slider(t("Longueur du résumé"), ["Court", "Moyen", "Long"], value="Moyen",
                                            format_func=t)
                ratio, maxi = {"Court": (0.15, 5), "Moyen": (0.25, 8), "Long": (0.4, 14)}[longueur]
                resume = tools.summarize(texte, ratio, maxi)
                if resume:
                    html("".join(f'<div class="sb-row" style="--c:#8a8ff0;align-items:flex-start"><div class="dot">{i}</div>'
                                 f'<div class="t" dir="auto" style="font-size:14.5px;line-height:1.6">{esc(p)}</div></div>'
                                 for i, p in enumerate(resume, 1)))
                    st.download_button(t("⬇️ Télécharger la fiche résumé"),
                                       f"{c['titre']} — {t('fiche résumé')}\n\n" + "\n".join(f"• {p}" for p in resume)
                                       + f"\n\n{t('Mots-clés')} : " + ", ".join(w for w, _ in kws),
                                       file_name=f"fiche_{c['titre']}.txt")
                else:
                    st.info(t("Le texte est trop court pour être résumé."))
        with b:
            with st.container(key="card_kw"):
                section_title(t("🔑 Mots-clés"), t("Les termes qui reviennent le plus"))
                if kws:
                    top = kws[0][1]
                    html('<div class="sb-chips">' + "".join(
                        f'<span class="sb-chip" style="font-size:{12 + 6 * n / top:.0f}px;'
                        f'background:color-mix(in srgb, #1fc48a {8 + 25 * n / top:.0f}%, white);color:#10241c">'
                        f'{esc(w)} <b style="opacity:.5">{n}</b></span>' for w, n in kws) + "</div>")
                else:
                    st.caption(t("Pas assez de texte."))

    with t_quiz:
        _quiz_trous(c)


def _notes_ia(c, notes):
    """Notes de révision structurées, rédigées par Gemini à partir du cours, puis modifiables."""
    uid = st.session_state.user["id"]
    with st.container(key="card_notes"):
        section_title(t("📝 Notes de révision"),
                      t("L'assistant lit ton cours et garde l'essentiel : titres, idées clés et termes importants en gras."))
        if not ai.disponible():
            st.info(t("Crée une clé gratuite sur aistudio.google.com, puis ajoute dans .streamlit/secrets.toml "
                      "la ligne :  GEMINI_API_KEY = \"ta-clé\"  et relance l'application."),
                    title=t("Assistant IA non configuré"), icon="🔑")
            if notes:  # les notes déjà générées restent lisibles
                with st.container(border=True):
                    st.markdown(notes["contenu"])
            return

        langues = list(LANGUES)
        a, b = st.columns([1, 1.4], vertical_alignment="bottom")
        langue_notes = a.selectbox(t("Langue des notes"), langues, format_func=LANGUES.get,
                                   index=langues.index(notes["langue"] if notes else langue()),
                                   key=f"notes_lang_{c['id']}")
        libelle = t("🔄 Régénérer les notes") if notes else t("✨ Générer les notes avec l'IA")
        if b.button(libelle, type="secondary" if notes else "primary", width="stretch", key=f"gen_{c['id']}"):
            with st.spinner(t("Préparation de tes notes…")):
                try:
                    contenu = ai.generer_notes(c["titre"], c["contenu"], langue_notes)
                except ai.AIError as e:
                    st.error(str(e))
                    return
            db.save_course_notes(c["id"], uid, contenu, langue_notes)
            st.session_state.pop(f"edit_{c['id']}", None)
            st.rerun()

        if not notes:
            empty("📝", t("Pas encore de notes pour ce cours"),
                  t("Clique sur « Générer » : tes notes seront prêtes en quelques secondes."))
            return

        modifier = st.toggle(t("✏️ Modifier les notes"), key=f"edit_{c['id']}")
        if modifier:
            st.caption(t("Format Markdown : # titre, ## partie, - puce, **gras**."))
            nouveau = st.text_area(t("Notes"), notes["contenu"], height=520, key=f"txt_{c['id']}",
                                   label_visibility="collapsed")
            if st.button(t("💾 Enregistrer les notes"), type="primary", key=f"save_{c['id']}"):
                db.save_course_notes(c["id"], uid, nouveau.strip(), notes["langue"])
                st.session_state.pop(f"edit_{c['id']}", None)
                st.toast(t("Notes enregistrées ✅"))
                st.rerun()
        else:
            with st.container(border=True, key=f"notes_view_{c['id']}"):
                st.markdown(notes["contenu"])
            st.caption(t("Mis à jour le {date}", date=notes["date_maj"]))
            x, y = st.columns(2)
            x.download_button(t("⬇️ Télécharger les notes (.md)"), notes["contenu"],
                              file_name=f"notes_{c['titre']}.md", key=f"dl_{c['id']}", width="stretch")
            transformer = y.button(t("🃏 Transformer ces notes en flashcards"), type="primary",
                                   key=f"fc_notes_go_{c['id']}", width="stretch")
            _notes_en_flashcards(c, notes, transformer)


def _notes_en_flashcards(c, notes, lancer):
    """Gemini fait des flashcards à partir des notes (déjà résumées, donc des cartes plus justes)."""
    uid = st.session_state.user["id"]
    etat = f"fc_notes_{c['id']}"
    if lancer:
        with st.spinner(t("Préparation de tes flashcards…")):
            try:
                cartes = ai.generer_flashcards(c["titre"], notes["contenu"], langue=notes["langue"])
            except ai.AIError as e:
                st.error(str(e))
                return
        if not cartes:
            st.error(t("Aucune carte n'a pu être créée. Réessaie."))
            return
        st.session_state[etat] = {"cours": c, "cartes": cartes, "v": random.randint(0, 10**9)}
        st.session_state.pop(etat + "_ok", None)
    n = st.session_state.get(etat + "_ok")  # gardé tant qu'on reste sur la page, pour que le bouton marche
    if n:
        st.success(t("{n} carte(s) ajoutée(s) 🃏", n=n))
        if st.button(t("🧠 Réviser mes flashcards"), key=f"fc_notes_rev_{c['id']}"):
            st.session_state.pop(etat + "_ok", None)
            go("flashcards")
    propositions_flashcards(uid, etat)


def propositions_flashcards(uid, etat):
    """Affiche les cartes proposées par l'IA (st.session_state[etat]) : on décoche, puis on ajoute."""
    prop = st.session_state.get(etat)
    if not prop:
        return
    with st.container(border=True, key=f"box_{etat}"):
        section_title(t("🃏 Flashcards proposées"),
                      t("{n} cartes proposées pour « {titre} ». Décoche celles que tu ne veux pas garder.",
                        n=len(prop["cartes"]), titre=prop["cours"]["titre"]))
        gardees = []
        for i, (q, r) in enumerate(prop["cartes"]):
            if st.checkbox(f"**{q}**  \n{r}", value=True, key=f"{etat}_{prop['v']}_{i}"):
                gardees.append((q, r))
        x, y = st.columns(2)
        if x.button(t("➕ Ajouter {n} carte(s) à mes flashcards", n=len(gardees)), type="primary",
                    disabled=not gardees, width="stretch", key=f"{etat}_add"):
            for q, r in gardees:
                db.add_flashcard(uid, prop["cours"]["matiere"], q, r, prop["cours"]["id"])
            del st.session_state[etat]
            st.session_state[etat + "_ok"] = len(gardees)
            st.rerun()
        if y.button(t("Annuler"), width="stretch", key=f"{etat}_cancel"):
            del st.session_state[etat]
            st.rerun()


def _bloc_chatbot(uid, c):
    """Le cours est préparé automatiquement pour l'assistant ; l'étudiant pose la question qu'il veut."""
    from chat_widget import ouvrir_chat
    indexe = db.get_course_index(c["id"], uid)
    if not indexe:
        chatbot.indexer_en_arriere_plan(st.session_state.user, c)  # cours plus ancien : préparation automatique
    with st.container(key="card_indexer"):
        section_title(t("🤖 Assistant"), t("Pose à l'assistant toutes les questions que tu veux sur ce cours."))
        if st.button("💬 " + t("Poser une question sur ce cours"), type="primary", key="idx_chat", width="stretch"):
            if indexe:
                nom = indexe["nom_fichier"]
            else:  # la préparation en arrière-plan n'est pas terminée : on la termine maintenant
                nom = chatbot.nom_fichier_index(c["titre"], c["id"])
                with st.spinner(t("Préparation du cours pour l'assistant…")):
                    try:
                        chatbot.indexer(nom, f"{c['titre']}\n\n{c['contenu']}", st.session_state.user)
                    except chatbot.ChatError as e:
                        st.error(str(e))
                        return
                db.set_course_indexed(c["id"], uid, nom)
            ouvrir_chat(None, fichier=nom)  # le chat s'ouvre sur ce cours : l'étudiant écrit sa propre question


def _quiz_trous(c):
    uid = st.session_state.user["id"]
    key = f"cloze_{c['id']}"
    with st.container(key="card_cloze"):
        section_title(t("🎯 Quiz à trous"), t("Retrouve le mot-clé manquant dans chaque phrase de ton cours"))
        a, b = st.columns([1, 1], vertical_alignment="bottom")
        n = a.slider(t("Nombre de questions"), 3, 12, 6, key=f"n_{key}")
        if b.button(t("🎲 Générer un nouveau quiz"), type="primary", width="stretch") or key not in st.session_state:
            st.session_state[key] = {"qs": tools.cloze_quiz(c["contenu"], n, seed=random.random()), "fini": False,
                                     "v": random.randint(0, 10**9)}
        quiz = st.session_state[key]
        if not quiz["qs"]:
            empty("📏", t("Cours trop court"), t("Il faut un peu plus de texte pour générer un quiz."))
            return
        with st.form(f"form_{key}"):
            reps = []
            for i, q in enumerate(quiz["qs"], 1):
                st.markdown(f"**{i}.** {q['question']}")
                reps.append(st.radio(f"q{i}", q["options"], index=None, key=f"{key}_r{i}_{quiz['v']}",
                                     horizontal=True, label_visibility="collapsed"))
                if quiz["fini"]:
                    ok = reps[-1] == q["reponse"]
                    html(f'<div class="sb-qa {"ok" if ok else "ko"}">{t("✅ Bonne réponse") if ok else t("❌ Réponse attendue")} : '
                         f'<b>{esc(q["reponse"])}</b></div>')
            fin = st.form_submit_button(t("Valider mes réponses"), type="primary")
        if fin and not quiz["fini"]:
            score = sum(r == q["reponse"] for r, q in zip(reps, quiz["qs"]))
            quiz["fini"] = True
            quiz["reps"] = list(reps)
            quiz["score"] = score
            quiz["fete"] = True
            db.save_quiz_result(uid, score, len(quiz["qs"]), c["id"])
            st.rerun()
        if quiz["fini"]:
            _resultat(quiz["score"], len(quiz["qs"]), quiz.pop("fete", False))
            apres_quiz(st.session_state.user, quiz, "Quiz à trous", cours=c)


def _resultat(score, total, fete=False):
    pct = score * 100 / total
    msg = (t("Excellent ! 🏆") if pct >= 80 else t("Bien joué ! 💪") if pct >= 60
           else t("Pas mal, continue ! 📈") if pct >= 40 else t("Relis ton cours et réessaie 📖"))
    if pct >= 80 and fete:
        st.balloons()
    html(f'<div class="sb-card" style="text-align:center;--c:#1fc48a"><div style="font-size:44px">'
         f'{"🏆" if pct >= 80 else "🎯"}</div><h4 style="font-size:22px">{score} / {total} — {pct:.0f} %</h4>'
         f'<p>{msg}</p></div>')