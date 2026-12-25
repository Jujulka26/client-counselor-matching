# Client-Counselor Matching

A web app that matches people with a counselor who fits them. Clients answer a short questionnaire, a machine learning model ranks the counselors, and a coordinator reviews each request.

![Match results](docs/match-results.png)

## What it does

**Clients**
- Answer three short steps and see their best matches, with the reasons behind each score
- Browse all counselors, chat with Mira (an AI guide) and send an enquiry

**Admins**
- Approve or close requests. Each counselor holds up to 5 open cases
- Add, edit and delete counselors, and answer enquiries
- Train the model on a new dataset, compare the results and choose which version is live

## How matching works

1. Counselors who do not speak the client's language, are not free at the chosen time or are fully booked are left out.
2. LightGBM and CatBoost each predict how likely a good match is, and the two results are averaged.
3. Counselors who specialise in the client's concern always rank above those in a related field.
4. SHAP values show what raised or lowered the score.

The model learns from **synthetic data** made by `ml/datascript.py`. The sample counselors are made up too.

## Built with

| Part | Tools |
|---|---|
| Website | Streamlit |
| Backend | FastAPI, MySQL or MariaDB |
| Model | scikit-learn, LightGBM, CatBoost, SHAP |
| AI chat | Google Gemini |
| Email | Resend |

## Run it

You need [uv](https://docs.astral.sh/uv/) and a MySQL or MariaDB server (XAMPP works).

```bash
uv sync
uv run ml/trainmodels.py       # trains the first models
uv run ml/tunemodels.py        # tunes them (about 15 minutes) and saves ml/ensemble_soft.pkl
uv run database/setup.py       # creates the tables, sample counselors and your admin account
```

Then start both parts, or double-click `start.bat` on Windows:

```bash
uv run fastapi dev backend/app/main.py
uv run streamlit run app.py
```

Open http://localhost:8501. The API docs are at http://localhost:8000/docs.

## Settings

All are optional environment variables. Never commit the values.

| Name | What it is for |
|---|---|
| `DB_HOST`, `DB_PORT`, `DB_USER`, `DB_PASSWORD`, `DB_NAME` | Database. Default: `root` without a password on `localhost:3306`, database `ccms_db` |
| `JWT_SECRET` | Keeps admins signed in when the backend restarts. Use a long random value |
| `API_URL` | Where the website finds the backend. Default: `http://localhost:8000` |
| `GEMINI_API_KEY` | Turns on the chat with Mira |
| `GCP_PROJECT`, `GCP_LOCATION` | Google Cloud project for AI-written match explanations. Without access, a built-in text is used |
| `USE_AI_EXPLANATION` | Set to `0` to always use the built-in text |
| `RESEND_API_KEY` | Sends approval and enquiry emails |

## Tests

```bash
uv run pytest
```

The tests create their own database and delete it afterwards.

## Folders

```
app.py          website start page and menu
frontend/       website pages
backend/app/    API, database access and matching
database/       tables, sample counselors and setup
ml/             dataset, training, tuning and evaluation
tests/          API tests
```
