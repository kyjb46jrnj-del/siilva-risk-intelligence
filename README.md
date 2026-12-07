# SIILVA Risk Intelligence — development prototype

Windows Anaconda Prompt: extract ZIP, cd into siilva, then:

```
conda create -n siilva python=3.12 -y
conda activate siilva
pip install -r requirements.txt
python -c "import secrets; print(secrets.token_hex(32))"
set SECRET_KEY=PASTE_GENERATED_VALUE_HERE
flask --app app init-db
flask --app app create-admin
flask --app app run
```
Open http://127.0.0.1:5000. Register a separate client account and upload synthetic files. Sign in as admin and visit /admin to update status and partner. Sign back in as client to see changes. SQLite lives in instance/siilva.db; document bytes are stored in Document.data. Do not commit instance/ or secrets.

Founder photos: put founder1.jpg and founder2.jpg in static/ and change the `{% if false %}` condition in templates/about.html to `{% if true %}`; edit names and bios there. Edit draft vision/mission and terms before publication.

Public staging: create a private Git repository with these files; create a Render Python web service and PostgreSQL database. Set DATABASE_URL to the database connection string, SECRET_KEY to a persistent random secret, PRODUCTION=1. Build command: pip install -r requirements.txt. Start command: flask --app app init-db && gunicorn app:app. Create admin through a private service shell using flask --app app create-admin (shell availability depends on hosting plan). The host provides an HTTPS URL; configure a custom domain if desired. Do not expose real financial data on this prototype.

Before production: implement email verification, password reset, MFA for admins, rate limiting, malware scanning and file signature validation, audit logs, encryption at rest and backups, retention/deletion workflows, consent version tracking, legal review (POPIA and applicable credit regulation), partner-sharing authorization, monitoring and security testing. Database schema changes should use migrations. The current prototype stores files in the database as requested; consider private object storage for scale. No automatic lender transmission or credit scoring is implemented. Status updates are manual. Hosting is not provisioned by this package.
