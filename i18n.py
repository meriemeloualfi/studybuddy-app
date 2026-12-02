"""
i18n.py — Traductions de StudyBuddy : français, anglais et arabe.

Le texte français sert de clé :  t("Mes cours")  renvoie  "My courses"  en anglais.
Pour les textes avec des valeurs :  t("{n} quiz", n=3).
Un texte absent du dictionnaire TR reste affiché en français.
"""
from datetime import date

import streamlit as st

LANGUES = {"fr": "Français", "en": "English", "ar": "العربية"}
LANGUES_COURTES = {"fr": "FR", "en": "EN", "ar": "عربي"}


def langue():
    return st.session_state.get("lang", "fr")


def is_rtl():
    """L'arabe se lit de droite à gauche."""
    return langue() == "ar"


def t(texte, **valeurs):
    lang = langue()
    if lang != "fr" and texte in TR:
        texte = TR[texte][0 if lang == "en" else 1]
    return texte.format(**valeurs) if valeurs else texte


def lang_switcher(key, on_change=None):
    """Petit sélecteur FR / EN / عربي. `on_change(langue)` sert à enregistrer le choix en base."""
    st.session_state[key] = langue()

    def _changer():
        choix = st.session_state[key]
        if choix:
            st.session_state.lang = choix
            if on_change:
                on_change(choix)

    st.segmented_control("Langue / Language / اللغة", list(LANGUES), format_func=LANGUES_COURTES.get,
                         key=key, on_change=_changer, label_visibility="collapsed", width="stretch")


# ---------------------------------------------------------------------------
# Dates
# ---------------------------------------------------------------------------
JOURS = {
    "fr": ["lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"],
    "en": ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"],
    "ar": ["الاثنين", "الثلاثاء", "الأربعاء", "الخميس", "الجمعة", "السبت", "الأحد"],
}
MOIS = {
    "fr": ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août",
           "septembre", "octobre", "novembre", "décembre"],
    "en": ["January", "February", "March", "April", "May", "June", "July", "August",
           "September", "October", "November", "December"],
    "ar": ["يناير", "فبراير", "مارس", "أبريل", "مايو", "يونيو", "يوليو", "أغسطس",
           "سبتمبر", "أكتوبر", "نوفمبر", "ديسمبر"],
}


def jour_long(i):
    return JOURS[langue()][i].capitalize()


def jour_court(i):
    nom = JOURS[langue()][i]
    return nom if langue() == "ar" else nom[:3].capitalize()


def date_longue(d=None):
    d = d or date.today()
    lang = langue()
    if lang == "en":
        return f"{JOURS['en'][d.weekday()]}, {MOIS['en'][d.month - 1]} {d.day}, {d.year}"
    return f"{JOURS[lang][d.weekday()]} {d.day} {MOIS[lang][d.month - 1]} {d.year}"


