from pathlib import Path
from flask import Blueprint, render_template, request, redirect, url_for, flash, current_app
from flask_login import login_required, current_user
from werkzeug.utils import secure_filename
from .extensions import db
from .models import Analysis
from .services.parser import extract_text
from .services.analyzer import analyze_resume

main_bp = Blueprint("main", __name__)

@main_bp.route("/")
def home():
    return redirect(url_for("main.dashboard")) if current_user.is_authenticated else render_template("home.html")

@main_bp.route("/dashboard")
@login_required
def dashboard():
    analyses = Analysis.query.filter_by(user_id=current_user.id).order_by(Analysis.created_at.desc()).all()
    return render_template("dashboard.html", analyses=analyses)

@main_bp.route("/analyze", methods=["GET", "POST"])
@login_required
def analyze():
    if request.method == "POST":
        uploaded = request.files.get("resume")
        job_description = request.form.get("job_description", "").strip()
        if not uploaded or not uploaded.filename or not job_description:
            flash("Upload a resume and paste the job description.", "error")
            return redirect(url_for("main.analyze"))
        if len(job_description) < 30:
            flash("Please enter a more complete job description (at least 30 characters).", "error")
            return redirect(url_for("main.analyze"))
        try:
            resume_text = extract_text(uploaded)
            result = analyze_resume(resume_text, job_description)
            safe_name = secure_filename(uploaded.filename)[:255] or "resume"
            record = Analysis(
                user_id=current_user.id,
                filename=safe_name,
                job_description=job_description,
                score=result["score"],
                matched_skills=", ".join(result["matched_skills"]),
                missing_skills=", ".join(result["missing_skills"])
            )
            db.session.add(record)
            db.session.commit()
            return render_template("result.html", result=result, filename=safe_name, analysis_id=record.id)
        except ValueError as exc:
            flash(str(exc), "error")
        except Exception:
            current_app.logger.exception("Resume analysis failed")
            flash("Could not analyze this file. Check the format and try again.", "error")
        return redirect(url_for("main.analyze"))
    return render_template("analyze.html")

@main_bp.route("/history/<int:analysis_id>")
@login_required
def history_detail(analysis_id):
    record = Analysis.query.filter_by(id=analysis_id, user_id=current_user.id).first_or_404()
    result = {
        "score": record.score,
        "matched_skills": [x for x in record.matched_skills.split(", ") if x],
        "missing_skills": [x for x in record.missing_skills.split(", ") if x]
    }
    return render_template("result.html", result=result, filename=record.filename, analysis_id=record.id)
