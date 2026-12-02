# 🎓 StudyBuddy

**StudyBuddy** est une plateforme de révision tout-en-un : l'étudiant range ses cours, génère des notes, des flashcards et des quiz, planifie ses examens, suit ses progrès et révise avec un **assistant IA** qui répond à partir de ses propres cours.

Projet réalisé par **EL OUALFI Meriem** — EMSI, 5ᵉ année Ingénierie Intelligence Artificielle & Data Science.

---

## ✨ Fonctionnalités

### Étudier
- **Bibliothèque de cours** : import de PDF, Word, PowerPoint, texte ou images, classés par matière (matières personnalisées via « Autre »).
- **Notes de révision** : titres, idées clés et termes importants en gras, générés à partir du cours.
- **Résumé et mots-clés** de chaque cours.
- **Flashcards** avec répétition espacée (méthode de Leitner) : création manuelle, import rapide ou génération.
- **Quiz** : QCM depuis les flashcards et quiz à trous depuis un cours, avec historique des scores.

### Après chaque quiz
- Corrections détaillées avec la **référence dans le cours** pour chaque question.
- Bouton **« Expliquer dans le chat »** sur chaque question : explication, argument et sources.
- **Synthèse du quiz**, envoi par e-mail et avis de l'étudiant (étoiles + commentaire).
- **Feedback personnalisé et encourageant** affiché automatiquement dans le chat.

### Organiser
- **Minuteur Pomodoro** avec sessions enregistrées.
- **Planning** : tâches, emploi du temps, examens avec compte à rebours.
- **Calculateur de moyenne** pondérée et note à viser.
- **Notes rapides**, **statistiques**, série de jours d'étude.
- Interface en **français, anglais et arabe**.

### 🤖 Assistant IA (chat)
- **Modes** : dialogue socratique, quiz, résumé, évaluation d'une réponse (workflow n8n + RAG).
- **Cours ajoutés indexés automatiquement** : l'étudiant pose la question qu'il veut sur son cours.
- **Résumé complet du cours** : l'assistant lit tout le texte du cours, pas seulement quelques passages.
- **Sans support de cours** : réponse avec **références cliquables** (Wikipédia, Google) et liens « pour aller plus loin ».
- **Liens vers les pages** de l'application depuis les réponses, **historique** des conversations, **envoi par e-mail**.
- Correction d'un quiz posé dans le chat (réponses du type `1B 2A 3C 4D 5B`).
- La réponse se calcule en arrière-plan : on peut fermer le chat pendant l'attente.

---

## 🧱 Architecture

```
┌──────────────────────┐        ┌───────────────────────────────┐
│  Application Streamlit│  HTTP  │  n8n (workflows)               │
│  (Python, SQLite)     │ ─────► │  • Study-Buddy-V3-RAG-CLEAN    │
│                       │        │  • RAG - Ingestion Multi-Format│
└──────────┬───────────┘        └───────┬───────────────┬───────┘
           │ API                         │ embeddings    │ vecteurs
           ▼                             ▼               ▼
   Gemini (google-genai)         Gemini embeddings   Pinecone (studybuddy-index)
   résumés, quiz, feedback       (gemini-embedding)   un espace de noms par cours
```

- **Application** : Streamlit, base **SQLite** (créée automatiquement au premier lancement).
- **IA directe** : API Gemini pour les notes, résumés complets, explications, synthèses et feedback.
- **Workflow de chat** (`Study-Buddy-V3-RAG-CLEAN`) : webhook → routeur → 4 agents (socratique, quiz, résumé, évaluation) avec recherche dans Pinecone, envoi fiche par Gmail et enregistrement des scores dans Google Sheets.
- **Workflow d'ingestion** (`RAG - Ingestion Multi-Format`) : reçoit un cours, extrait le texte (PDF, Word, PowerPoint, images par OCR, TXT), le découpe (500 caractères, chevauchement 50) et le stocke dans Pinecone.

---

## 📁 Structure du projet

