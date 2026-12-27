import re
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

SKILLS = [
    "python", "java", "javascript", "typescript", "c++", "sql", "mysql",
    "postgresql", "mongodb", "html", "css", "react", "node.js", "flask",
    "django", "fastapi", "machine learning", "deep learning", "data science",
    "data analysis", "pandas", "numpy", "scikit-learn", "tensorflow", "pytorch",
    "power bi", "tableau", "git", "github", "docker", "aws", "azure",
    "rest api", "linux", "problem solving", "communication"
]

def _normalise(text):
    return re.sub(r"\s+", " ", text.lower())

def analyze_resume(resume_text, job_description):
    resume = _normalise(resume_text)
    job = _normalise(job_description)
    vectorizer = TfidfVectorizer(stop_words="english", ngram_range=(1, 2))
    matrix = vectorizer.fit_transform([resume, job])
    similarity = float(cosine_similarity(matrix[0:1], matrix[1:2])[0][0])
    score = round(similarity * 100, 1)

    job_skills = [s for s in SKILLS if s in job]
    matched = [s for s in job_skills if s in resume]
    missing = [s for s in job_skills if s not in resume]
    return {
        "score": score,
        "matched_skills": matched,
        "missing_skills": missing,
        "job_skills": job_skills
    }
