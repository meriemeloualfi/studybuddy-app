"""
database.py — Base de données SQLite de StudyBuddy.

Toutes les opérations sur la base passent par ce fichier :
comptes, cours, flashcards, quiz, sessions d'étude, planning, notes et moyennes.
"""
import hashlib
import hmac
import os
import sqlite3
from datetime import date, datetime, timedelta

DB_PATH = "studybuddy.db"  # le fichier de la base, créé automatiquement

# Intervalles de révision (en jours) pour chaque boîte de Leitner
LEITNER = {1: 0, 2: 1, 3: 3, 4: 7, 5: 15}


# ---------------------------------------------------------------------------
# 1. Connexion
# ---------------------------------------------------------------------------
def get_conn():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row          # accès aux colonnes par leur nom
    conn.execute("PRAGMA foreign_keys = ON")  # active les liens entre tables
    return conn


def _all(sql, params=()):
    conn = get_conn()
    rows = conn.execute(sql, params).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def _one(sql, params=()):
    conn = get_conn()
    row = conn.execute(sql, params).fetchone()
    conn.close()
    return dict(row) if row else None


def _run(sql, params=()):
    conn = get_conn()
    try:
        cur = conn.execute(sql, params)
        conn.commit()
        return cur.lastrowid
    finally:
        conn.close()  # toujours fermer, même en cas d'erreur (sinon la base reste verrouillée)


