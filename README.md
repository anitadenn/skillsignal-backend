# SkillSignal backend

SkillSignal's backend is a FastAPI service. It accepts a PDF resume, extracts
its text, looks up a public GitHub profile and repository metadata, and returns
a skill map with evidence details for the React dashboard.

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
    "username": "octocat",
    "repo_count": 8,
    "scanned_repo_count": 8,
    "followers": 5,
    "total_stars": 21,
    "total_forks": 3,
    "languages": {"Python": 3, "JavaScript": 2},
    "top_topics": [{"name": "api", "repositories": 2}],
    "repositories": []
  },
  "skill_map": {
    "python": {
      "label": "Python",
      "category": "Backend",
      "score": 62,
      "resume": true,
      "github": 2,
      "resume_mentions": 2,
      "resume_points": 30,
      "github_language_repositories": 2,
      "github_metadata_repositories": 1,
      "github_repositories": 2,
      "github_points": 32,
      "evidence_confidence": {
        "level": "stronger",
        "source_count": 2,
        "explanation": "Matching signals appear in both sources, with repeated matches in at least one source.",
        "is_statistical_probability": false
      },
      "evidence": {
        "resume_terms": ["python"],
        "github_language_points": 24,
        "github_metadata_points": 8,
        "repositories": []
      }
    }
  }
}
```

The actual response also includes `analysis`, which provides the score scale,
the measured and unmeasured evaluation criteria, résumé extraction and GitHub
scan coverage, and the analyzer's limitations. Adding this field and each
skill's `evidence_confidence` preserves the existing top-level `github_data`
and `skill_map` response fields. The actual response includes repository
examples and all skills in the catalog; the empty arrays above are shortened
for readability.

Each skill score is heuristic evidence points out of 100, not a percent or
proficiency rating. It combines:

- Resume matches: 15 points per distinct mention, up to 45.
- Matching primary-language repositories: 12 points each, up to 35.
- Matching repository names, descriptions, or topics: 8 points each, up to 20.

Forked repositories are excluded from skill scoring. Repository evidence is
limited to five examples per skill, while the score counts all matching
repositories in the scan. Repeated matches are reflected only through these
scoring components and their caps; consistency is not separately scored.
GitHub repository information includes public repo counts, primary-language
counts, topic counts, stars, forks, and the most recently updated public
repositories.

The analyzer scans up to the 500 most recently updated repositories. If the
profile has more, `has_more_repositories` is true and the dashboard identifies
the sample size. An optional `GITHUB_TOKEN` environment variable raises the
GitHub API rate limit; keep the token on the backend and never expose it to
Vite/client-side code.

GitHub profile snapshots are cached in backend memory for five minutes to
reduce duplicate API calls and rate-limit pressure. Restarting the process
clears the cache.

The `evidence_confidence.level` value is a qualitative coverage label based on
whether matching evidence appears in the résumé, GitHub, and/or multiple
matching instances. It is not a calibrated or statistical probability and does
not affect the score.

Skill matching is phrase/keyword-based. The analyzer can miss context,
synonyms, and skills not named explicitly. Repository languages and metadata
are broad project signals: it does not read source code, verify claims or
authorship, assess code quality, or measure proficiency, years of experience,
or skill recency. Private repositories are not included. Repository update
dates are shown for context but are not used in scoring. Review the evidence
examples rather than treating the score as a hiring or readiness decision.

### `POST /resume`

Accepts a PDF in the `file` multipart field and returns up to the first 1,000
characters of extracted text.

### `GET /github/{username}`

Returns public profile counts, a bounded scan of repository details, language
and topic aggregates, and repository stars/forks. GitHub rate limits and
network failures are returned as explicit API errors.

### `POST /newsletter`

Accepts JSON such as `{"email":"person@example.com"}`. Valid addresses are
normalized and stored in the local SQLite database at
`data/newsletter.sqlite3`. Repeated sign-ups are idempotent and do not reveal
whether an address was already on the list. This demo does not send email or
connect to a newsletter provider.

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
  connection/read timeouts, bounded pagination, and optional backend-only
  token authentication; upstream errors are returned as API errors.
- CORS allows the Vite development origins `localhost:5173` and
  `127.0.0.1:5173`. For deployment, configure the exact frontend origins as a
  comma-separated `SKILLSIGNAL_CORS_ORIGINS` environment variable rather than
  enabling wildcard origins.
- `app/routes/` defines HTTP endpoints; `app/services/` contains PDF parsing,
  GitHub lookup, and skill scoring.

## Before a public deployment

This repository is a local-development-ready demo, not a fully operated
production service. Before making it public:

- Serve the API and frontend over HTTPS. Set `SKILLSIGNAL_CORS_ORIGINS` to the
  exact production frontend origin.
- Add per-IP/user request limits and an overall upload/body limit at the
  reverse proxy; the API currently has no user authentication or distributed
  rate limiter.
- Keep any `GITHUB_TOKEN` in the backend's secret manager, never in the
  frontend build or source control. Monitor upstream API limits and failures.
- Move newsletter subscriptions to a managed, access-controlled database with
  backups and a documented retention policy. Configure verified opt-in,
  unsubscribe handling, and a mail delivery provider before sending email.
- Provide a privacy notice and deletion process for any stored personal data.
- Review score thresholds, skill phrases, and roadmap links against real users
  and clearly retain the explanation that scores are heuristic evidence—not
  validated assessments of skill, employability, or readiness.

## Dependencies

The runtime packages are listed in [`requirements.txt`](requirements.txt):
FastAPI, Uvicorn, pdfplumber, Requests, and python-multipart.

Run the backend unit tests from this directory:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```
