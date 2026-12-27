import re
from sklearn.feature_extraction.text import TfidfVectorizer, ENGLISH_STOP_WORDS
from sklearn.metrics.pairwise import cosine_similarity

SKILLS = """python,java,javascript,typescript,c,c++,c#,php,sql,mysql,postgresql,mongodb,html,css,react,angular,vue,node.js,express,flask,django,fastapi,spring boot,rest api,
machine learning,deep learning,nlp,data science,data analysis,pandas,numpy,scikit-learn,tensorflow,pytorch,power bi,tableau,excel,
git,github,docker,kubernetes,aws,azure,gcp,linux,ci/cd,figma,seo,digital marketing,tally,accounting,project management,
communication,teamwork,leadership,problem solving""".replace("\n","").split(",")
ALIASES = {"javascript":["js"],"node.js":["nodejs","node js"],"react":["reactjs","react.js"],"postgresql":["postgres"],
 "rest api":["rest apis","restful"],"machine learning":["ml"],"scikit-learn":["sklearn"],"problem solving":["problem-solving"],"excel":["ms excel"]}

def has(skill, text):
    if skill == "c":
        return bool(re.search(r"(?<![\w.&-])c(?=\s*[,/|)]|\s+(?:programming|language))", text))
    return any(re.search(rf"(?<![\w+#]){re.escape(n)}(?![\w+#])", text) for n in [skill, *ALIASES.get(skill, [])])

def ats_checks(raw):
    low, words = raw.lower(), len(raw.split())
    return [
        ("Email address", bool(re.search(r"[\w.+-]+@[\w-]+\.\w+", raw)), "Add a professional email."),
        ("Phone number", bool(re.search(r"(?:\d[\s-]?){10,}", raw)), "Add your phone number."),
        ("LinkedIn / GitHub", "linkedin" in low or "github" in low, "Add your LinkedIn or GitHub link."),
        ("Education section", "education" in low, "Add an Education heading."),
        ("Skills section", "skills" in low, "Add a Skills heading."),
        ("Projects / Experience", "project" in low or "experience" in low, "Add Projects or Experience."),
        ("Measurable results", bool(re.search(r"\d+\s*(%|\+|users|clients|hours)", low)), "Quantify results, e.g. 'cut load time by 30%'."),
        ("Action verbs", bool(re.search(r"\b(built|developed|designed|led|created|improved|implemented|managed)\b", low)), "Start bullets with verbs like Built or Improved."),
        ("Length (200-900 words)", 200 <= words <= 900, f"Your resume has {words} words; aim for 200-900."),
    ]

def analyze_resume(resume_text, job_description):
    resume, job = (" ".join(t.lower().split()) for t in (resume_text, job_description))
    try:
        m = TfidfVectorizer(stop_words="english", ngram_range=(1, 2), sublinear_tf=True).fit_transform([resume, job])
    except ValueError:
        raise ValueError("Job description needs more meaningful words.")
    similarity = round(float(cosine_similarity(m[0:1], m[1:2])[0][0]) * 100, 1)
    job_skills = [s for s in SKILLS if has(s, job)]
    matched = [s for s in job_skills if has(s, resume)]
    missing = [s for s in job_skills if s not in matched]
    words = [w for w in re.findall(r"[a-z][a-z-]{3,}", job) if w not in ENGLISH_STOP_WORDS]
    top = sorted(set(words), key=lambda w: (-words.count(w), w))[:20]
    keywords = [w for w in top if w not in resume][:10]
    checks = ats_checks(resume_text)
    ats = round(100 * sum(ok for _, ok, _ in checks) / len(checks))
    coverage = round(100 * (len(top) - len([w for w in top if w not in resume])) / max(len(top), 1))
    skill = round(100 * len(matched) / len(job_skills)) if job_skills else coverage
    score = round(0.5 * skill + 0.2 * coverage + 0.3 * ats, 1)
    tips = [f"If you really know {s}, show it in a project or your skills section." for s in missing[:6]]
    tips += [fix for _, ok, fix in checks if not ok]
    return {"score": score, "skill_score": skill, "keyword_score": coverage, "ats_score": ats, "similarity": similarity,
            "matched_skills": matched, "missing_skills": missing, "keywords": keywords,
            "checks": [[n, ok] for n, ok, _ in checks],
            "suggestions": tips or ["Strong match. Proofread and add measurable outcomes."]}