# ---------------------------------------------------------------------------
# 2. Création des tables (appelée au démarrage de l'application)
# ---------------------------------------------------------------------------
def init_db():
    conn = get_conn()
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS users (
            id               INTEGER PRIMARY KEY AUTOINCREMENT,
            nom              TEXT NOT NULL,
            email            TEXT NOT NULL UNIQUE,
            niveau           TEXT NOT NULL,
            mot_de_passe     TEXT NOT NULL,
            date_inscription TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS courses (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id     INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            titre       TEXT NOT NULL,
            matiere     TEXT NOT NULL,
            nom_fichier TEXT,
            contenu     TEXT NOT NULL,
            date_ajout  TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS quiz_results (
            id        INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id   INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            course_id INTEGER REFERENCES courses(id) ON DELETE SET NULL,
            score     INTEGER NOT NULL,
            total     INTEGER NOT NULL,
            date      TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS messages (
            id        INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id   INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            course_id INTEGER REFERENCES courses(id) ON DELETE SET NULL,
            role      TEXT NOT NULL CHECK (role IN ('etudiant', 'bot')),
            texte     TEXT NOT NULL,
            date      TEXT NOT NULL
        );

        -- Assistant IA : conversations et messages (historique du chat)
        CREATE TABLE IF NOT EXISTS chat_conversations (
            id      INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            titre   TEXT NOT NULL,
            fichier TEXT,
            date    TEXT NOT NULL,
            maj     TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS chat_messages (
            id      INTEGER PRIMARY KEY AUTOINCREMENT,
            conv_id INTEGER NOT NULL REFERENCES chat_conversations(id) ON DELETE CASCADE,
            role    TEXT NOT NULL CHECK (role IN ('etudiant', 'bot')),
            texte   TEXT NOT NULL,
            mode    TEXT,
            date    TEXT NOT NULL
        );

        -- Jetons « rester connecté » (le navigateur garde le jeton, la base seulement son empreinte)
        CREATE TABLE IF NOT EXISTS login_tokens (
            token_hash TEXT PRIMARY KEY,
            user_id    INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            expires    TEXT NOT NULL
        );

        -- Cours envoyés au chatbot (indexés dans Pinecone par le workflow n8n d'ingestion)
        CREATE TABLE IF NOT EXISTS course_index (
            course_id   INTEGER PRIMARY KEY REFERENCES courses(id) ON DELETE CASCADE,
            user_id     INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            nom_fichier TEXT NOT NULL,
            date        TEXT NOT NULL
        );

        -- Feedback donné par l'étudiant après un quiz
        CREATE TABLE IF NOT EXISTS quiz_feedback (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id     INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            type_quiz   TEXT NOT NULL,
            score       INTEGER NOT NULL,
            total       INTEGER NOT NULL,
            note        INTEGER,
            commentaire TEXT,
            date        TEXT NOT NULL
        );

        -- Flashcards avec répétition espacée (système de Leitner, boîtes 1 à 5)
        CREATE TABLE IF NOT EXISTS flashcards (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id     INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            course_id   INTEGER REFERENCES courses(id) ON DELETE SET NULL,
            matiere     TEXT NOT NULL,
            recto       TEXT NOT NULL,
            verso       TEXT NOT NULL,
            boite       INTEGER NOT NULL DEFAULT 1,
            a_reviser   TEXT NOT NULL,
            date_ajout  TEXT NOT NULL
        );

        -- Sessions de travail (minuteur Pomodoro ou saisie manuelle)
        CREATE TABLE IF NOT EXISTS study_sessions (
            id       INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id  INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            matiere  TEXT NOT NULL,
            minutes  INTEGER NOT NULL,
            jour     TEXT NOT NULL
        );

        -- Planning : tâches / devoirs
        CREATE TABLE IF NOT EXISTS tasks (
            id        INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id   INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            titre     TEXT NOT NULL,
            matiere   TEXT NOT NULL,
            echeance  TEXT,
            priorite  TEXT NOT NULL DEFAULT 'Moyenne',
            fait      INTEGER NOT NULL DEFAULT 0
        );

        -- Planning : examens à venir
        CREATE TABLE IF NOT EXISTS exams (
            id       INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id  INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            titre    TEXT NOT NULL,
            matiere  TEXT NOT NULL,
            jour     TEXT NOT NULL
        );

        -- Emploi du temps hebdomadaire
        CREATE TABLE IF NOT EXISTS timetable (
            id       INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id  INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            jour     INTEGER NOT NULL,          -- 0 = lundi … 6 = dimanche
            debut    TEXT NOT NULL,
            fin      TEXT NOT NULL,
            matiere  TEXT NOT NULL,
            salle    TEXT
        );

        -- Notes rapides (post-it)
        CREATE TABLE IF NOT EXISTS notes (
            id       INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id  INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            titre    TEXT NOT NULL,
            contenu  TEXT NOT NULL,
            couleur  TEXT NOT NULL,
            epingle  INTEGER NOT NULL DEFAULT 0,
            date     TEXT NOT NULL
        );

        -- Notes de révision d'un cours, générées par l'IA puis modifiables
        CREATE TABLE IF NOT EXISTS course_notes (
            course_id INTEGER PRIMARY KEY REFERENCES courses(id) ON DELETE CASCADE,
            user_id   INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            contenu   TEXT NOT NULL,
            langue    TEXT NOT NULL DEFAULT 'fr',
            date_maj  TEXT NOT NULL
        );

        -- Notes obtenues, pour le calculateur de moyenne
        CREATE TABLE IF NOT EXISTS grades (
            id       INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id  INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            matiere  TEXT NOT NULL,
            libelle  TEXT NOT NULL,
            note     REAL NOT NULL,
            sur      REAL NOT NULL DEFAULT 20,
            coef     REAL NOT NULL DEFAULT 1
        );
        """
    )
    # Colonnes ajoutées après la première version (migration douce)
    cols = {r["name"] for r in conn.execute("PRAGMA table_info(users)")}
    if "objectif_minutes" not in cols:
        conn.execute("ALTER TABLE users ADD COLUMN objectif_minutes INTEGER NOT NULL DEFAULT 600")
    if "avatar" not in cols:
        conn.execute("ALTER TABLE users ADD COLUMN avatar TEXT NOT NULL DEFAULT '🦊'")
    if "langue" not in cols:
        conn.execute("ALTER TABLE users ADD COLUMN langue TEXT NOT NULL DEFAULT 'fr'")
    conn.commit()
    conn.close()


def _now():
    return datetime.now().strftime("%Y-%m-%d %H:%M")


def _today():
    return date.today().isoformat()


# ---------------------------------------------------------------------------
# 3. Mots de passe : on ne stocke JAMAIS le mot de passe en clair
# ---------------------------------------------------------------------------
def hash_password(password: str) -> str:
    salt = os.urandom(16)
    h = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 100_000)
    return salt.hex() + "$" + h.hex()


def verify_password(password: str, stored: str) -> bool:
    salt_hex, hash_hex = stored.split("$")
    h = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt_hex), 100_000)
    return hmac.compare_digest(h.hex(), hash_hex)


# ---------------------------------------------------------------------------
# 4. Utilisateurs
# ---------------------------------------------------------------------------
def get_user(user_id):
    return _one("SELECT * FROM users WHERE id = ?", (user_id,))


def create_user(nom, email, niveau, password, langue="fr"):
    """Renvoie (True, user) si le compte est créé, sinon (False, message d'erreur)."""
    try:
        uid = _run(
            "INSERT INTO users (nom, email, niveau, mot_de_passe, date_inscription, langue) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (nom, email.lower(), niveau, hash_password(password), _now(), langue),
        )
        return True, get_user(uid)
    except sqlite3.IntegrityError:
        return False, "Un compte existe déjà avec cet e-mail."


def check_login(email, password):
    """Renvoie l'utilisateur si l'e-mail et le mot de passe sont corrects, sinon None."""
    user = _one("SELECT * FROM users WHERE email = ?", (email.lower(),))
    if user and verify_password(password, user["mot_de_passe"]):
        return user
    return None


def update_user(user_id, nom, niveau, objectif_minutes, avatar, langue):
    _run("UPDATE users SET nom = ?, niveau = ?, objectif_minutes = ?, avatar = ?, langue = ? WHERE id = ?",
         (nom, niveau, objectif_minutes, avatar, langue, user_id))
    return get_user(user_id)


def set_language(user_id, langue):
    _run("UPDATE users SET langue = ? WHERE id = ?", (langue, user_id))


def change_password(user_id, ancien, nouveau):
    user = get_user(user_id)
    if not verify_password(ancien, user["mot_de_passe"]):
        return False
    _run("UPDATE users SET mot_de_passe = ? WHERE id = ?", (hash_password(nouveau), user_id))
    return True


def delete_user(user_id):
    _run("DELETE FROM users WHERE id = ?", (user_id,))


# ---------------------------------------------------------------------------
# 5. Cours
# ---------------------------------------------------------------------------
def add_course(user_id, titre, matiere, nom_fichier, contenu):
    return _run(
        "INSERT INTO courses (user_id, titre, matiere, nom_fichier, contenu, date_ajout) "
        "VALUES (?, ?, ?, ?, ?, ?)",
        (user_id, titre, matiere, nom_fichier, contenu, _now()),
    )


def get_courses(user_id, matiere=None, recherche=""):
    sql = "SELECT * FROM courses WHERE user_id = ?"
    params = [user_id]
    if matiere and matiere != "Toutes":
        sql += " AND matiere = ?"
        params.append(matiere)
    if recherche:
        sql += " AND (titre LIKE ? OR contenu LIKE ?)"
        params += [f"%{recherche}%", f"%{recherche}%"]
    return _all(sql + " ORDER BY id DESC", params)


def get_course(course_id, user_id):
    return _one("SELECT * FROM courses WHERE id = ? AND user_id = ?", (course_id, user_id))


def delete_course(course_id, user_id):
    _run("DELETE FROM courses WHERE id = ? AND user_id = ?", (course_id, user_id))


# ---------------------------------------------------------------------------
# 6. Flashcards (répétition espacée)
# ---------------------------------------------------------------------------
def get_course_notes(course_id, user_id):
    return _one("SELECT * FROM course_notes WHERE course_id = ? AND user_id = ?", (course_id, user_id))


def save_course_notes(course_id, user_id, contenu, langue):
    _run("INSERT INTO course_notes (course_id, user_id, contenu, langue, date_maj) VALUES (?, ?, ?, ?, ?) "
         "ON CONFLICT(course_id) DO UPDATE SET contenu = excluded.contenu, langue = excluded.langue, "
         "date_maj = excluded.date_maj",
         (course_id, user_id, contenu, langue, _now()))


def add_flashcard(user_id, matiere, recto, verso, course_id=None):
    _run(
        "INSERT INTO flashcards (user_id, course_id, matiere, recto, verso, boite, a_reviser, date_ajout) "
        "VALUES (?, ?, ?, ?, ?, 1, ?, ?)",
        (user_id, course_id, matiere, recto, verso, _today(), _now()),
    )


def create_login_token(user_id, jours=30):
    """Crée un jeton « rester connecté » valable `jours` jours. Renvoie le jeton ; la base n'en garde que l'empreinte SHA-256."""
    import hashlib
    import secrets
    from datetime import datetime, timedelta
    jeton = secrets.token_urlsafe(32)
    _run("INSERT INTO login_tokens (token_hash, user_id, expires) VALUES (?, ?, ?)",
         (hashlib.sha256(jeton.encode()).hexdigest(), user_id, (datetime.now() + timedelta(days=jours)).strftime("%Y-%m-%d %H:%M")))
    return jeton


def user_from_token(jeton):
    """L'étudiant correspondant à un jeton valide, sinon None."""
    import hashlib
    if not jeton:
        return None
    ligne = _one("SELECT user_id, expires FROM login_tokens WHERE token_hash = ?", (hashlib.sha256(jeton.encode()).hexdigest(),))
    if not ligne or ligne["expires"] < _now():
        return None
    return get_user(ligne["user_id"])


def delete_login_token(jeton):
    import hashlib
    if jeton:
        _run("DELETE FROM login_tokens WHERE token_hash = ?", (hashlib.sha256(jeton.encode()).hexdigest(),))


def get_custom_subjects(user_id):
    """Toutes les matières déjà utilisées par l'étudiant (cours, flashcards, tâches, examens, emploi du temps, notes)."""
    vues = set()
    for table in ("courses", "flashcards", "tasks", "exams", "timetable", "grades"):
        for ligne in _all(f"SELECT DISTINCT matiere FROM {table} WHERE user_id = ?", (user_id,)):
            if ligne["matiere"]:
                vues.add(ligne["matiere"])
    return sorted(vues, key=str.lower)


def get_flashcards(user_id, matiere=None):
    if matiere and matiere != "Toutes":
        return _all("SELECT * FROM flashcards WHERE user_id = ? AND matiere = ? ORDER BY id DESC",
                    (user_id, matiere))
    return _all("SELECT * FROM flashcards WHERE user_id = ? ORDER BY id DESC", (user_id,))


def get_due_flashcards(user_id, matiere=None):
    sql = "SELECT * FROM flashcards WHERE user_id = ? AND a_reviser <= ?"
    params = [user_id, _today()]
    if matiere and matiere != "Toutes":
        sql += " AND matiere = ?"
        params.append(matiere)
    return _all(sql + " ORDER BY boite, id", params)


def review_flashcard(card_id, user_id, connue):
    """Carte connue → boîte suivante ; carte ratée → retour en boîte 1."""
    card = _one("SELECT boite FROM flashcards WHERE id = ? AND user_id = ?", (card_id, user_id))
    if not card:
        return
    boite = min(card["boite"] + 1, 5) if connue else 1
    prochaine = (date.today() + timedelta(days=LEITNER[boite])).isoformat()
    _run("UPDATE flashcards SET boite = ?, a_reviser = ? WHERE id = ?", (boite, prochaine, card_id))


def delete_flashcard(card_id, user_id):
    _run("DELETE FROM flashcards WHERE id = ? AND user_id = ?", (card_id, user_id))


# ---------------------------------------------------------------------------
# 7. Quiz
# ---------------------------------------------------------------------------
def save_quiz_result(user_id, score, total, course_id=None):
    _run("INSERT INTO quiz_results (user_id, course_id, score, total, date) VALUES (?, ?, ?, ?, ?)",
         (user_id, course_id, score, total, _now()))


def get_quiz_results(user_id):
    return _all(
        "SELECT q.*, c.titre AS cours FROM quiz_results q "
        "LEFT JOIN courses c ON c.id = q.course_id WHERE q.user_id = ? ORDER BY q.id",
        (user_id,),
    )


def set_course_indexed(course_id, user_id, nom_fichier):
    _run("INSERT OR REPLACE INTO course_index (course_id, user_id, nom_fichier, date) VALUES (?, ?, ?, ?)",
         (course_id, user_id, nom_fichier, _now()))


def get_course_index(course_id, user_id):
    return _one("SELECT * FROM course_index WHERE course_id = ? AND user_id = ?", (course_id, user_id))


def get_course_by_index(nom_fichier, user_id):
    """Le cours (texte compris) correspondant à un fichier indexé pour le chat."""
    return _one("SELECT c.* FROM course_index i JOIN courses c ON c.id = i.course_id "
                "WHERE i.nom_fichier = ? AND i.user_id = ?", (nom_fichier, user_id))


def delete_course_index(course_id, user_id):
    _run("DELETE FROM course_index WHERE course_id = ? AND user_id = ?", (course_id, user_id))


def get_indexed_courses(user_id):
    return _all("SELECT i.nom_fichier, c.titre FROM course_index i JOIN courses c ON c.id = i.course_id "
                "WHERE i.user_id = ? ORDER BY i.date DESC", (user_id,))


def save_quiz_feedback(user_id, type_quiz, score, total, note, commentaire=""):
    _run("INSERT INTO quiz_feedback (user_id, type_quiz, score, total, note, commentaire, date) "
         "VALUES (?, ?, ?, ?, ?, ?, ?)", (user_id, type_quiz, score, total, note, commentaire, _now()))


def get_quiz_feedbacks(user_id):
    return _all("SELECT * FROM quiz_feedback WHERE user_id = ? ORDER BY id DESC", (user_id,))


# ---------------------------------------------------------------------------
# 7 bis. Assistant IA : historique des conversations
# ---------------------------------------------------------------------------
def create_conversation(user_id, titre, fichier=""):
    return _run("INSERT INTO chat_conversations (user_id, titre, fichier, date, maj) VALUES (?, ?, ?, ?, ?)",
                (user_id, titre[:60], fichier, _now(), _now()))


def get_conversations(user_id):
    return _all("SELECT * FROM chat_conversations WHERE user_id = ? ORDER BY maj DESC, id DESC", (user_id,))


def get_conversation(conv_id, user_id):
    return _one("SELECT * FROM chat_conversations WHERE id = ? AND user_id = ?", (conv_id, user_id))


def delete_conversation(conv_id, user_id):
    _run("DELETE FROM chat_conversations WHERE id = ? AND user_id = ?", (conv_id, user_id))


def add_chat_message(conv_id, role, texte, mode=None):
    _run("INSERT INTO chat_messages (conv_id, role, texte, mode, date) VALUES (?, ?, ?, ?, ?)",
         (conv_id, role, texte, mode, _now()))
    _run("UPDATE chat_conversations SET maj = ? WHERE id = ?", (_now(), conv_id))


def get_chat_messages(conv_id, user_id):
    return _all(
        "SELECT m.* FROM chat_messages m JOIN chat_conversations c ON c.id = m.conv_id "
        "WHERE m.conv_id = ? AND c.user_id = ? ORDER BY m.id", (conv_id, user_id))


# ---------------------------------------------------------------------------
# 8. Sessions d'étude
# ---------------------------------------------------------------------------
def add_session(user_id, matiere, minutes, jour=None):
    _run("INSERT INTO study_sessions (user_id, matiere, minutes, jour) VALUES (?, ?, ?, ?)",
         (user_id, matiere, minutes, jour or _today()))


def get_sessions(user_id, depuis=None):
    if depuis:
        return _all("SELECT * FROM study_sessions WHERE user_id = ? AND jour >= ? ORDER BY jour",
                    (user_id, depuis))
    return _all("SELECT * FROM study_sessions WHERE user_id = ? ORDER BY jour", (user_id,))


def get_streak(user_id):
    """Nombre de jours consécutifs (jusqu'à aujourd'hui ou hier) avec au moins une session."""
    jours = {r["jour"] for r in _all("SELECT DISTINCT jour FROM study_sessions WHERE user_id = ?",
                                     (user_id,))}
    d = date.today()
    if d.isoformat() not in jours:
        d -= timedelta(days=1)
    streak = 0
    while d.isoformat() in jours:
        streak += 1
        d -= timedelta(days=1)
    return streak


# ---------------------------------------------------------------------------
# 9. Planning : tâches, examens, emploi du temps
# ---------------------------------------------------------------------------
def add_task(user_id, titre, matiere, echeance, priorite):
    _run("INSERT INTO tasks (user_id, titre, matiere, echeance, priorite) VALUES (?, ?, ?, ?, ?)",
         (user_id, titre, matiere, echeance, priorite))


def get_tasks(user_id):
    return _all(
        "SELECT * FROM tasks WHERE user_id = ? ORDER BY fait, "
        "CASE WHEN echeance IS NULL THEN 1 ELSE 0 END, echeance, "
        "CASE priorite WHEN 'Haute' THEN 0 WHEN 'Moyenne' THEN 1 ELSE 2 END",
        (user_id,),
    )


def toggle_task(task_id, user_id):
    _run("UPDATE tasks SET fait = 1 - fait WHERE id = ? AND user_id = ?", (task_id, user_id))


def delete_task(task_id, user_id):
    _run("DELETE FROM tasks WHERE id = ? AND user_id = ?", (task_id, user_id))


def add_exam(user_id, titre, matiere, jour):
    _run("INSERT INTO exams (user_id, titre, matiere, jour) VALUES (?, ?, ?, ?)",
         (user_id, titre, matiere, jour))


def get_exams(user_id, a_venir=True):
    if a_venir:
        return _all("SELECT * FROM exams WHERE user_id = ? AND jour >= ? ORDER BY jour",
                    (user_id, _today()))
    return _all("SELECT * FROM exams WHERE user_id = ? ORDER BY jour", (user_id,))


def delete_exam(exam_id, user_id):
    _run("DELETE FROM exams WHERE id = ? AND user_id = ?", (exam_id, user_id))


def add_slot(user_id, jour, debut, fin, matiere, salle):
    _run("INSERT INTO timetable (user_id, jour, debut, fin, matiere, salle) VALUES (?, ?, ?, ?, ?, ?)",
         (user_id, jour, debut, fin, matiere, salle))


def get_timetable(user_id):
    return _all("SELECT * FROM timetable WHERE user_id = ? ORDER BY jour, debut", (user_id,))


def delete_slot(slot_id, user_id):
    _run("DELETE FROM timetable WHERE id = ? AND user_id = ?", (slot_id, user_id))


# ---------------------------------------------------------------------------
# 10. Notes rapides
# ---------------------------------------------------------------------------
def add_note(user_id, titre, contenu, couleur):
    _run("INSERT INTO notes (user_id, titre, contenu, couleur, date) VALUES (?, ?, ?, ?, ?)",
         (user_id, titre, contenu, couleur, _now()))


def get_notes(user_id, recherche=""):
    if recherche:
        return _all("SELECT * FROM notes WHERE user_id = ? AND (titre LIKE ? OR contenu LIKE ?) "
                    "ORDER BY epingle DESC, id DESC",
                    (user_id, f"%{recherche}%", f"%{recherche}%"))
    return _all("SELECT * FROM notes WHERE user_id = ? ORDER BY epingle DESC, id DESC", (user_id,))


def toggle_pin(note_id, user_id):
    _run("UPDATE notes SET epingle = 1 - epingle WHERE id = ? AND user_id = ?", (note_id, user_id))


def delete_note(note_id, user_id):
    _run("DELETE FROM notes WHERE id = ? AND user_id = ?", (note_id, user_id))


# ---------------------------------------------------------------------------
# 11. Notes obtenues (calculateur de moyenne)
# ---------------------------------------------------------------------------
def add_grade(user_id, matiere, libelle, note, sur, coef):
    _run("INSERT INTO grades (user_id, matiere, libelle, note, sur, coef) VALUES (?, ?, ?, ?, ?, ?)",
         (user_id, matiere, libelle, note, sur, coef))


def get_grades(user_id):
    return _all("SELECT * FROM grades WHERE user_id = ? ORDER BY matiere, id", (user_id,))


def delete_grade(grade_id, user_id):
    _run("DELETE FROM grades WHERE id = ? AND user_id = ?", (grade_id, user_id))


# ---------------------------------------------------------------------------
# 12. Statistiques du tableau de bord
# ---------------------------------------------------------------------------
def get_stats(user_id):
    conn = get_conn()
    one = lambda sql, p=(user_id,): conn.execute(sql, p).fetchone()  # noqa: E731
    nb_cours = one("SELECT COUNT(*) FROM courses WHERE user_id = ?")[0]
    nb_matieres = one("SELECT COUNT(DISTINCT matiere) FROM courses WHERE user_id = ?")[0]
    quiz = one("SELECT COUNT(*), AVG(score * 100.0 / total) FROM quiz_results WHERE user_id = ?")
    cartes = one("SELECT COUNT(*) FROM flashcards WHERE user_id = ?")[0]
    a_reviser = one("SELECT COUNT(*) FROM flashcards WHERE user_id = ? AND a_reviser <= ?",
                    (user_id, _today()))[0]
    maitrisees = one("SELECT COUNT(*) FROM flashcards WHERE user_id = ? AND boite >= 4")[0]
    lundi = (date.today() - timedelta(days=date.today().weekday())).isoformat()
    semaine = one("SELECT COALESCE(SUM(minutes), 0) FROM study_sessions WHERE user_id = ? AND jour >= ?",
                  (user_id, lundi))[0]
    aujourdhui = one("SELECT COALESCE(SUM(minutes), 0) FROM study_sessions WHERE user_id = ? AND jour = ?",
                     (user_id, _today()))[0]
    total_min = one("SELECT COALESCE(SUM(minutes), 0) FROM study_sessions WHERE user_id = ?")[0]
    taches = one("SELECT COUNT(*), COALESCE(SUM(fait), 0) FROM tasks WHERE user_id = ?")
    conn.close()
    return {
        "cours": nb_cours,
        "matieres": nb_matieres,
        "quiz": quiz[0],
        "score_moyen": round(quiz[1]) if quiz[1] is not None else None,
        "cartes": cartes,
        "a_reviser": a_reviser,
        "maitrisees": maitrisees,
        "minutes_semaine": semaine,
        "minutes_jour": aujourdhui,
        "minutes_total": total_min,
        "taches": taches[0],
        "taches_faites": taches[1],
        "streak": get_streak(user_id),
    }


# ---------------------------------------------------------------------------
# Les cours déjà enregistrés avec des accents cassés sont réparés à la lecture
# ---------------------------------------------------------------------------
from texte_propre import nettoyer as _nettoyer_texte


def _propre_cours(c):
    if c and c.get("contenu"):
        c = dict(c)
        c["contenu"] = _nettoyer_texte(c["contenu"])
    return c


_get_course_brut = get_course
_get_course_by_index_brut = get_course_by_index
_get_courses_brut = get_courses


def get_course(*args, **kwargs):
    return _propre_cours(_get_course_brut(*args, **kwargs))


def get_course_by_index(*args, **kwargs):
    return _propre_cours(_get_course_by_index_brut(*args, **kwargs))


def get_courses(*args, **kwargs):
    return [_propre_cours(c) for c in _get_courses_brut(*args, **kwargs)]