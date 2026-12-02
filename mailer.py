"""
mailer.py — Envoi d'e-mails depuis StudyBuddy (synthèse de quiz, réponses du chat…).

Réglages dans .streamlit/secrets.toml (exemple avec Gmail) :
    SMTP_USER = "ton.adresse@gmail.com"
    SMTP_PASSWORD = "mot-de-passe-d-application-16-caracteres"
    # facultatif : SMTP_HOST = "smtp.gmail.com"   SMTP_PORT = 587   SMTP_FROM = "StudyBuddy <ton.adresse@gmail.com>"

Sans ces réglages, l'application propose un lien « mailto: » qui ouvre le logiciel de messagerie de l'étudiant.
"""
import os
import smtplib
import ssl
from email.message import EmailMessage
from urllib.parse import quote

import streamlit as st


class MailError(Exception):
    """Erreur affichable telle quelle à l'étudiant."""


def _secret(nom, defaut=None):
    try:
        return st.secrets.get(nom) or os.environ.get(nom) or defaut
    except Exception:  # pas de fichier secrets.toml
        return os.environ.get(nom, defaut)


def disponible():
    return bool(_secret("SMTP_USER") and _secret("SMTP_PASSWORD"))


def lien_mailto(destinataire, sujet, corps):
    """Lien mailto: de secours (le corps est raccourci : les liens mailto ont une limite de taille)."""
    return f"mailto:{quote(destinataire)}?subject={quote(sujet)}&body={quote(corps[:1500])}"


def lien_gmail(destinataire, sujet, corps):
    """Lien qui ouvre un nouveau message Gmail dans le navigateur (marche sans application de messagerie)."""
    return ("https://mail.google.com/mail/?view=cm&fs=1&to=" + quote(destinataire) + "&su=" + quote(sujet)
            + "&body=" + quote(corps[:1200]))


def envoyer(destinataire, sujet, corps):
    if not disponible():
        raise MailError("L'envoi d'e-mails n'est pas configuré (SMTP_USER / SMTP_PASSWORD).")
    hote, port = _secret("SMTP_HOST", "smtp.gmail.com"), int(_secret("SMTP_PORT", 587))
    expediteur = _secret("SMTP_FROM") or _secret("SMTP_USER")
    msg = EmailMessage()
    msg["Subject"], msg["From"], msg["To"] = sujet, expediteur, destinataire
    msg.set_content(corps)
    try:
        if port == 465:
            with smtplib.SMTP_SSL(hote, port, context=ssl.create_default_context(), timeout=20) as s:
                s.login(_secret("SMTP_USER"), _secret("SMTP_PASSWORD"))
                s.send_message(msg)
        else:
            with smtplib.SMTP(hote, port, timeout=20) as s:
                s.starttls(context=ssl.create_default_context())
                s.login(_secret("SMTP_USER"), _secret("SMTP_PASSWORD"))
                s.send_message(msg)
    except smtplib.SMTPAuthenticationError:
        raise MailError("Connexion refusée par le serveur mail : vérifie SMTP_USER et le mot de passe d'application.")
    except (smtplib.SMTPException, OSError) as e:
        raise MailError(f"L'e-mail n'a pas pu être envoyé : {e}")


def bouton_mail(user, sujet, corps, key, court=False, large=False):
    """Bouton « 📧 Envoyer par mail » : envoie à l'adresse de l'étudiant, ou ouvre un nouveau message Gmail.
    court : seulement l'icône ; large : bouton sur toute la largeur."""
    from i18n import t
    etiquette = "📧" if court else "📧 " + t("Envoyer par mail")
    option = {"width": "stretch"} if large else {}
    if disponible():
        if st.button(etiquette, key=key, help=t("Envoyer par mail") if court else None, **option):
            try:
                envoyer(user["email"], sujet, corps)
                st.toast(t("E-mail envoyé à {email} 📧", email=user["email"]))
            except MailError as e:
                st.error(str(e))
    else:
        st.link_button(etiquette, lien_gmail(user["email"], sujet, corps),
                       help=t("Ouvrir dans Gmail") if court else None, **option)