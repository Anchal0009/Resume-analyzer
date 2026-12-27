import json
from xml.sax.saxutils import escape
from reportlab.platypus import SimpleDocTemplate, Paragraph
from reportlab.lib.styles import getSampleStyleSheet
from flask import Blueprint, render_template, request, redirect, url_for, flash, current_app
from flask_login import login_required, current_user
from flask import make_response, abort
from io import BytesIO
from reportlab.lib.pagesizes import A4
from werkzeug.utils import secure_filename
from .extensions import db
from .models import Analysis, User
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
        pasted = request.form.get("resume_text", "").strip()
        has_file = bool(uploaded and uploaded.filename)
        if not (has_file or pasted) or not job_description:
            flash("Add a resume (file or text) and paste the job description.", "error")
            return redirect(url_for("main.analyze"))
        if not 30 <= len(job_description) <= 20000:
            flash("Please enter a more complete job description (30 to 20,000 characters).", "error")
            return redirect(url_for("main.analyze"))
        try:
            resume_text = extract_text(uploaded) if has_file else pasted
            if len(resume_text.strip()) < 40:
                raise ValueError("Could not read enough text. Use a text-based PDF/DOCX or paste the text.")
            result = analyze_resume(resume_text, job_description)
            safe_name = (secure_filename(uploaded.filename)[:255] or "resume") if has_file else "Pasted resume"
            record = Analysis(
                user_id=current_user.id,
                details=json.dumps(result),
                filename=safe_name,
                job_description=job_description,
                score=result["score"],
                matched_skills=", ".join(result["matched_skills"]),
                missing_skills=", ".join(result["missing_skills"])
            )
            db.session.add(record)
            db.session.commit()
            return redirect(url_for("main.history_detail", analysis_id=record.id))
        except ValueError as exc:
            flash(str(exc), "error")
        except Exception:
            current_app.logger.exception("Resume analysis failed")
            flash("Could not analyze this file. Check the format and try again.", "error")
        return redirect(url_for("main.analyze"))
    return render_template("analyze.html")


@main_bp.route("/report/<int:analysis_id>.pdf")
@login_required
def download_report(analysis_id):
    record = Analysis.query.filter_by(id=analysis_id, user_id=current_user.id).first_or_404()
    buf = BytesIO()
    css = getSampleStyleSheet()
    r = load_result(record)
    rows = [("Title", "ResumeIQ Analysis Report"), ("Normal", f"Resume: {record.filename}"),
            ("Heading2", f"Overall score: {record.score:.1f}%"),
            ("Heading3", "Matched skills"), ("Normal", record.matched_skills or "None"),
            ("Heading3", "Missing skills"), ("Normal", record.missing_skills or "None"),
            ("Heading3", "Suggestions"), *[("Normal", "- " + t) for t in r["suggestions"]],
            ("Italic", "This score is an estimate, not a hiring probability.")]
    SimpleDocTemplate(buf, pagesize=A4).build([Paragraph(escape(t), css[s]) for s, t in rows])
    response = make_response(buf.getvalue())
    response.headers["Content-Type"] = "application/pdf"
    response.headers["Content-Disposition"] = f'attachment; filename="resumeiq_report_{record.id}.pdf"'
    return response

@main_bp.route("/admin")
@login_required
def admin_dashboard():
    if current_user.role != "admin":
        abort(403)
    users = User.query.order_by(User.id.desc()).all()
    analyses = Analysis.query.order_by(Analysis.created_at.desc()).limit(50).all()
    return render_template("admin.html", users=users, analyses=analyses)

def load_result(record):
    if record.details:
        return json.loads(record.details)
    return {"score": record.score, "matched_skills": [x for x in record.matched_skills.split(", ") if x],
            "missing_skills": [x for x in record.missing_skills.split(", ") if x],
            "suggestions": ["Run a new analysis to get the detailed breakdown."]}

@main_bp.route("/history/<int:analysis_id>")
@login_required
def history_detail(analysis_id):
    record = Analysis.query.filter_by(id=analysis_id, user_id=current_user.id).first_or_404()
    return render_template("result.html", result=load_result(record), filename=record.filename, analysis_id=record.id)

@main_bp.route("/history/<int:analysis_id>/delete", methods=["POST"])
@login_required
def delete_analysis(analysis_id):
    db.session.delete(Analysis.query.filter_by(id=analysis_id, user_id=current_user.id).first_or_404())
    db.session.commit()
    flash("Analysis deleted.", "success")
    return redirect(url_for("main.dashboard"))
