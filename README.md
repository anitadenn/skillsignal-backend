# SkillSignal backend

SkillSignal's backend is a FastAPI service. It accepts a PDF resume, extracts
its text, looks up the primary languages in a public GitHub user's repositories,
and returns a skill map for the React dashboard.

## Requirements

- Python 3.10+
- GitHub API access from the machine running the backend

## Set up and run on Windows

Open PowerShell in this directory:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

Keep the terminal open. The API is available at <http://127.0.0.1:8000>, and
interactive API documentation is at <http://127.0.0.1:8000/docs>. Stop the
development server with **Ctrl+C**.

Run the React frontend in another terminal. Its setup instructions are in
[`../skillsignal-frontend/skillsignals-frontend/README.md`](../skillsignal-frontend/skillsignals-frontend/README.md).

## API

### `GET /`

Returns a simple API status response.

### `POST /analyze`

Accepts `multipart/form-data`:

- `github_username` — a public GitHub username.
- `resume_file` — a PDF file, at most 10 MB.

Successful responses retain this shape:

```json
{
  "github_data": {
    "repo_count": 2,
    "languages": {
      "Python": 1,
      "JavaScript": 1
    }
  },
  "skill_map": {
    "python": {
      "score": 100,
      "resume": true,
      "github": 1
    }
  }
}
```

The full `skill_map` contains the skills recognized by
`app/services/skill_extractor.py`. A resume keyword match contributes 40
points. GitHub language counts are normalized against the most common
recognized language and contribute up to 60 points. Scores are estimates, not
a measure of proficiency: resume matching is keyword-based, and GitHub uses
each repository's primary language rather than inspecting source files.

### `POST /resume`

Accepts a PDF in the `file` multipart field and returns up to the first 1,000
characters of extracted text.

### `GET /github/{username}`

Returns a public user's repository count and primary-language counts.

### `POST /newsletter`

Accepts JSON such as `{"email":"person@example.com"}`. Valid addresses are
normalized and stored in the local SQLite database at
`data/newsletter.sqlite3`. Duplicate subscriptions return HTTP 409. This demo
does not send email or connect to a newsletter provider.

To select another database location, set `SKILLSIGNAL_NEWSLETTER_DB` before
starting Uvicorn:

```powershell
$env:SKILLSIGNAL_NEWSLETTER_DB = "C:\path\to\newsletter.sqlite3"
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

The database contains subscribers' email addresses. Keep it out of source
control, restrict file access in deployed environments, and follow applicable
privacy and retention requirements. Add an email provider, consent/confirmation
flow, and unsubscribe mechanism before using the newsletter with real users.

## Implementation and safety notes

- Resume uploads are size-limited, checked for a PDF signature, parsed in
  memory, and are not written to an application-managed file.
- GitHub usernames are validated before use in API requests. Requests have
  connection/read timeouts, and upstream errors are returned as API errors.
- CORS allows the Vite development origins `localhost:5173` and
  `127.0.0.1:5173`. Update `app/main.py` deliberately when deploying a frontend
  on another origin.
- `app/routes/` defines HTTP endpoints; `app/services/` contains PDF parsing,
  GitHub lookup, and skill scoring.

## Dependencies

The runtime packages are listed in [`requirements.txt`](requirements.txt):
FastAPI, Uvicorn, pdfplumber, Requests, and python-multipart.
