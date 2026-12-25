import filecmp
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import uuid
from datetime import datetime
from pathlib import Path

import pandas as pd
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File

import ml
from schemas import ModelPerformanceResponse
from security import verify_token

_jobs: dict[str, dict] = {}

router = APIRouter(prefix="/model-performance", tags=["model-performance"], dependencies=[Depends(verify_token)])

BASE_DIR     = Path(__file__).parent.parent.parent.parent
ML_DIR       = BASE_DIR / "ml"
ART_DIR      = ML_DIR / "artifacts"
VERSIONS_DIR = ML_DIR / "versions"
ACTIVE_FILE  = ML_DIR / "active_version.txt"

_BEST_MODEL  = ML_DIR / "ensemble_soft.pkl"
_TUNED_CSV   = ART_DIR / "tuned_result.csv"
_TRAIN_CSV   = ART_DIR / "train_result.csv"

REQUIRED_COLUMNS = {
    "client_age", "client_ethnicity", "client_issue",
    "preferred_modality", "preferred_counselor_gender",
    "previous_counseling_experience",
    "counselor_age", "counselor_gender", "counselor_ethnicity",
    "counselor_modality", "specialization", "experience_years",
    "match_success",
}


def _deployed_metrics(tuned_csv: Path) -> dict:
    if not tuned_csv.exists():
        return {}
    df      = pd.read_csv(str(tuned_csv))
    name    = "Soft Vote Ensemble"
    matched = df[df["Model"] == name]
    row     = matched.iloc[0] if not matched.empty else df.loc[df["ROC-AUC"].idxmax()]
    return {
        "accuracy": round(float(row.get("Accuracy", 0)), 3),
        "f1":       round(float(row.get("F1", 0)), 3),
        "roc_auc":  round(float(row.get("ROC-AUC", 0)), 3),
    }


def _get_active_version() -> str:
    return ACTIVE_FILE.read_text().strip() if ACTIVE_FILE.exists() else "legacy"


def _set_active_version(vid: str):
    ACTIVE_FILE.write_text(vid)


def _save_meta(version_dir: Path, meta: dict):
    with open(version_dir / "metadata.json", "w") as f:
        json.dump(meta, f, indent=2)


def _load_meta(version_dir: Path) -> dict:
    p = version_dir / "metadata.json"
    return json.loads(p.read_text()) if p.exists() else {}


# ── GET / ─────────────────────────────────────────────────────────────────────

@router.get("/", response_model=ModelPerformanceResponse)
def get_model_performance():
    csv_path = _TRAIN_CSV
    if not csv_path.exists():
        raise HTTPException(status_code=404, detail="train_result.csv not found. Run trainmodels.py first.")
    try:
        df = pd.read_csv(str(csv_path))
        metric_cols = ["Accuracy", "F1", "ROC-AUC"]
        df["Overall"] = df[metric_cols].mean(axis=1)
        top = df.sort_values("Overall", ascending=False).iloc[0]

        tuning_models = []
        best_roc = float(df["ROC-AUC"].max())
        if _TUNED_CSV.exists():
            df_t = pd.read_csv(str(_TUNED_CSV))
            tuning_models = df_t.to_dict(orient="records")
            best_roc = float(df_t["ROC-AUC"].max())

        return {
            "models":         df.drop(columns=["Overall"]).to_dict(orient="records"),
            "best_model":     str(top["Model"]),
            "best_roc_auc":   best_roc,
            "model_count":    len(df),
            "deployed_model": "Soft Vote Ensemble",
            "tuning_models":  tuning_models,
        }
    except Exception:
        raise HTTPException(status_code=500, detail="Failed to load model performance data.")


# ── GET /history ──────────────────────────────────────────────────────────────

def _ensure_initial_version():
    """Keeps a copy of the first model, so an admin can always go back to it."""
    VERSIONS_DIR.mkdir(exist_ok=True)
    initial_dir = VERSIONS_DIR / "v_initial"
    initial_model = initial_dir / "ensemble_soft.pkl"
    if not _BEST_MODEL.exists() or _get_active_version() not in ("legacy", "v_initial"):
        return
    # Copy again when the scripts were run by hand and made a newer first model
    if not initial_model.exists() or not filecmp.cmp(_BEST_MODEL, initial_model, shallow=False):
        initial_dir.mkdir(exist_ok=True)
        shutil.copy2(str(_BEST_MODEL), str(initial_model))
        for csv in (_TUNED_CSV, _TRAIN_CSV):
            if csv.exists():
                shutil.copy2(str(csv), str(initial_dir / csv.name))
        _save_meta(initial_dir, {
            "version_id":   "v_initial",
            "timestamp":    "2026-01-01T00:00:00",
            "display_date": "Initial model (synthetic baseline)",
            "mode":         "synthetic",
            "rows":         0,
            "metrics":      _deployed_metrics(_TUNED_CSV),
            "is_active":    False,
        })
    _set_active_version("v_initial")


@router.get("/history")
def get_history():
    _ensure_initial_version()
    active   = _get_active_version()
    versions = []
    for vdir in sorted(VERSIONS_DIR.iterdir(), reverse=True):
        if not vdir.is_dir():
            continue
        meta = _load_meta(vdir)
        if meta:
            meta["is_active"] = (meta.get("version_id") == active)
            versions.append(meta)
    versions.sort(
        key=lambda v: ("0" if v["version_id"] == "v_initial" else v["version_id"]),
        reverse=True,
    )
    return versions


# ── POST /retrain ─────────────────────────────────────────────────────────────