```
studybuddy/
├── app.py                 # point d'entrée Streamlit (navigation, pages)
├── ui.py                  # composants d'interface, matières, navigation
├── style.py               # styles CSS de l'application
├── i18n.py                # traductions FR / EN / AR
├── database.py            # base SQLite (utilisateurs, cours, flashcards, quiz, chat…)
├── file_reader.py         # lecture des PDF, Word, PowerPoint, texte, images
├── study_tools.py         # résumés, mots-clés, flashcards, quiz (outils sans IA)
├── ai.py                  # appels à Gemini, références, résumé complet, feedback
├── chatbot.py             # connexion au workflow n8n, indexation des cours
├── chat_widget.py         # fenêtre de chat flottante
├── quiz_extras.py         # corrections, explications, synthèse et feedback de quiz
├── mailer.py              # envoi d'e-mails (SMTP ou ouverture de Gmail)
├── pomodoro.html          # minuteur Pomodoro
├── views/                 # pages : public, dashboard, courses, revision, organize, progress
├── .streamlit/
│   ├── config.toml        # thème
│   └── secrets.toml.example   # modèle de configuration (sans clés)
├── test_gemini.py         # diagnostic de la clé Gemini
└── requirements.txt
```

---

## 🚀 Installation en local

**Prérequis** : Python 3.10 ou plus récent.

```bash
git clone https://github.com/meriemeloualfi/studybuddy-app.git
cd studybuddy-app
python -m venv .venv
.venv\Scripts\activate        # Windows (sous Linux/macOS : source .venv/bin/activate)
pip install -r requirements.txt
```

Crée le fichier `.streamlit/secrets.toml` à partir du modèle `.streamlit/secrets.toml.example` (voir ci-dessous), puis :

```bash
streamlit run app.py
```

L'application s'ouvre sur http://localhost:8501.

---

## 🔐 Configuration (`.streamlit/secrets.toml`)

```toml
GEMINI_API_KEY = "ta-cle-gemini"            # obligatoire (aistudio.google.com)
GEMINI_MODEL = "gemini-3.5-flash"           # facultatif : modèle essayé en premier

N8N_WEBHOOK_URL = "https://ton-compte.app.n8n.cloud/webhook/study-buddy"       # chat
N8N_UPLOAD_URL  = "https://ton-compte.app.n8n.cloud/webhook/rag-ingestion"     # indexation des cours

# Envoi automatique d'e-mails (facultatif — sinon le bouton ouvre Gmail)
SMTP_USER = "ton.adresse@gmail.com"
SMTP_PASSWORD = "mot-de-passe-d-application"
```

> ⚠️ Ne publie **jamais** `secrets.toml` ni `studybuddy.db` (ils sont exclus par `.gitignore`).

---

## 🔄 Workflows n8n

1. Importe les deux workflows dans n8n (*Import from file*) et publie-les.
2. Crée les credentials : **Google Gemini (PaLM) API** (modèles d'embeddings), **Pinecone** (index `studybuddy-index`), **Gmail** et **Google Sheets** (feuille avec un onglet `Résultats`), ainsi que les modèles de chat des agents.
3. Copie les **Production URL** des deux nœuds Webhook dans `N8N_WEBHOOK_URL` et `N8N_UPLOAD_URL`.
4. Le même modèle d'embeddings doit être utilisé à l'indexation et à la recherche.

---

## ☁️ Déploiement (Streamlit Community Cloud)

1. Pousse le projet sur GitHub (sans `secrets.toml` ni `*.db`).
2. Sur [share.streamlit.io](https://share.streamlit.io) : **Create app** → dépôt, branche `main`, fichier `app.py`.
3. Dans **Advanced settings → Secrets**, colle le contenu de `secrets.toml`.
4. **Deploy**.

---

## ⚠️ Limites connues

- Sur Streamlit Community Cloud, la base SQLite est recréée au redémarrage : les données ne sont pas permanentes (une base externe serait nécessaire pour la production).
- L'API Gemini gratuite a des limites d'utilisation ; l'assistant affiche un message d'attente si elles sont atteintes.
- Le chat sur un cours dépend de n8n, de Pinecone et des credentials associés.

---

## 🛠️ Technologies

Python · Streamlit · SQLite · Google Gemini (`google-genai`) · n8n · Pinecone · RAG · pandas · Altair · pypdf · python-docx · python-pptx

---

## 📄 Licence

Projet pédagogique réalisé dans le cadre d'un cursus à l'EMSI.