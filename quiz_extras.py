"""
quiz_extras.py — Ce qui s'affiche après un quiz (QCM et quiz à trous) :
corrections avec références, bouton « Je n'ai pas compris », synthèse, envoi par mail,
discussion avec le chatbot et feedback de l'étudiant.
"""
import streamlit as st

import ai
import database as db
import mailer
import study_tools as tools
import chatbot
from i18n import langue, t
from ui import section_title


def _lignes(uid, quiz, cours):
    """Une ligne par question : réponse de l'étudiant, bonne réponse, et référence dans le cours."""
    reps = quiz.get("reps") or [None] * len(quiz["qs"])
    lignes, cache = [], {}
    for q, rep in zip(quiz["qs"], reps):
        titre, extrait = "", q.get("extrait", "")
        if cours:  # quiz à trous : la phrase du cours est la référence
            titre = cours["titre"]
        elif q.get("cours_id"):  # QCM : le cours d'où vient la flashcard
            cid = q["cours_id"]
            if cid not in cache:
                cache[cid] = db.get_course(cid, uid)
            c = cache[cid]
            if c:
                titre = c["titre"]
                extrait = tools.extrait_pertinent(c["contenu"], f"{q['question']} {q['reponse']}")
        if titre:
            ref = t("Cours « {titre} »", titre=titre) + (f" : « {extrait} »" if extrait else "")
        else:
            ref = t("Flashcard de {matiere} créée dans StudyBuddy (aucun cours associé)",
                    matiere=t(q.get("matiere", "Autre")))
        lignes.append({"question": q["question"], "bonne_reponse": q["reponse"], "reponse": rep,
                       "ok": rep == q["reponse"], "titre_cours": titre, "extrait": extrait, "reference": ref})
    return lignes


def _synthese_simple(titre, score, total, lignes):
    """Synthèse sans IA (secours si Gemini n'est pas disponible)."""
    pct = score * 100 / total
    ratees = [l for l in lignes if not l["ok"]]
    txt = f"## 📋 {t('Synthèse')}\n{t('Score')} : **{score}/{total} ({pct:.0f} %)**.\n\n"
    if ratees:
        txt += f"## 🔁 {t('À revoir')}\n" + "\n".join(
            f"- {l['question']} → **{l['bonne_reponse']}**" for l in ratees) + "\n"
    else:
        txt += f"## ✅ {t('Points forts')}\n{t('Aucune erreur, bravo !')}\n"
    return txt


def _texte_mail(titre, score, total, lignes, synthese):
    out = [f"StudyBuddy — {titre}", f"Score : {score}/{total} ({score * 100 / total:.0f} %)", ""]
    if synthese:
        out += [synthese, ""]
    out.append("Corrections :")
    for i, l in enumerate(lignes, 1):
        out.append(f"{i}. {'OK' if l['ok'] else 'À revoir'} — {l['question']}")
        out.append(f"   Ta réponse : {l['reponse'] or '(aucune)'} | Bonne réponse : {l['bonne_reponse']}")
        out.append(f"   Référence : {l['reference']}")
    return "\n".join(out)


def _prompt_chat(titre, score, total, lignes):
    ratees = [l for l in lignes if not l["ok"]]
    base = f"Je viens de faire le quiz « {titre} » : {score}/{total}."
    if not ratees:
        return base + " Peux-tu me poser des questions plus difficiles pour aller plus loin ?"
    detail = " ; ".join(f"« {l['question']} » (bonne réponse : {l['bonne_reponse']})" for l in ratees[:5])
    return base + f" Je me suis trompé(e) sur : {detail}. Aide-moi à comprendre mes erreurs."


def _feedback_dans_chat(user, quiz, titre, score, total, lignes):
    """À la fin d'un quiz : le chat s'ouvre avec un feedback encourageant et personnalisé (une seule fois par quiz)."""
    if quiz.get("fb_chat"):
        return
    quiz["fb_chat"] = True
    from chat_widget import ajouter_au_chat
    prenom = user["nom"].split()[0]
    with st.spinner(t("Ton coach prépare ton feedback…")):  # 8 s au plus
        try:
            texte = (ai.feedback_encourageant(prenom, titre, score, total, lignes, langue()) if ai.disponible()
                     else _feedback_simple(prenom, score, total, lignes))
        except ai.AIError:
            texte = _feedback_simple(prenom, score, total, lignes)
    ajouter_au_chat(user, f"Feedback — {titre}"[:60], [("bot", texte, "FEEDBACK")])


def _feedback_simple(prenom, score, total, lignes):
    """Feedback sans IA (secours si Gemini n'est pas disponible)."""
    pct = score * 100 / total
    mot = (t("Excellent travail") if pct >= 80 else t("Bon travail") if pct >= 50 else t("Courage, tu progresses"))
    txt = f"**{mot}, {prenom} !** {t('Tu as obtenu')} **{score}/{total}** ({pct:.0f} %). 🎉\n\n"
    ratees = [l for l in lignes if not l["ok"]]
    if ratees:
        txt += f"**{t('À revoir')} :**\n" + "\n".join(f"- {l['question']} → **{l['bonne_reponse']}**" for l in ratees[:5])
        txt += f"\n\n{t('Relis ces passages puis refais le quiz : chaque essai te rapproche de la réussite 💪')}"
    else:
        txt += t("Aucune erreur : tu maîtrises ce sujet. Passe à un quiz plus difficile !")
    return txt


