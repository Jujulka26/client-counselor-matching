<div align="center">

# Client-Counselor Matching

**Finds the counselor who fits you, and shows why**

<p>
  <a href="https://github.com/Jujulka26/client-counselor-matching/actions/workflows/ci.yml"><img alt="CI" src="https://img.shields.io/github/actions/workflow/status/Jujulka26/client-counselor-matching/ci.yml?branch=main&style=flat-square&label=CI"></a>
  <img alt="Python 3.11+" src="https://img.shields.io/badge/Python%203.11%2B-3776AB?style=flat-square&logo=python&logoColor=white">
  <img alt="FastAPI" src="https://img.shields.io/badge/FastAPI-009688?style=flat-square&logo=fastapi&logoColor=white">
  <img alt="Streamlit" src="https://img.shields.io/badge/Streamlit-FF4B4B?style=flat-square&logo=streamlit&logoColor=white">
  <img alt="MySQL" src="https://img.shields.io/badge/MySQL-4479A1?style=flat-square&logo=mysql&logoColor=white">
  <img alt="scikit-learn" src="https://img.shields.io/badge/scikit--learn-F7931E?style=flat-square&logo=scikitlearn&logoColor=white">
  <img alt="LightGBM + CatBoost" src="https://img.shields.io/badge/LightGBM%20%2B%20CatBoost-2E7D32?style=flat-square&logo=&logoColor=white">
</p>

<p>
  <a href="#how-matching-works">How matching works</a> ·
  <a href="#model-results">Model results</a> ·
  <a href="#getting-started">Getting started</a> ·
  <a href="#settings">Settings</a>
</p>

</div>


![The best match with its score and the reasons behind it](docs/match-results.png)

Clients answer a short questionnaire, a machine learning model ranks the counselors, and a coordinator reviews each request.

> [!NOTE]
> The model learns from **synthetic data** made by `ml/datascript.py`, and the sample counselors are made up. The scores are estimates, not a clinical assessment.

## Features

**For clients**
- Three short steps to their best matches, with the reasons behind each score
- Browse all counselors, chat with Mira (an AI guide) and send an enquiry

**For admins**
- Approve or close requests. Each counselor holds up to 5 open cases
- Add, edit and delete counselors, and answer enquiries
- Train the model on a new dataset, compare the results and choose which version is live

| Start | Counselor profile | Model management |
|---|---|---|
| ![Start page](docs/start.png) | ![Profile of a counselor](docs/profile.png) | ![Admin page to train a new version](docs/model-management.png) |

## How matching works

```mermaid
flowchart LR
    client(["Client's answers"]) --> filter["Leave out counselors who do not<br/>speak the language, are not free<br/>or are fully booked"]
    filter --> lgbm["LightGBM"] & cat["CatBoost"]
    lgbm & cat --> avg["Average of both"]
    avg --> rank["Rank: specialists in the<br/>concern always come first"]
    rank --> shap["SHAP: what raised or<br/>lowered the score"]
    shap --> result(["Best matches"])
```

## Model results

Measured on 20% of the data that was kept apart from training:

| Accuracy | Precision | Recall | F1 | ROC-AUC |
|---|---|---|---|---|
| 0.804 | 0.781 | 0.806 | 0.793 | 0.904 |

Always guessing the most common answer gives an accuracy of 0.533. Five-fold cross-validation gives 0.796 ± 0.005. The full numbers are in the [evaluation report](ml/artifacts/evaluation_report.txt).

## Built with

| Part | Tools |
|---|---|
| Website | Streamlit |
| Backend | FastAPI, MySQL or MariaDB |
| Model | scikit-learn, LightGBM, CatBoost, SHAP |
| AI chat | Google Gemini |
| Email | Resend |

## Getting started

You need [uv](https://docs.astral.sh/uv/) and a MySQL or MariaDB server (XAMPP works).

```bash
git clone https://github.com/Jujulka26/client-counselor-matching.git
cd client-counselor-matching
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

The tests need a running MySQL or MariaDB server. They create their own database and delete it afterwards.

## Project structure

```
app.py          website start page and menu
frontend/       website pages
backend/app/    API, database access and matching
database/       tables, sample counselors and setup
ml/             dataset, training, tuning and evaluation
tests/          API tests
```