def _run_training(job_id: str, df: pd.DataFrame):
    job = _jobs[job_id]
    try:
        # Train in a temporary folder. The live model changes only when an admin deploys the new version.
        with tempfile.TemporaryDirectory(prefix="ccmatch_") as tmp:
            work_dir = Path(tmp)
            df.to_csv(str(work_dir / "client_counselor_dataset.csv"), index=False)
            env = {**os.environ, "ML_WORK_DIR": tmp, "PYTHONIOENCODING": "utf-8"}

            steps = [
                ("trainmodels.py", "Step 1 / 2 — Training models (trainmodels.py)", 0.15),
                ("tunemodels.py", "Step 2 / 2 — Tuning hyperparameters (tunemodels.py)", 0.55),
            ]
            output_parts = []
            for script, label, progress in steps:
                job["step"]     = label
                job["progress"] = progress
                result = subprocess.run(
                    [sys.executable, str(ML_DIR / script)],
                    capture_output=True, text=True, encoding="utf-8", errors="replace",
                    cwd=str(BASE_DIR), env=env,
                )
                output_parts.append(f"=== {script} ===\n{result.stdout}")
                if result.returncode != 0:
                    raise RuntimeError(f"{script} failed:\n{result.stderr}")

            job["step"]     = "Saving version artifacts..."
            job["progress"] = 0.90
            version_id  = "v_" + datetime.now().strftime("%Y%m%d_%H%M%S")
            version_dir = VERSIONS_DIR / version_id
            version_dir.mkdir(parents=True)
            shutil.copy2(str(work_dir / "ensemble_soft.pkl"), str(version_dir))
            for name in ("tuned_result.csv", "train_result.csv"):
                shutil.copy2(str(work_dir / "artifacts" / name), str(version_dir))

        new_metrics = _deployed_metrics(version_dir / "tuned_result.csv")
        _save_meta(version_dir, {
            "version_id":   version_id,
            "timestamp":    datetime.now().isoformat(),
            "display_date": datetime.now().strftime("%d %b %Y, %H:%M"),
            "mode":         "uploaded",
            "rows":         len(df),
            "metrics":      new_metrics,
            "is_active":    False,
        })
        job["step"]     = "Complete"
        job["progress"] = 1.0
        job["result"]   = {
            "version_id":  version_id,
            "message":     "Training complete. Review metrics and deploy when ready.",
            "output":      "\n".join(output_parts),
            "old_metrics": _deployed_metrics(_TUNED_CSV),
            "new_metrics": new_metrics,
            "rows":        len(df),
        }
        job["status"]   = "done"
    except Exception as e:
        job["error"]  = str(e)
        job["status"] = "error"


@router.post("/retrain")
def retrain_model(file: UploadFile = File(...)):
    raw  = file.file.read()
    name = (file.filename or "").lower()
    try:
        if name.endswith((".xlsx", ".xls")):
            df = pd.read_excel(io.BytesIO(raw))
        elif name.endswith(".csv"):
            df = pd.read_csv(io.BytesIO(raw))
        else:
            raise HTTPException(status_code=400, detail="Unsupported file type. Upload a .csv, .xlsx or .xls file.")
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(status_code=400, detail="Could not read the uploaded file. Make sure it is a valid CSV or Excel file.")

    missing = REQUIRED_COLUMNS - set(df.columns)
    if missing:
        raise HTTPException(
            status_code=400,
            detail=f"Dataset is missing required columns: {', '.join(sorted(missing))}",
        )
    if df.empty:
        raise HTTPException(status_code=400, detail="The uploaded dataset has no rows.")

    if any(job["status"] == "running" for job in _jobs.values()):
        raise HTTPException(status_code=409, detail="A training job is already running. Please wait for it to finish.")

    job_id = uuid.uuid4().hex[:12]
    _jobs[job_id] = {"status": "running", "step": "Initialising...", "progress": 0.0, "result": None, "error": None}
    threading.Thread(target=_run_training, args=(job_id, df), daemon=True).start()
    return {"job_id": job_id, "status": "running"}


@router.get("/retrain/status/{job_id}")
def retrain_status(job_id: str):
    if job_id not in _jobs:
        raise HTTPException(status_code=404, detail="Job not found.")
    return _jobs[job_id]


def _version_dir(version_id: str) -> Path:
    # Only real version names, so a request can never point at another folder
    version_dir = VERSIONS_DIR / version_id
    if not re.fullmatch(r"v_(initial|\d{8}_\d{6})", version_id) or not version_dir.exists():
        raise HTTPException(status_code=404, detail=f"Version {version_id} not found.")
    return version_dir


# ── POST /deploy/{version_id} ─────────────────────────────────────────────────

@router.post("/deploy/{version_id}")
def deploy_version(version_id: str):
    _ensure_initial_version()
    version_dir = _version_dir(version_id)
    pkl = version_dir / "ensemble_soft.pkl"
    if not pkl.exists():
        raise HTTPException(status_code=404, detail="ensemble_soft.pkl not found in this version.")
    shutil.copy2(str(pkl), str(_BEST_MODEL))
    for target in (_TUNED_CSV, _TRAIN_CSV):
        source = version_dir / target.name
        if source.exists():
            shutil.copy2(str(source), str(target))
    ml.reload_model()
    _set_active_version(version_id)
    return {"message": f"Version {version_id} is now the active model."}


# ── DELETE /versions/{version_id} ────────────────────────────────────────────

@router.delete("/versions/{version_id}")
def delete_version(version_id: str):
    if version_id == "v_initial":
        raise HTTPException(status_code=400, detail="Cannot delete the initial baseline version.")
    version_dir = _version_dir(version_id)
    if version_id == _get_active_version():
        raise HTTPException(status_code=400, detail="Cannot delete the currently active version.")
    shutil.rmtree(str(version_dir))
    return {"message": f"Version {version_id} deleted."}
