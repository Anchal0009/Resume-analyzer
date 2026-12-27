# ResumeIQ
Resume vs job description analyzer (Flask): skill match, keyword coverage, ATS checklist, history, PDF report.

## Run locally
    pip install -r requirements.txt
    python run.py

## Deploy
Render > New > Blueprint > select this repo, then set DATABASE_URL (Postgres) and ADMIN_EMAIL.
Register the admin email yourself first: emails are not verified.