def _message_explication(l, i):
    debut = t("Je n'ai pas compris la question")
    fin = t("Peux-tu m'expliquer et me donner l'argument ?")
    return f"{debut} {i} : « {l['question']} ». {fin}"


def _expliquer_dans_chat(user, l, i, titre):
    """Bouton « Expliquer dans le chat » : explication + argument + références (liens) dans le chat."""
    from chat_widget import poster_dans_chat
    refs = []
    with st.spinner(t("L'assistant prépare l'explication…")):
        try:
            if ai.disponible():
                texte, refs = ai.expliquer_quiz(l["question"], l["bonne_reponse"], l["reponse"],
                                                l["extrait"], l["titre_cours"], langue())
            else:
                texte = t("Voici le passage du cours à relire :") + (f"\n\n> {l['extrait']}" if l["extrait"] else "")
        except ai.AIError as e:
            st.error(str(e))
            return
    if l["titre_cours"] and l["extrait"]:  # la référence est le cours lui-même
        texte += f"\n\n**📚 {t('Référence')}** — {t('Cours « {titre} »', titre=l['titre_cours'])} :\n> {l['extrait']}"
    else:
        texte = chatbot.avec_references(texte, refs, l["question"])
    poster_dans_chat(user, f"Explication — {titre}"[:60],
                     [("etudiant", _message_explication(l, i), None), ("bot", texte, "REFERENCES")])


def apres_quiz(user, quiz, type_quiz, cours=None):
    """À appeler quand le quiz est terminé (quiz['fini'] vrai), sous le résultat."""
    from chat_widget import ouvrir_chat

    uid, v = user["id"], quiz["v"]
    score, total = quiz["score"], len(quiz["qs"])
    titre = f"{type_quiz} — {cours['titre']}" if cours else type_quiz
    lignes = _lignes(uid, quiz, cours)

    st.write("")
    # ---------------------------------------------------------------- corrections + références + bouton par question
    with st.container(key=f"quiz_corr_{v}"):
        section_title(t("📚 Corrections et références"),
                      t("Un doute ? Le bouton « Expliquer dans le chat » donne l'argument et la source."))
        for i, l in enumerate(lignes, 1):
            with st.expander(f"{'✅' if l['ok'] else '❌'} {i}. {l['question'][:90]}", expanded=not l["ok"]):
                st.markdown(f"**{t('Ta réponse')}** : {l['reponse'] or '—'}  \n**{t('Bonne réponse')}** : {l['bonne_reponse']}")
                st.caption("📚 " + l["reference"])
                if st.button("💬 " + t("Expliquer dans le chat"), key=f"expl_chat_{v}_{i}",
                             type="secondary" if l["ok"] else "primary"):
                    _expliquer_dans_chat(user, l, i, titre)

    # ---------------------------------------------------------------- synthèse
    with st.container(key=f"quiz_synth_{v}"):
        section_title(t("📋 Synthèse du quiz"))
        if st.button(t("✨ Générer la synthèse"), type="primary", key=f"synth_{v}"):
            with st.spinner(t("L'assistant analyse tes réponses…")):
                try:
                    quiz["synthese"] = (ai.synthese_quiz(titre, lignes, langue()) if ai.disponible()
                                        else _synthese_simple(titre, score, total, lignes))
                except ai.AIError as e:
                    st.warning(str(e))
                    quiz["synthese"] = _synthese_simple(titre, score, total, lignes)
        if quiz.get("synthese"):
            st.markdown(quiz["synthese"])
        a, b = st.columns(2)
        with a:
            mailer.bouton_mail(user, f"StudyBuddy — {titre}", _texte_mail(titre, score, total, lignes,
                                                                          quiz.get("synthese", "")),
                               key=f"mail_quiz_{v}")
        if b.button("💬 " + t("En discuter avec le chatbot"), key=f"chat_quiz_{v}"):
            ouvrir_chat(_prompt_chat(titre, score, total, lignes))

    # ---------------------------------------------------------------- feedback de l'étudiant sur le quiz
    with st.container(key=f"quiz_fb_{v}"):
        section_title(t("⭐ Ton avis sur ce quiz"))
        if quiz.get("fb_ok"):
            st.success(t("Merci pour ton feedback ! 💚"))
        else:
            note = st.feedback("stars", key=f"fb_note_{v}")
            com = st.text_area(t("Un commentaire ? (questions trop faciles, trop difficiles, pas claires…)"),
                               key=f"fb_com_{v}", height=80)
            if st.button(t("Envoyer mon feedback"), key=f"fb_send_{v}"):
                if note is None and not com.strip():
                    st.error(t("Donne une note ou écris un commentaire."))
                else:
                    db.save_quiz_feedback(uid, type_quiz, score, total, None if note is None else note + 1, com.strip())
                    quiz["fb_ok"] = True
                    st.rerun()

    # le chat s'ouvre avec le feedback personnalisé : généré en dernier, la page est déjà affichée
    _feedback_dans_chat(user, quiz, titre, score, total, lignes)