# ---------------------------------------------------------------------------
# Traductions : "texte français": ("English", "العربية")
# ---------------------------------------------------------------------------
TR = {
    # --- Général ---
    "Assistant IA bientôt disponible": ("AI assistant coming soon", "المساعد الذكي قريبًا"),
    "{h} h {m}": ("{h} h {m}", "{h} س {m}"),
    "{m} min": ("{m} min", "{m} د"),
    "minutes": ("minutes", "دقائق"),
    "jour": ("day", "اليوم"),
    "semaine": ("week", "الأسبوع"),
    "boîte": ("box", "الصندوق"),
    "cartes": ("cards", "بطاقات"),
    "matiere": ("subject", "المادة"),
    "moyenne": ("average", "المعدل"),
    "quiz": ("quiz", "الاختبار"),
    "score (%)": ("score (%)", "النتيجة (%)"),
    "date": ("date", "التاريخ"),
    "source": ("source", "المصدر"),
    "Toutes": ("All", "الكل"),
    "Supprimer": ("Delete", "حذف"),
    "🗑️ Supprimer": ("🗑️ Delete", "🗑️ حذف"),
    "Annuler": ("Cancel", "إلغاء"),
    "Oui, supprimer": ("Yes, delete", "نعم، احذف"),
    "➕ Ajouter": ("➕ Add", "➕ إضافة"),
    "💾 Enregistrer": ("💾 Save", "💾 حفظ"),
    "Date": ("Date", "التاريخ"),
    "Titre": ("Title", "العنوان"),
    "Matière": ("Subject", "المادة"),
    "Cours": ("Course", "الدرس"),
    "Questions": ("Questions", "الأسئلة"),
    "Question": ("Question", "سؤال"),
    "Réponse": ("Answer", "الجواب"),
    "Aujourd'hui": ("Today", "اليوم"),
    "aujourd’hui": ("today", "اليوم"),
    "J-{j}": ("D-{j}", "{j} يوم"),
    "dans {j} j": ("in {j} d", "بعد {j} يوم"),
    "en retard": ("overdue", "متأخر"),
    "⚠️ en retard": ("⚠️ overdue", "⚠️ متأخر"),
    "jours": ("days", "أيام"),
    "Boîte {n}": ("Box {n}", "الصندوق {n}"),
    "{n} quiz": ("{n} quizzes", "{n} اختبار"),
    "{n} au total": ("{n} in total", "{n} في المجموع"),
    "{n} matière(s)": ("{n} subject(s)", "{n} مادة"),

    # --- Matières ---
    "Mathématiques": ("Mathematics", "الرياضيات"),
    "Physique-Chimie": ("Physics & Chemistry", "الفيزياء والكيمياء"),
    "SVT / Biologie": ("Life sciences / Biology", "علوم الحياة والأرض"),
    "Informatique": ("Computer science", "المعلوميات"),
    "Intelligence Artificielle": ("Artificial Intelligence", "الذكاء الاصطناعي"),
    "Machine Learning": ("Machine Learning", "تعلم الآلة"),
    "Deep Learning": ("Deep Learning", "التعلم العميق"),
    "Data Science": ("Data Science", "علم البيانات"),
    "Big Data": ("Big Data", "البيانات الضخمة"),
    "Statistiques & Probabilités": ("Statistics & Probability", "الإحصاء والاحتمالات"),
    "Bases de données / SQL": ("Databases / SQL", "قواعد البيانات / SQL"),
    "Programmation (Python)": ("Programming (Python)", "البرمجة (Python)"),
    "Cloud & DevOps": ("Cloud & DevOps", "الحوسبة السحابية و DevOps"),
    "Vision par ordinateur / NLP": ("Computer Vision / NLP", "الرؤية الحاسوبية / معالجة اللغة"),
    "Histoire-Géo": ("History & Geography", "التاريخ والجغرافيا"),
    "Français / Lettres": ("French / Literature", "الفرنسية / الآداب"),
    "Langues": ("Languages", "اللغات"),
    "Philosophie": ("Philosophy", "الفلسفة"),
    "Économie / Gestion": ("Economics / Management", "الاقتصاد / التسيير"),
    "Droit": ("Law", "القانون"),
    "Médecine / Santé": ("Medicine / Health", "الطب / الصحة"),
    "Autre": ("Other", "أخرى"),

    # --- Niveaux ---
    "Collège": ("Middle school", "الإعدادي"),
    "Lycée": ("High school", "الثانوي"),
    "Université": ("University", "الجامعة"),
    "Classe prépa": ("Preparatory class", "الأقسام التحضيرية"),
    "BTS / DUT": ("Vocational degree (BTS / DUT)", "تقني عالي (BTS / DUT)"),
    "Master / Doctorat": ("Master / PhD", "الماستر / الدكتوراه"),

    # --- Navigation ---
    "Principal": ("Main", "الرئيسية"),
    "Réviser": ("Review", "المراجعة"),
    "Organiser": ("Organize", "التنظيم"),
    "Progresser": ("Progress", "التقدم"),
    "Tableau de bord": ("Dashboard", "لوحة التحكم"),
    "Mes cours": ("My courses", "دروسي"),
    "Flashcards": ("Flashcards", "البطاقات"),
    "Quiz": ("Quiz", "الاختبارات"),
    "Focus Pomodoro": ("Pomodoro focus", "تركيز بومودورو"),
    "Planning": ("Planner", "التخطيط"),
    "Notes rapides": ("Quick notes", "ملاحظات سريعة"),
    "Ma moyenne": ("My average", "معدلي"),
    "Statistiques": ("Statistics", "الإحصائيات"),
    "Mon profil": ("My profile", "ملفي الشخصي"),
    "Déconnexion": ("Log out", "تسجيل الخروج"),

    # --- Accueil ---
    "← Accueil": ("← Home", "← الرئيسية"),
    "Fonctionnalités": ("Features", "المميزات"),
    "Méthodes": ("Methods", "الطرق"),
    "100 % gratuit": ("100% free", "مجاني 100%"),
    "Connexion": ("Log in", "تسجيل الدخول"),
    "Commencer": ("Get started", "ابدأ"),
    "Ta plateforme de révision tout-en-un": ("Your all-in-one study platform", "منصتك الشاملة للمراجعة"),
    "Apprends <em class=sb-grad>vraiment</em><br>ce que tu lis.":
        ("<em class=sb-grad>Really</em> learn<br>what you read.", "تعلّم <em class=sb-grad>حقًا</em><br>ما تقرؤه."),
    "Range tes cours, génère des résumés, des flashcards et des quiz, planifie tes examens et suis tes progrès — tout au même endroit.":
        ("Organize your courses, generate summaries, flashcards and quizzes, plan your exams and track your progress — all in one place.",
         "نظّم دروسك، وأنشئ الملخصات والبطاقات والاختبارات، وخطّط لامتحاناتك وتابع تقدمك — كل ذلك في مكان واحد."),
    "🚀 Commencer gratuitement": ("🚀 Start for free", "🚀 ابدأ مجانًا"),
    "J'ai un compte": ("I have an account", "لدي حساب"),
    "Formats acceptés": ("Accepted formats", "الصيغ المقبولة"),
    "Texte collé": ("Pasted text", "نص ملصق"),
    "Temps d’étude · cette semaine": ("Study time · this week", "وقت الدراسة · هذا الأسبوع"),
    "Flashcard · Biologie": ("Flashcard · Biology", "بطاقة · علم الأحياء"),
    "Qu’est-ce que la mitose ?": ("What is mitosis?", "ما هو الانقسام المتساوي؟"),
    "✅ Je savais": ("✅ I knew it", "✅ كنت أعرف"),
    "🔁 À revoir": ("🔁 Review again", "🔁 للمراجعة"),
    "Série en cours": ("Current streak", "السلسلة الحالية"),
    "12 jours": ("12 days", "12 يومًا"),
    "Objectif : 10 h / semaine": ("Goal: 10 h / week", "الهدف: 10 س / أسبوع"),
    "Examen de Maths": ("Math exam", "امتحان الرياضيات"),
    "Dérivées et intégrales": ("Derivatives and integrals", "المشتقات والتكاملات"),
    "outils d’étude": ("study tools", "أدوات دراسة"),
    "formats de fichiers": ("file formats", "صيغ ملفات"),
    "gratuit, sans pub": ("free, no ads", "مجاني، بدون إعلانات"),
    "cours, flashcards et notes": ("courses, flashcards and notes", "دروس وبطاقات وملاحظات"),
    "Tout ce qu’il faut pour <span class=sb-grad>réussir</span>":
        ("Everything you need to <span class=sb-grad>succeed</span>", "كل ما تحتاجه <span class=sb-grad>للنجاح</span>"),
    "Des outils pensés pour le collège, le lycée et l’université.":
        ("Tools designed for middle school, high school and university.", "أدوات مصممة للإعدادي والثانوي والجامعة."),
    "Bibliothèque de cours": ("Course library", "مكتبة الدروس"),
    "PDF, Word, PowerPoint ou texte : tout est rangé par matière et cherchable.":
        ("PDF, Word, PowerPoint or text: everything is sorted by subject and searchable.",
         "PDF أو Word أو PowerPoint أو نص: كل شيء مرتب حسب المادة وقابل للبحث."),
    "Résumé automatique": ("Automatic summary", "ملخص تلقائي"),
    "Les phrases essentielles et les mots-clés de chaque cours extraits en un clic.":
        ("The key sentences and keywords of each course, extracted in one click.",
         "الجمل الأساسية والكلمات المفتاحية لكل درس في نقرة واحدة."),
    "Flashcards intelligentes": ("Smart flashcards", "بطاقات ذكية"),
    "Répétition espacée (Leitner) : tu revois chaque carte au bon moment.":
        ("Spaced repetition (Leitner): you review each card at the right time.",
         "التكرار المتباعد (لايتنر): تراجع كل بطاقة في الوقت المناسب."),
    "Quiz générés": ("Generated quizzes", "اختبارات مولّدة"),
    "QCM depuis tes flashcards et textes à trous depuis tes cours, corrigés aussitôt.":
        ("Multiple choice from your flashcards and fill-in-the-blanks from your courses, corrected instantly.",
         "أسئلة اختيار من متعدد من بطاقاتك وملء الفراغات من دروسك، مع تصحيح فوري."),
    "Minuteur Pomodoro": ("Pomodoro timer", "مؤقت بومودورو"),
    "Sessions de focus chronométrées, enregistrées dans tes statistiques.":
        ("Timed focus sessions, saved in your statistics.", "جلسات تركيز موقوتة تُسجَّل في إحصائياتك."),
    "Planning & examens": ("Planner & exams", "التخطيط والامتحانات"),
    "Tâches, emploi du temps et compte à rebours avant chaque examen.":
        ("Tasks, timetable and a countdown before each exam.", "المهام وجدول الحصص والعد التنازلي قبل كل امتحان."),
    "Calculateur de moyenne": ("Grade calculator", "حاسبة المعدل"),
    "Moyenne pondérée par matière et note à viser pour atteindre ton objectif.":
        ("Weighted average per subject and the grade to aim for to reach your goal.",
         "المعدل الموزون لكل مادة والنقطة المطلوبة لبلوغ هدفك."),
    "Statistiques & série": ("Statistics & streak", "الإحصائيات والسلسلة"),
    "Temps d'étude, progression des quiz et calendrier d'activité.":
        ("Study time, quiz progress and activity calendar.", "وقت الدراسة وتطور الاختبارات وتقويم النشاط."),
    "Comment ça marche": ("How it works", "كيف يعمل"),
    "Trois étapes, c’est tout": ("Three steps, that's all", "ثلاث خطوات فقط"),
    "Ajoute tes cours": ("Add your courses", "أضف دروسك"),
    "Dépose un fichier ou colle ton texte. StudyBuddy en extrait le contenu.":
        ("Upload a file or paste your text. StudyBuddy extracts the content.",
         "ارفع ملفًا أو الصق نصك. يستخرج StudyBuddy المحتوى."),
    "Révise activement": ("Study actively", "راجع بفعالية"),
    "Résumé, flashcards et quiz sont générés à partir de tes propres cours.":
        ("Summaries, flashcards and quizzes are generated from your own courses.",
         "تُولَّد الملخصات والبطاقات والاختبارات من دروسك أنت."),
    "Suis tes progrès": ("Track your progress", "تابع تقدمك"),
    "Pomodoro, planning et statistiques pour garder le rythme jusqu'à l'examen.":
        ("Pomodoro, planner and statistics to keep the pace until the exam.",
         "بومودورو والتخطيط والإحصائيات للحفاظ على الإيقاع حتى الامتحان."),
    "Basé sur la science": ("Backed by science", "مبني على العلم"),
    "Des méthodes qui ont fait leurs preuves": ("Proven methods", "طرق أثبتت فعاليتها"),
    "Répétition espacée": ("Spaced repetition", "التكرار المتباعد"),
    "Revoir une notion juste avant de l'oublier : J+1, J+3, J+7, J+15.":
        ("Review a concept just before you forget it: D+1, D+3, D+7, D+15.",
         "راجع المفهوم قبل أن تنساه مباشرة: بعد يوم، 3 أيام، 7 أيام، 15 يومًا."),
    "Test actif": ("Active recall", "الاسترجاع النشط"),
    "Se tester retient bien mieux que relire. Quiz et flashcards en sont le cœur.":
        ("Testing yourself sticks far better than rereading. Quizzes and flashcards are at its core.",
         "اختبار نفسك يرسّخ المعلومات أفضل بكثير من إعادة القراءة. الاختبارات والبطاقات هي أساس ذلك."),
    "Pomodoro": ("Pomodoro", "بومودورو"),
    "25 minutes de concentration totale, puis 5 minutes de pause.":
        ("25 minutes of total focus, then a 5-minute break.", "25 دقيقة من التركيز التام، ثم 5 دقائق استراحة."),
    "Objectifs mesurables": ("Measurable goals", "أهداف قابلة للقياس"),
    "Un objectif hebdomadaire et une série de jours pour rester régulier.":
        ("A weekly goal and a daily streak to stay consistent.", "هدف أسبوعي وسلسلة أيام لتبقى منتظمًا."),
    "Prêt·e à réviser plus intelligemment ?": ("Ready to study smarter?", "مستعد للمراجعة بذكاء أكبر؟"),
    "Crée ton compte en 30 secondes. C’est gratuit.": ("Create your account in 30 seconds. It's free.",
                                                       "أنشئ حسابك في 30 ثانية. إنه مجاني."),
    "Créer mon compte →": ("Create my account →", "أنشئ حسابي ←"),
    "Conçu pour apprendre, pas pour copier.": ("Built for learning, not copying.", "صُمّم للتعلّم، لا للنسخ."),

    # --- Inscription / connexion ---
    "Rejoins StudyBuddy et donne un coup de boost à tes révisions.":
        ("Join StudyBuddy and give your studying a boost.", "انضم إلى StudyBuddy وأعطِ مراجعتك دفعة قوية."),
    "Tous tes cours rangés et cherchables": ("All your courses organized and searchable", "كل دروسك مرتبة وقابلة للبحث"),
    "Flashcards à répétition espacée": ("Spaced-repetition flashcards", "بطاقات بالتكرار المتباعد"),
    "Quiz générés automatiquement": ("Automatically generated quizzes", "اختبارات مولّدة تلقائيًا"),
    "Statistiques et série de jours": ("Statistics and daily streak", "إحصائيات وسلسلة أيام"),
    "« Chaque expert a d'abord été un débutant. » — Helen Hayes":
        ("“Every expert was once a beginner.” — Helen Hayes", "«كل خبير كان مبتدئًا في البداية.» — هيلين هايز"),
    "Crée ton compte ✨": ("Create your account ✨", "أنشئ حسابك ✨"),
    "C’est gratuit et ça prend 30 secondes.": ("It's free and takes 30 seconds.", "مجاني ويستغرق 30 ثانية."),
    "Nom complet": ("Full name", "الاسم الكامل"),
    "Ex. Sara Benali": ("E.g. Sara Benali", "مثال: سارة بنعلي"),
    "E-mail": ("Email", "البريد الإلكتروني"),
    "toi@exemple.com": ("you@example.com", "you@example.com"),
    "Niveau d'études": ("Education level", "المستوى الدراسي"),
    "Langue de l'application": ("App language", "لغة التطبيق"),
    "Mot de passe": ("Password", "كلمة المرور"),
    "6 caractères min.": ("6 characters min.", "6 أحرف على الأقل"),
    "Confirmation": ("Confirm", "التأكيد"),
    "Créer mon compte": ("Create my account", "أنشئ حسابي"),
    "Indique ton nom.": ("Please enter your name.", "أدخل اسمك."),
    "Cet e-mail n'est pas valide.": ("This email is not valid.", "هذا البريد الإلكتروني غير صالح."),
    "Le mot de passe doit contenir au moins 6 caractères.": ("The password must be at least 6 characters long.",
                                                             "يجب أن تحتوي كلمة المرور على 6 أحرف على الأقل."),
    "Les deux mots de passe ne sont pas identiques.": ("The two passwords do not match.", "كلمتا المرور غير متطابقتين."),
    "Un compte existe déjà avec cet e-mail.": ("An account already exists with this email.", "يوجد حساب بهذا البريد الإلكتروني بالفعل."),
    "J'ai déjà un compte → Se connecter": ("I already have an account → Log in", "لدي حساب بالفعل ← تسجيل الدخول"),
    "Content·e de te revoir ! Tes révisions t'attendent.": ("Good to see you again! Your revision is waiting.",
                                                            "سعداء برؤيتك مجددًا! مراجعتك في انتظارك."),
    "Garde ta série de jours en vie": ("Keep your streak alive", "حافظ على سلسلة أيامك"),
    "Tes flashcards du jour sont prêtes": ("Today's flashcards are ready", "بطاقات اليوم جاهزة"),
    "Lance une session Pomodoro": ("Start a Pomodoro session", "ابدأ جلسة بومودورو"),
    "Vérifie le compte à rebours de tes examens": ("Check your exam countdown", "تحقق من العد التنازلي لامتحاناتك"),
    "« La motivation te fait démarrer, l'habitude te fait continuer. » — Jim Ryun":
        ("“Motivation gets you going, habit keeps you going.” — Jim Ryun", "«الحافز يجعلك تبدأ، والعادة تجعلك تستمر.» — جيم رايون"),
    "Bon retour 👋": ("Welcome back 👋", "مرحبًا بعودتك 👋"),
    "Connecte-toi pour continuer tes révisions.": ("Log in to continue studying.", "سجّل الدخول لمواصلة مراجعتك."),
    "Se connecter": ("Log in", "تسجيل الدخول"),
    "E-mail ou mot de passe incorrect.": ("Incorrect email or password.", "البريد الإلكتروني أو كلمة المرور غير صحيحة."),
    "Pas encore de compte → S'inscrire": ("No account yet → Sign up", "ليس لديك حساب؟ ← سجّل الآن"),

    # --- Tableau de bord ---
    "Bonjour": ("Good morning", "صباح الخير"),
    "Bonsoir": ("Good evening", "مساء الخير"),
    "Bienvenue sur StudyBuddy ! Commence par ajouter un cours 📚":
        ("Welcome to StudyBuddy! Start by adding a course 📚", "مرحبًا بك في StudyBuddy! ابدأ بإضافة درس 📚"),
    "jour de série": ("day streak", "يوم متتالٍ"),
    "jours de série": ("day streak", "أيام متتالية"),
    "étudiées cette semaine": ("studied this week", "دراسة هذا الأسبوع"),
    "flashcards à réviser": ("flashcards to review", "بطاقات للمراجعة"),
    "score moyen aux quiz": ("average quiz score", "متوسط نتائج الاختبارات"),
    "cours dans ta bibliothèque": ("courses in your library", "دروس في مكتبتك"),
    "Ton activité": ("Your activity", "نشاطك"),
    "Minutes de travail sur les 7 derniers jours": ("Minutes of work over the last 7 days", "دقائق العمل خلال آخر 7 أيام"),
    "Pas encore de session cette semaine": ("No session this week yet", "لا توجد جلسات هذا الأسبوع بعد"),
    "Lance un Pomodoro ou enregistre une session pour voir ton graphique.":
        ("Start a Pomodoro or log a session to see your chart.", "ابدأ بومودورو أو سجّل جلسة لترى الرسم البياني."),
    "Objectif hebdo": ("Weekly goal", "الهدف الأسبوعي"),
    "{duree} par semaine": ("{duree} per week", "{duree} في الأسبوع"),
    "Encore <b>{reste}</b>, soit ≈ {jour} par jour.": ("<b>{reste}</b> to go, about {jour} per day.",
                                                      "تبقّى <b>{reste}</b>، أي حوالي {jour} في اليوم."),
    "Objectif atteint, bravo ! 🎉": ("Goal reached, well done! 🎉", "تم بلوغ الهدف، أحسنت! 🎉"),
    "🍅 Lancer un Pomodoro": ("🍅 Start a Pomodoro", "🍅 ابدأ بومودورو"),
    "🎯 Examens à venir": ("🎯 Upcoming exams", "🎯 الامتحانات القادمة"),
    "Aucun examen prévu": ("No exams planned", "لا توجد امتحانات مبرمجة"),
    "Ajoute-les dans le planning.": ("Add them in the planner.", "أضفها في صفحة التخطيط."),
    "✅ À faire": ("✅ To do", "✅ المهام"),
    "Rien à faire": ("Nothing to do", "لا شيء للقيام به"),
    "Profite ou ajoute une tâche dans le planning.": ("Enjoy, or add a task in the planner.",
                                                      "استمتع بوقتك أو أضف مهمة في التخطيط."),
    "Tâche terminée ✅": ("Task done ✅", "تم إنجاز المهمة ✅"),
    "⚡ Actions rapides": ("⚡ Quick actions", "⚡ إجراءات سريعة"),
    "🃏 Réviser {n} carte(s)": ("🃏 Review {n} card(s)", "🃏 راجع {n} بطاقة"),
    "➕ Ajouter un cours": ("➕ Add a course", "➕ إضافة درس"),
    "🎯 Faire un quiz": ("🎯 Take a quiz", "🎯 خذ اختبارًا"),
    "🗒️ Prendre une note": ("🗒️ Take a note", "🗒️ دوّن ملاحظة"),
    "📚 Derniers cours": ("📚 Recent courses", "📚 آخر الدروس"),
    "Ta bibliothèque est vide": ("Your library is empty", "مكتبتك فارغة"),
    "Ajoute ton premier cours pour débloquer résumés, quiz et flashcards.":
        ("Add your first course to unlock summaries, quizzes and flashcards.",
         "أضف درسك الأول لتفعيل الملخصات والاختبارات والبطاقات."),
    "ajouté le {date}": ("added on {date}", "أضيف في {date}"),
    "Étudier": ("Study", "ادرس"),
    "Conseil du jour": ("Tip of the day", "نصيحة اليوم"),

    # --- Citations ---
    "Le succès, c'est tomber sept fois, se relever huit.": ("Success is falling seven times and getting up eight.",
                                                            "النجاح هو أن تسقط سبع مرات وتنهض ثماني."),
    "Proverbe japonais": ("Japanese proverb", "مثل ياباني"),
    "L'éducation est l'arme la plus puissante pour changer le monde.":
        ("Education is the most powerful weapon you can use to change the world.", "التعليم هو أقوى سلاح لتغيير العالم."),
    "Nelson Mandela": ("Nelson Mandela", "نيلسون مانديلا"),
    "Ce n'est pas parce que les choses sont difficiles que nous n'osons pas, c'est parce que nous n'osons pas qu'elles sont difficiles.":
        ("It is not because things are difficult that we do not dare; it is because we do not dare that they are difficult.",
         "ليس لأن الأمور صعبة لا نجرؤ، بل لأننا لا نجرؤ تصبح صعبة."),
    "Sénèque": ("Seneca", "سينيكا"),
    "La connaissance s'acquiert par l'expérience, tout le reste n'est que de l'information.":
        ("The only source of knowledge is experience; everything else is just information.",
         "المعرفة تُكتسب بالتجربة، وكل ما عدا ذلك مجرد معلومات."),
    "Albert Einstein": ("Albert Einstein", "ألبرت أينشتاين"),
    "Un petit pas chaque jour vaut mieux qu'un grand saut une fois par mois.":
        ("A small step every day beats a big leap once a month.", "خطوة صغيرة كل يوم أفضل من قفزة كبيرة مرة في الشهر."),
    "StudyBuddy": ("StudyBuddy", "StudyBuddy"),
    "Apprendre sans réfléchir est vain. Réfléchir sans apprendre est dangereux.":
        ("Learning without thought is labor lost; thought without learning is perilous.",
         "التعلّم بلا تفكير جهد ضائع، والتفكير بلا تعلّم خطر."),
    "Confucius": ("Confucius", "كونفوشيوس"),
    "Le génie, c'est 1 % d'inspiration et 99 % de transpiration.":
        ("Genius is 1% inspiration and 99% perspiration.", "العبقرية 1% إلهام و99% عرق جبين."),
    "Thomas Edison": ("Thomas Edison", "توماس إديسون"),
    "La motivation te fait démarrer, l'habitude te fait continuer.":
        ("Motivation gets you going, habit keeps you going.", "الحافز يجعلك تبدأ، والعادة تجعلك تستمر."),
    "Jim Ryun": ("Jim Ryun", "جيم رايون"),
    "Tu n'as pas besoin d'être génial pour commencer, mais tu dois commencer pour être génial.":
        ("You don't have to be great to start, but you have to start to be great.",
         "لا يلزمك أن تكون عظيمًا لتبدأ، لكن يلزمك أن تبدأ لتكون عظيمًا."),
    "Zig Ziglar": ("Zig Ziglar", "زيغ زيغلار"),
    "Chaque expert a d'abord été un débutant.": ("Every expert was once a beginner.", "كل خبير كان مبتدئًا في البداية."),
    "Helen Hayes": ("Helen Hayes", "هيلين هايز"),

    # --- Conseils ---
    "Révise une notion à J+1, J+3, J+7 puis J+15 : c'est ce que font tes flashcards.":
        ("Review a concept at D+1, D+3, D+7 then D+15: that's what your flashcards do.",
         "راجع المفهوم بعد يوم، ثم 3 أيام، ثم 7، ثم 15 يومًا: هذا ما تفعله بطاقاتك."),
    "Te tester (quiz, flashcards) retient 2× mieux que relire passivement ton cours.":
        ("Testing yourself (quizzes, flashcards) helps you remember 2× better than passively rereading.",
         "اختبار نفسك (اختبارات، بطاقات) يرسّخ المعلومات أفضل بمرتين من إعادة القراءة."),
    "25 min de focus total, 5 min de pause. Toutes les 4 sessions, une vraie pause de 15 min.":
        ("25 min of total focus, 5 min break. Every 4 sessions, take a real 15-min break.",
         "25 دقيقة تركيز تام و5 دقائق استراحة. وبعد كل 4 جلسات، استراحة حقيقية لمدة 15 دقيقة."),
    "Méthode Feynman": ("Feynman technique", "طريقة فاينمان"),
    "Explique la notion avec des mots simples, comme à un enfant. Les trous apparaissent vite.":
        ("Explain the concept in simple words, as if to a child. The gaps show up fast.",
         "اشرح المفهوم بكلمات بسيطة كأنك تشرحه لطفل. ستظهر الثغرات بسرعة."),
    "Sommeil": ("Sleep", "النوم"),
    "Le cerveau consolide la mémoire pendant la nuit : une nuit blanche efface tes révisions.":
        ("The brain consolidates memory at night: an all-nighter wipes out your revision.",
         "يثبّت الدماغ الذاكرة أثناء الليل: السهر طوال الليل يمحو مراجعتك."),
    "Zéro distraction": ("Zero distractions", "بلا مشتتات"),
    "Téléphone dans une autre pièce : même éteint à côté de toi, il réduit ta concentration.":
        ("Phone in another room: even switched off next to you, it lowers your focus.",
         "ضع الهاتف في غرفة أخرى: حتى وهو مطفأ بجانبك يقلل تركيزك."),
    "Entrelacement": ("Interleaving", "التناوب"),
    "Alterne les matières et les types d'exercices au lieu d'enchaîner le même chapitre.":
        ("Mix subjects and types of exercises instead of repeating the same chapter.",
         "نوّع بين المواد وأنواع التمارين بدل تكرار الفصل نفسه."),
    "Fiches à la main": ("Handwritten notes", "بطاقات بخط اليد"),
    "Reformuler à la main oblige à synthétiser : c'est déjà réviser.":
        ("Rewriting by hand forces you to summarize: that's already studying.",
         "إعادة الصياغة باليد تجبرك على التلخيص: وهذا في حد ذاته مراجعة."),

    # --- Cours ---
    "Ta bibliothèque : ajoute tes fichiers, puis étudie-les avec les outils intégrés.":
        ("Your library: add your files, then study them with the built-in tools.",
         "مكتبتك: أضف ملفاتك ثم ادرسها بالأدوات المدمجة."),
    "📚 Bibliothèque": ("📚 Library", "📚 المكتبة"),
    "Titre du cours": ("Course title", "عنوان الدرس"),
    "Ex. Les fonctions dérivées": ("E.g. Derivative functions", "مثال: الدوال المشتقة"),
    "Fichier du cours (PDF, DOCX, PPTX, TXT)": ("Course file (PDF, DOCX, PPTX, TXT)", "ملف الدرس (PDF, DOCX, PPTX, TXT)"),
    "… ou colle le texte du cours": ("… or paste the course text", "… أو الصق نص الدرس"),
    "💾 Enregistrer le cours": ("💾 Save course", "💾 حفظ الدرس"),
    "Donne un titre à ton cours.": ("Give your course a title.", "أعطِ عنوانًا لدرسك."),
    "Ajoute un fichier ou colle le texte du cours.": ("Add a file or paste the course text.", "أضف ملفًا أو الصق نص الدرس."),
    "« {titre} » ajouté à ta bibliothèque 📚": ("“{titre}” added to your library 📚", "تمت إضافة «{titre}» إلى مكتبتك 📚"),
    "Le texte de ce fichier n'a pas pu être lu (image ou PDF scanné). Tu peux coller le texte à la main.":
        ("The text of this file could not be read (image or scanned PDF). You can paste the text by hand.",
         "تعذّرت قراءة نص هذا الملف (صورة أو PDF ممسوح). يمكنك لصق النص يدويًا."),
    "Aucun cours pour l'instant": ("No courses yet", "لا توجد دروس بعد"),
    "Ajoute ton premier cours dans l'onglet « Ajouter un cours ».": ("Add your first course in the “Add a course” tab.",
                                                                     "أضف درسك الأول في تبويب «إضافة درس»."),
    "🔎 Rechercher": ("🔎 Search", "🔎 بحث"),
    "Titre ou mot du cours…": ("Course title or word…", "عنوان أو كلمة من الدرس…"),
    "{n} cours trouvé(s)": ("{n} course(s) found", "{n} درس"),
    "Aucun résultat": ("No results", "لا توجد نتائج"),
    "Essaie un autre mot-clé ou une autre matière.": ("Try another keyword or subject.", "جرّب كلمة أو مادة أخرى."),
    "{n} mots": ("{n} words", "{n} كلمة"),
    "{n} min de lecture": ("{n} min read", "{n} د قراءة"),
    "📖 Étudier": ("📖 Study", "📖 ادرس"),
    "Supprimer ce cours": ("Delete this course", "حذف هذا الدرس"),
    "Supprimer définitivement ce cours ?": ("Permanently delete this course?", "حذف هذا الدرس نهائيًا؟"),
    "← Retour à la bibliothèque": ("← Back to library", "← العودة إلى المكتبة"),
    "Ajouté le {date}": ("Added on {date}", "أضيف في {date}"),
    "mots": ("words", "كلمات"),
    "de lecture": ("reading time", "مدة القراءة"),
    "mots-clés repérés": ("keywords found", "كلمات مفتاحية"),
    "Aucun texte dans ce cours": ("No text in this course", "لا يوجد نص في هذا الدرس"),
    "Le fichier n'a pas pu être lu. Supprime-le et ajoute le texte à la main pour utiliser les outils.":
        ("The file could not be read. Delete it and add the text by hand to use the tools.",
         "تعذّرت قراءة الملف. احذفه وأضف النص يدويًا لاستخدام الأدوات."),
    "📖 Lecture": ("📖 Reading", "📖 القراءة"),
    "✨ Résumé & mots-clés": ("✨ Summary & keywords", "✨ الملخص والكلمات المفتاحية"),
    "🎯 Quiz à trous": ("🎯 Fill-in-the-blanks", "🎯 ملء الفراغات"),
    "Surligner un mot": ("Highlight a word", "تمييز كلمة"),
    "Tape un mot pour le retrouver dans le cours…": ("Type a word to find it in the course…", "اكتب كلمة للبحث عنها في الدرس…"),
    "{n} occurrence(s) de « {mot} »": ("{n} occurrence(s) of “{mot}”", "{n} تكرار لـ «{mot}»"),
    "⬇️ Télécharger en .txt": ("⬇️ Download as .txt", "⬇️ تنزيل بصيغة .txt"),
    "✨ L'essentiel du cours": ("✨ Course essentials", "✨ أساسيات الدرس"),
    "Les phrases les plus importantes, choisies automatiquement": ("The most important sentences, chosen automatically",
                                                                   "أهم الجمل، مختارة تلقائيًا"),
    "Longueur du résumé": ("Summary length", "طول الملخص"),
    "Court": ("Short", "قصير"),
    "Moyen": ("Medium", "متوسط"),
    "Long": ("Long", "طويل"),
    "⬇️ Télécharger la fiche résumé": ("⬇️ Download the summary sheet", "⬇️ تنزيل ورقة الملخص"),
    "fiche résumé": ("summary sheet", "ورقة الملخص"),
    "Mots-clés": ("Keywords", "الكلمات المفتاحية"),
    "Le texte est trop court pour être résumé.": ("The text is too short to summarize.", "النص قصير جدًا للتلخيص."),
    "🔑 Mots-clés": ("🔑 Keywords", "🔑 الكلمات المفتاحية"),
    "Les termes qui reviennent le plus": ("The most frequent terms", "المصطلحات الأكثر تكرارًا"),
    "Pas assez de texte.": ("Not enough text.", "النص غير كافٍ."),
    "Retrouve le mot-clé manquant dans chaque phrase de ton cours": ("Find the missing keyword in each sentence of your course",
                                                                     "جد الكلمة المفتاحية الناقصة في كل جملة من درسك"),
    "Nombre de questions": ("Number of questions", "عدد الأسئلة"),
    "🎲 Générer un nouveau quiz": ("🎲 Generate a new quiz", "🎲 إنشاء اختبار جديد"),
    "Cours trop court": ("Course too short", "الدرس قصير جدًا"),
    "Il faut un peu plus de texte pour générer un quiz.": ("A bit more text is needed to generate a quiz.",
                                                           "يلزم نص أطول قليلًا لإنشاء اختبار."),
    "✅ Bonne réponse": ("✅ Correct answer", "✅ إجابة صحيحة"),
    "❌ Réponse attendue": ("❌ Expected answer", "❌ الإجابة المنتظرة"),
    "❌ Bonne réponse": ("❌ Correct answer", "❌ الإجابة الصحيحة"),
    "Valider mes réponses": ("Submit my answers", "تأكيد إجاباتي"),
    "Excellent ! 🏆": ("Excellent! 🏆", "ممتاز! 🏆"),
    "Bien joué ! 💪": ("Well done! 💪", "أحسنت! 💪"),
    "Pas mal, continue ! 📈": ("Not bad, keep going! 📈", "ليس سيئًا، واصل! 📈"),
    "Relis ton cours et réessaie 📖": ("Reread your course and try again 📖", "أعد قراءة درسك وحاول مجددًا 📖"),

    # --- Flashcards ---
    "La répétition espacée : chaque carte revient juste avant que tu l'oublies.":
        ("Spaced repetition: each card comes back just before you forget it.", "التكرار المتباعد: تعود كل بطاقة قبل أن تنساها مباشرة."),
    "cartes au total": ("cards in total", "بطاقة في المجموع"),
    "à réviser aujourd'hui": ("to review today", "للمراجعة اليوم"),
    "cartes maîtrisées": ("cards mastered", "بطاقات متقنة"),
    "paquets (matières)": ("decks (subjects)", "مجموعات (مواد)"),
    "🧠 Réviser": ("🧠 Review", "🧠 مراجعة"),
    "🗂️ Mes cartes": ("🗂️ My cards", "🗂️ بطاقاتي"),
    "Tout est révisé pour aujourd'hui !": ("All done for today!", "تمت مراجعة كل شيء لليوم!"),
    "Reviens demain, ou ajoute de nouvelles cartes pour continuer.": ("Come back tomorrow, or add new cards to keep going.",
                                                                      "عد غدًا، أو أضف بطاقات جديدة للمتابعة."),
    "Prêt·e pour ta session ?": ("Ready for your session?", "مستعد لجلستك؟"),
    "{n} carte(s) t'attendent": ("{n} card(s) waiting for you", "{n} بطاقة في انتظارك"),
    "Paquet": ("Deck", "المجموعة"),
    "Mélanger les cartes": ("Shuffle cards", "خلط البطاقات"),
    "🚀 Commencer la révision": ("🚀 Start reviewing", "🚀 ابدأ المراجعة"),
    "Session terminée !": ("Session complete!", "انتهت الجلسة!"),
    "{ok} carte(s) sue(s) sur {total}. Les cartes ratées reviendront plus vite.":
        ("{ok} of {total} card(s) known. Missed cards will come back sooner.",
         "عرفت {ok} من {total} بطاقة. البطاقات الخاطئة ستعود أسرع."),
    "Terminer": ("Finish", "إنهاء"),
    "Carte {i} / {n}": ("Card {i} / {n}", "البطاقة {i} / {n}"),
    "Nouvelle": ("New", "جديدة"),
    "J+1": ("D+1", "بعد يوم"),
    "J+3": ("D+3", "بعد 3 أيام"),
    "J+7": ("D+7", "بعد 7 أيام"),
    "Maîtrisée": ("Mastered", "متقنة"),
    "🔄 Retourner la carte": ("🔄 Flip the card", "🔄 اقلب البطاقة"),
    "Arrêter la session": ("Stop the session", "إيقاف الجلسة"),
    "Nouvelle carte": ("New card", "بطاقة جديدة"),
    "Recto (question)": ("Front (question)", "الوجه (السؤال)"),
    "Ex. Qu'est-ce que la photosynthèse ?": ("E.g. What is photosynthesis?", "مثال: ما هو التركيب الضوئي؟"),
    "Verso (réponse)": ("Back (answer)", "الظهر (الجواب)"),
    "Ex. La fabrication de matière organique à partir de lumière, d'eau et de CO₂.":
        ("E.g. Making organic matter from light, water and CO₂.", "مثال: صنع المادة العضوية من الضوء والماء وثاني أكسيد الكربون."),
    "➕ Ajouter la carte": ("➕ Add card", "➕ إضافة البطاقة"),
    "Carte ajoutée 🃏": ("Card added 🃏", "تمت إضافة البطاقة 🃏"),
    "Remplis le recto et le verso.": ("Fill in the front and the back.", "املأ الوجه والظهر."),
    "Import rapide": ("Quick import", "استيراد سريع"),
    "Une carte par ligne : question ; réponse": ("One card per line: question ; answer", "بطاقة في كل سطر: سؤال ; جواب"),
    "Cartes": ("Cards", "البطاقات"),
    "Capitale de l'Espagne ; Madrid\nH2O ; Formule de l'eau\nDérivée de x² ; 2x":
        ("Capital of Spain ; Madrid\nH2O ; Formula of water\nDerivative of x² ; 2x",
         "عاصمة إسبانيا ; مدريد\nH2O ; صيغة الماء\nمشتقة x² ; 2x"),
    "📥 Importer": ("📥 Import", "📥 استيراد"),
    "{n} carte(s) importée(s) 📥": ("{n} card(s) imported 📥", "تم استيراد {n} بطاقة 📥"),
    "Aucune ligne valide. Utilise le format « question ; réponse ».": ("No valid line. Use the format “question ; answer”.",
                                                                       "لا يوجد سطر صالح. استخدم الصيغة «سؤال ; جواب»."),
    "Aucune carte": ("No cards", "لا توجد بطاقات"),
    "🔎 Rechercher une carte": ("🔎 Search a card", "🔎 البحث عن بطاقة"),

    # --- Quiz ---
    "Teste-toi : c'est la façon la plus efficace de mémoriser.": ("Test yourself: it's the most effective way to memorize.",
                                                                  "اختبر نفسك: إنها الطريقة الأكثر فعالية للحفظ."),
    "quiz terminés": ("quizzes completed", "اختبارات منجزة"),
    "score moyen": ("average score", "متوسط النتيجة"),
    "meilleur score": ("best score", "أفضل نتيجة"),
    "🃏 QCM depuis mes flashcards": ("🃏 Multiple choice from my flashcards", "🃏 اختيار من متعدد من بطاقاتي"),
    "📄 Quiz à trous depuis un cours": ("📄 Fill-in-the-blanks from a course", "📄 ملء الفراغات من درس"),
    "📈 Historique": ("📈 History", "📈 السجل"),
    "Aucun cours": ("No courses", "لا توجد دروس"),
    "Ajoute un cours pour générer un quiz à trous.": ("Add a course to generate a fill-in-the-blanks quiz.",
                                                      "أضف درسًا لإنشاء اختبار ملء الفراغات."),
    "Pas encore d'historique": ("No history yet", "لا يوجد سجل بعد"),
    "Tes scores apparaîtront ici après ton premier quiz.": ("Your scores will show up here after your first quiz.",
                                                            "ستظهر نتائجك هنا بعد اختبارك الأول."),
    "Évolution de tes scores": ("Your score trend", "تطور نتائجك"),
    "QCM flashcards": ("Flashcard quiz", "اختبار البطاقات"),
    "Il te faut au moins 4 flashcards": ("You need at least 4 flashcards", "تحتاج إلى 4 بطاقات على الأقل"),
    "Les mauvaises réponses du QCM sont prises parmi tes autres cartes.": ("Wrong answers are taken from your other cards.",
                                                                           "تُؤخذ الإجابات الخاطئة من بطاقاتك الأخرى."),
    "➕ Créer des flashcards": ("➕ Create flashcards", "➕ إنشاء بطاقات"),
    "🎲 Nouveau QCM": ("🎲 New quiz", "🎲 اختبار جديد"),

    # --- Focus Pomodoro ---
    "25 minutes de concentration, 5 minutes de pause. Répète, et regarde tes heures grimper.":
        ("25 minutes of focus, 5 minutes of break. Repeat, and watch your hours climb.",
         "25 دقيقة تركيز و5 دقائق استراحة. كرّر وشاهد ساعاتك ترتفع."),
    "⚙️ Durées du minuteur": ("⚙️ Timer durations", "⚙️ مدد المؤقت"),
    "Focus (min)": ("Focus (min)", "التركيز (د)"),
    "Pause courte": ("Short break", "استراحة قصيرة"),
    "Pause longue": ("Long break", "استراحة طويلة"),
    "✅ Enregistrer une session": ("✅ Log a session", "✅ تسجيل جلسة"),
    "Note le temps passé pour suivre tes progrès": ("Log the time spent to track your progress", "سجّل الوقت المستغرق لتتابع تقدمك"),
    "Matière travaillée": ("Subject studied", "المادة المدروسة"),
    "Durée (minutes)": ("Duration (minutes)", "المدة (دقائق)"),
    "+{n} min en {matiere} 💪": ("+{n} min of {matiere} 💪", "+{n} د في {matiere} 💪"),
    "{duree} de travail · {n} session(s)": ("{duree} of work · {n} session(s)", "{duree} عمل · {n} جلسة"),
    "Aucune session aujourd'hui": ("No session today", "لا توجد جلسات اليوم"),
    "Lance le minuteur, puis enregistre ta session ici.": ("Start the timer, then log your session here.",
                                                           "شغّل المؤقت ثم سجّل جلستك هنا."),
    "Session de travail": ("Study session", "جلسة عمل"),
    "💡 Conseils pour mieux te concentrer": ("💡 Tips to focus better", "💡 نصائح لتركيز أفضل"),
    "🍅 Focus": ("🍅 Focus", "🍅 تركيز"),
    "☕ Pause courte": ("☕ Short break", "☕ استراحة قصيرة"),
    "🌿 Pause longue": ("🌿 Long break", "🌿 استراحة طويلة"),
    "Prêt·e à te concentrer ?": ("Ready to focus?", "مستعد للتركيز؟"),
    "Recommencer": ("Restart", "إعادة"),
    "▶ Démarrer": ("▶ Start", "▶ ابدأ"),
    "Passer": ("Skip", "تخطي"),
    "⏸ Pause": ("⏸ Pause", "⏸ إيقاف مؤقت"),
    "▶ Reprendre": ("▶ Resume", "▶ استئناف"),
    "En pause": ("Paused", "متوقف مؤقتًا"),
    "{mode} en cours…": ("{mode} in progress…", "{mode} جارٍ…"),
    "Sessions de focus terminées aujourd'hui : ": ("Focus sessions completed today: ", "جلسات التركيز المنجزة اليوم: "),
    "🎉 Bravo ! Enregistre ta session à droite.": ("🎉 Well done! Log your session on the right.", "🎉 أحسنت! سجّل جلستك في الجانب."),
    "Concentration": ("Focus", "تركيز"),
    "Petite pause": ("Short break", "استراحة قصيرة"),
    "Grande pause": ("Long break", "استراحة طويلة"),
    "🔇 Silence": ("🔇 Silence", "🔇 صمت"),
    "🌊 Bruit brun": ("🌊 Brown noise", "🌊 ضجيج بني"),
    "🌧️ Pluie douce": ("🌧️ Soft rain", "🌧️ مطر هادئ"),
    "💨 Bruit blanc": ("💨 White noise", "💨 ضجيج أبيض"),

    # --- Planning ---
    "Tes devoirs, tes examens et ton emploi du temps, au même endroit.":
        ("Your homework, exams and timetable, all in one place.", "واجباتك وامتحاناتك وجدول حصصك في مكان واحد."),
    "✅ Tâches": ("✅ Tasks", "✅ المهام"),
    "🎯 Examens": ("🎯 Exams", "🎯 الامتحانات"),
    "🗓️ Emploi du temps": ("🗓️ Timetable", "🗓️ جدول الحصص"),
    "Nouvelle tâche": ("New task", "مهمة جديدة"),
    "Quoi ?": ("What?", "ماذا؟"),
    "Ex. Exercices 4 à 9 page 112": ("E.g. Exercises 4 to 9, page 112", "مثال: التمارين 4 إلى 9 صفحة 112"),
    "Priorité": ("Priority", "الأولوية"),
    "Haute": ("High", "عالية"),
    "Moyenne": ("Medium", "متوسطة"),
    "Basse": ("Low", "منخفضة"),
    "Échéance": ("Due date", "الموعد النهائي"),
    "Décris la tâche.": ("Describe the task.", "صف المهمة."),
    "Ma liste": ("My list", "قائمتي"),
    "{faites} / {n} terminée(s)": ("{faites} / {n} done", "{faites} / {n} منجزة"),
    "Afficher": ("Show", "عرض"),
    "À faire": ("To do", "للإنجاز"),
    "Terminées": ("Done", "منجزة"),
    "Rien ici": ("Nothing here", "لا شيء هنا"),
    "Ajoute une tâche avec le formulaire.": ("Add a task with the form.", "أضف مهمة باستخدام النموذج."),
    "Nouvel examen": ("New exam", "امتحان جديد"),
    "Intitulé": ("Name", "العنوان"),
    "Ex. Partiel d'analyse": ("E.g. Calculus midterm", "مثال: امتحان التحليل"),
    "Donne un intitulé à l'examen.": ("Give the exam a name.", "أعطِ عنوانًا للامتحان."),
    "Aucun examen à venir": ("No upcoming exams", "لا توجد امتحانات قادمة"),
    "Ajoute tes examens pour voir le compte à rebours.": ("Add your exams to see the countdown.", "أضف امتحاناتك لترى العد التنازلي."),
    "C'est aujourd'hui !": ("It's today!", "إنه اليوم!"),
    "jour restant": ("day left", "يوم متبقٍ"),
    "jours restants": ("days left", "أيام متبقية"),
    "➕ Ajouter un créneau": ("➕ Add a time slot", "➕ إضافة حصة"),
    "Jour": ("Day", "اليوم"),
    "Début": ("Start", "البداية"),
    "Fin": ("End", "النهاية"),
    "Salle": ("Room", "القاعة"),
    "Ajouter le créneau": ("Add the slot", "إضافة الحصة"),
    "L'heure de fin doit être après l'heure de début.": ("The end time must be after the start time.",
                                                          "يجب أن يكون وقت النهاية بعد وقت البداية."),
    "Emploi du temps vide": ("Empty timetable", "جدول الحصص فارغ"),
    "Ajoute tes cours de la semaine pour les voir ici.": ("Add your weekly classes to see them here.",
                                                          "أضف حصص الأسبوع لتراها هنا."),
    "🗑️ Gérer les créneaux": ("🗑️ Manage time slots", "🗑️ إدارة الحصص"),

    # --- Notes ---
    "Une idée, une formule, un rappel ? Note-le avant de l'oublier.": ("An idea, a formula, a reminder? Write it down before you forget.",
                                                                      "فكرة، صيغة، تذكير؟ دوّنها قبل أن تنساها."),
    "Nouvelle note": ("New note", "ملاحظة جديدة"),
    "Ex. Formules de trigo": ("E.g. Trig formulas", "مثال: صيغ حساب المثلثات"),
    "Contenu": ("Content", "المحتوى"),
    "Couleur": ("Color", "اللون"),
    "Menthe": ("Mint", "نعناعي"),
    "Lavande": ("Lavender", "لافندر"),
    "Pêche": ("Peach", "خوخي"),
    "Miel": ("Honey", "عسلي"),
    "Neige": ("Snow", "ثلجي"),
    "📌 Ajouter": ("📌 Add", "📌 إضافة"),
    "Sans titre": ("Untitled", "بدون عنوان"),
    "La note est vide.": ("The note is empty.", "الملاحظة فارغة."),
    "🔎 Rechercher dans mes notes": ("🔎 Search my notes", "🔎 البحث في ملاحظاتي"),
    "🔎 Rechercher dans mes notes…": ("🔎 Search my notes…", "🔎 البحث في ملاحظاتي…"),
    "Aucune note": ("No notes", "لا توجد ملاحظات"),
    "Tes notes apparaîtront ici sous forme de post-it.": ("Your notes will show up here as sticky notes.",
                                                          "ستظهر ملاحظاتك هنا على شكل أوراق لاصقة."),
    "Désépingler": ("Unpin", "إلغاء التثبيت"),
    "📌 Épingler": ("📌 Pin", "📌 تثبيت"),

    # --- Moyenne ---
    "Saisis tes notes avec leurs coefficients : la moyenne pondérée se calcule toute seule.":
        ("Enter your grades with their weights: the weighted average is calculated automatically.",
         "أدخل نقطك مع معاملاتها: يُحسب المعدل الموزون تلقائيًا."),
    "Très bien 🏆": ("Excellent 🏆", "حسن جدًا 🏆"),
    "Bien 🌟": ("Very good 🌟", "حسن 🌟"),
    "Assez bien 👍": ("Good 👍", "مستحسن 👍"),
    "Passable ✅": ("Pass ✅", "مقبول ✅"),
    "En dessous de 10 💪": ("Below 10 💪", "أقل من 10 💪"),
    "Ajouter une note": ("Add a grade", "إضافة نقطة"),
    "Évaluation": ("Assessment", "التقييم"),
    "Ex. Contrôle n°2": ("E.g. Test no. 2", "مثال: الفرض رقم 2"),
    "Note": ("Grade", "النقطة"),
    "Sur": ("Out of", "من"),
    "Coef": ("Weight", "المعامل"),
    "La note ne peut pas dépasser le barème.": ("The grade cannot exceed the maximum.", "لا يمكن أن تتجاوز النقطة السلّم."),
    "🔮 Simulateur": ("🔮 Simulator", "🔮 المحاكي"),
    "Quelle note viser au prochain devoir ?": ("What grade to aim for on the next test?", "ما النقطة المطلوبة في الفرض القادم؟"),
    "Moyenne visée": ("Target average", "المعدل المستهدف"),
    "Coef du devoir": ("Test weight", "معامل الفرض"),
    "🎉 Objectif déjà assuré, même avec 0/20 !": ("🎉 Goal already secured, even with 0/20!", "🎉 الهدف مضمون حتى مع 0/20!"),
    "Il faudrait <b>{note}/20</b> : objectif hors de portée en un seul devoir. Vise plusieurs bonnes notes !":
        ("You would need <b>{note}/20</b>: out of reach in a single test. Aim for several good grades!",
         "ستحتاج إلى <b>{note}/20</b>: هدف بعيد المنال في فرض واحد. استهدف عدة نقط جيدة!"),
    "Il te faut au moins <b>{note} / 20</b> au prochain devoir.": ("You need at least <b>{note} / 20</b> on the next test.",
                                                                   "تحتاج إلى <b>{note} / 20</b> على الأقل في الفرض القادم."),
    "Aucune note pour l'instant": ("No grades yet", "لا توجد نقط بعد"),
    "Ajoute ta première note pour voir ta moyenne.": ("Add your first grade to see your average.", "أضف نقطتك الأولى لترى معدلك."),
    "Moyenne générale": ("Overall average", "المعدل العام"),
    "Par matière": ("By subject", "حسب المادة"),
    "{n} note(s) · coef total {coef}": ("{n} grade(s) · total weight {coef}", "{n} نقطة · مجموع المعاملات {coef}"),
    "Moyennes par matière": ("Averages by subject", "المعدلات حسب المادة"),
    "📋 Toutes mes notes ({n})": ("📋 All my grades ({n})", "📋 كل نقطي ({n})"),
    "coef {coef}": ("weight {coef}", "المعامل {coef}"),

    # --- Statistiques ---
    "Regarde le chemin parcouru — la régularité paie toujours.": ("Look how far you've come — consistency always pays off.",
                                                                  "انظر إلى الطريق الذي قطعته — الانتظام يؤتي ثماره دائمًا."),
    "de travail au total": ("of work in total", "من العمل في المجموع"),
    "jours actifs": ("active days", "أيام نشطة"),
    "≈ {duree}/jour": ("≈ {duree}/day", "≈ {duree}/يوم"),
    "tâches terminées": ("tasks completed", "مهام منجزة"),
    "Pas encore de données": ("No data yet", "لا توجد بيانات بعد"),
    "Enregistre tes sessions de travail (page Focus) pour voir tes statistiques.":
        ("Log your study sessions (Focus page) to see your statistics.", "سجّل جلسات عملك (صفحة التركيز) لترى إحصائياتك."),
    "🗓️ Calendrier d'activité": ("🗓️ Activity calendar", "🗓️ تقويم النشاط"),
    "Chaque case = un jour. Plus c'est vert, plus tu as travaillé.": ("Each square = one day. The greener, the more you worked.",
                                                                      "كل مربع = يوم. كلما كان أكثر خضرة، عملت أكثر."),
    "Moins": ("Less", "أقل"),
    "Plus": ("More", "أكثر"),
    "Temps par matière": ("Time by subject", "الوقت حسب المادة"),
    "14 derniers jours": ("Last 14 days", "آخر 14 يومًا"),
    "Aucune session ces 14 derniers jours.": ("No sessions in the last 14 days.", "لا توجد جلسات في آخر 14 يومًا."),
    "Répartition": ("Breakdown", "التوزيع"),
    "Depuis le début": ("Since the start", "منذ البداية"),
    "🃏 Mémorisation des flashcards": ("🃏 Flashcard memorization", "🃏 حفظ البطاقات"),
    "Nombre de cartes dans chaque boîte de Leitner": ("Number of cards in each Leitner box", "عدد البطاقات في كل صندوق لايتنر"),
    "Aucune flashcard pour l'instant.": ("No flashcards yet.", "لا توجد بطاقات بعد."),
    "📊 Semaine par semaine": ("📊 Week by week", "📊 أسبوعًا بأسبوع"),
    "Total de minutes sur les 8 dernières semaines": ("Total minutes over the last 8 weeks", "مجموع الدقائق خلال آخر 8 أسابيع"),

    # --- Profil ---
    "Membre depuis le {date}": ("Member since {date}", "عضو منذ {date}"),
    "Informations": ("Information", "المعلومات"),
    "Avatar": ("Avatar", "الصورة الرمزية"),
    "Niveau": ("Level", "المستوى"),
    "🎯 Objectif de travail par semaine (heures)": ("🎯 Weekly study goal (hours)", "🎯 هدف الدراسة الأسبوعي (ساعات)"),
    "Profil mis à jour ✅": ("Profile updated ✅", "تم تحديث الملف الشخصي ✅"),
    "🔒 Mot de passe": ("🔒 Password", "🔒 كلمة المرور"),
    "Mot de passe actuel": ("Current password", "كلمة المرور الحالية"),
    "Nouveau mot de passe": ("New password", "كلمة المرور الجديدة"),
    "Changer le mot de passe": ("Change password", "تغيير كلمة المرور"),
    "Au moins 6 caractères.": ("At least 6 characters.", "6 أحرف على الأقل."),
    "Les deux mots de passe ne correspondent pas.": ("The two passwords do not match.", "كلمتا المرور غير متطابقتين."),
    "Mot de passe actuel incorrect.": ("Current password is incorrect.", "كلمة المرور الحالية غير صحيحة."),
    "Mot de passe modifié.": ("Password changed.", "تم تغيير كلمة المرور."),
    "⚠️ Zone de danger": ("⚠️ Danger zone", "⚠️ منطقة الخطر"),
    "Supprimer ton compte efface **définitivement** tes cours, flashcards, notes et statistiques.":
        ("Deleting your account **permanently** erases your courses, flashcards, notes and statistics.",
         "حذف حسابك يمحو دروسك وبطاقاتك وملاحظاتك وإحصائياتك **نهائيًا**."),
    "Tape SUPPRIMER pour confirmer": ("Type SUPPRIMER to confirm", "اكتب SUPPRIMER للتأكيد"),
    "Supprimer mon compte": ("Delete my account", "حذف حسابي"),

    # --- Notes IA (Gemini) ---
    "L'assistant IA n'est pas configuré : ajoute la clé API dans .streamlit/secrets.toml.":
    ("The AI assistant is not set up: add the API key to .streamlit/secrets.toml.", "مساعد الذكاء الاصطناعي غير مُعدّ: أضف مفتاح API في الملف .streamlit/secrets.toml."),
    "L'assistant n'a pas renvoyé de réponse. Réessaie.":
    ("The assistant did not return an answer. Try again.", "لم يُرجع المساعد إجابة. حاول مجددًا."),
    "L'assistant n'a pas pu répondre : {erreur}":
    ("The assistant could not answer: {erreur}", "تعذّر على المساعد الرد: {erreur}"),
    "L'assistant est très sollicité en ce moment. Réessaie dans quelques minutes.":
    ("The assistant is very busy right now. Try again in a few minutes.", "المساعد مشغول جدًا حاليًا. حاول بعد بضع دقائق."),
    "La clé de l'assistant IA n'est pas valide. Vérifie-la dans .streamlit/secrets.toml.":
    ("The AI assistant key is not valid. Check it in .streamlit/secrets.toml.", "مفتاح مساعد الذكاء الاصطناعي غير صالح. تحقق منه في الملف .streamlit/secrets.toml."),
    "notes IA": ("AI notes", "ملاحظات الذكاء الاصطناعي"),
    "📝 Notes IA": ("📝 AI notes", "📝 ملاحظات ذكية"),
    "📝 Notes de révision": ("📝 Study notes", "📝 ملاحظات المراجعة"),
    "L'assistant lit ton cours et garde l'essentiel : titres, idées clés et termes importants en gras.":
    ("The assistant reads your course and keeps the essentials: headings, key ideas and important terms in bold.", "يقرأ المساعد درسك ويحتفظ بالأساسي: العناوين والأفكار الرئيسية والمصطلحات المهمة بخط عريض."),
    "Langue des notes": ("Notes language", "لغة الملاحظات"),
    "🔄 Régénérer les notes": ("🔄 Regenerate notes", "🔄 إعادة إنشاء الملاحظات"),
    "✨ Générer les notes avec l'IA": ("✨ Generate notes with AI", "✨ إنشاء الملاحظات بالذكاء الاصطناعي"),
    "✏️ Modifier les notes": ("✏️ Edit notes", "✏️ تعديل الملاحظات"),
    "Astuce : plus le texte du cours est complet, meilleures seront les notes générées par l'IA.":
        ("Tip: the more complete the course text, the better the AI notes.", "نصيحة: كلما كان نص الدرس أكمل، كانت ملاحظات الذكاء الاصطناعي أفضل."),
    "Prêtes": ("Ready", "جاهزة"),
    "À générer": ("Not yet", "لم تُنشأ بعد"),
    "Crée une clé gratuite sur aistudio.google.com, puis ajoute dans .streamlit/secrets.toml la ligne :  GEMINI_API_KEY = \"ta-clé\"  et relance l'application.":
        ("Create a free key on aistudio.google.com, then add this line to .streamlit/secrets.toml:  GEMINI_API_KEY = \"your-key\"  and restart the app.",
         "أنشئ مفتاحًا مجانيًا على aistudio.google.com، ثم أضف في الملف .streamlit/secrets.toml السطر:  GEMINI_API_KEY = \"your-key\"  وأعد تشغيل التطبيق."),
    "Assistant IA non configuré":
    ("AI assistant not set up", "مساعد الذكاء الاصطناعي غير مُعدّ"),
    "Pas encore de notes pour ce cours": ("No notes for this course yet", "لا توجد ملاحظات لهذا الدرس بعد"),
    "Clique sur « Générer » : tes notes seront prêtes en quelques secondes.":
        ("Click “Generate”: your notes will be ready in a few seconds.", "اضغط على «إنشاء»: ستكون ملاحظاتك جاهزة في ثوانٍ."),
    "Format Markdown : # titre, ## partie, - puce, **gras**.":
        ("Markdown format: # title, ## section, - bullet, **bold**.", "صيغة Markdown: # عنوان، ## قسم، - نقطة، **عريض**."),
    "Notes": ("Notes", "الملاحظات"),
    "💾 Enregistrer les notes": ("💾 Save notes", "💾 حفظ الملاحظات"),
    "Mis à jour le {date}": ("Updated on {date}", "حُدّث في {date}"),
    "⬇️ Télécharger les notes (.md)": ("⬇️ Download notes (.md)", "⬇️ تنزيل الملاحظات (.md)"),
    "Préparation de tes notes…":
    ("Preparing your notes…", "جارٍ إعداد ملاحظاتك…"),
    "Notes enregistrées ✅": ("Notes saved ✅", "تم حفظ الملاحظات ✅"),
    "🌐 Langue de l'application": ("🌐 App language", "🌐 لغة التطبيق"),
    "Le changement est immédiat et enregistré dans ton compte.":
        ("The change is instant and saved to your account.", "التغيير فوري ويُحفظ في حسابك."),
    "Ajoute tes cartes à la main ou importe-les en une fois.":
        ("Add your cards by hand or import them all at once.", "أضف بطاقاتك يدويًا أو استوردها دفعة واحدة."),
    "L'assistant est très sollicité en ce moment. Réessaie dans une minute.":
    ("The assistant is very busy right now. Try again in a minute.", "المساعد مشغول جدًا حاليًا. حاول بعد دقيقة."),

    # --- Flashcards IA ---
    "✨ Générer avec l'IA": ("✨ Generate with AI", "✨ إنشاء بالذكاء الاصطناعي"),
    "➕ Ajouter à la main": ("➕ Add by hand", "➕ إضافة يدوية"),
    "✨ Flashcards générées par l'IA": ("✨ AI-generated flashcards", "✨ بطاقات بالذكاء الاصطناعي"),
    "Choisis un cours : l'assistant repère les notions importantes et en fait des cartes.":
    ("Pick a course: the assistant finds the important concepts and turns them into cards.", "اختر درسًا: يحدد المساعد المفاهيم المهمة ويحوّلها إلى بطاقات."),
    "Ajoute un cours pour générer des flashcards.": ("Add a course to generate flashcards.", "أضف درسًا لإنشاء البطاقات."),
    "Nombre de cartes": ("Number of cards", "عدد البطاقات"),
    "Langue des cartes": ("Cards language", "لغة البطاقات"),
    "✨ Générer les flashcards": ("✨ Generate flashcards", "✨ إنشاء البطاقات"),
    "Préparation de tes flashcards…":
    ("Preparing your flashcards…", "جارٍ إعداد بطاقاتك…"),
    "Aucune carte n'a pu être créée. Réessaie.":
    ("No card could be created. Try again.", "تعذّر إنشاء أي بطاقة. حاول مجددًا."),
    "L'assistant a renvoyé une réponse illisible. Réessaie.":
    ("The assistant returned an unreadable answer. Try again.", "أعاد المساعد إجابة غير مفهومة. حاول مجددًا."),
    "{n} cartes proposées pour « {titre} ». Décoche celles que tu ne veux pas garder.":
        ("{n} cards suggested for “{titre}”. Uncheck the ones you don't want to keep.",
         "{n} بطاقة مقترحة لـ «{titre}». ألغِ تحديد ما لا تريد الاحتفاظ به."),
    "➕ Ajouter {n} carte(s) à mes flashcards": ("➕ Add {n} card(s) to my flashcards", "➕ أضف {n} بطاقة إلى بطاقاتي"),
    "{n} carte(s) ajoutée(s) 🃏": ("{n} card(s) added 🃏", "تمت إضافة {n} بطاقة 🃏"),
    "🃏 Transformer ces notes en flashcards": ("🃏 Turn these notes into flashcards", "🃏 حوّل هذه الملاحظات إلى بطاقات"),
    "🃏 Flashcards proposées": ("🃏 Suggested flashcards", "🃏 البطاقات المقترحة"),
    "🧠 Réviser mes flashcards": ("🧠 Review my flashcards", "🧠 راجع بطاقاتي"),
}