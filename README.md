# ML Model Orchestration

Build a small ML workflow, deploy it with FastAPI + Docker, and watch it with Prefect. You only need a trained Random Forest model saved as `fastapi_model/models/loan_model.pkl`.

## What's Inside

- `model_training.ipynb`: notebook that creates the dataset, trains the model, and saves it
- `fastapi_model/`: Dockerized FastAPI app that exposes `/`, `/health`, `/predict`, `/predict/batch`
- `prefect_flow/`: Prefect flow that pings the API, sends sample requests, and stores the responses
- `results/`: JSON files written by the Prefect flow

## Before You Start

- Python 3.9+
- Docker + Docker Compose
- pip (virtual environments recommended)

## 1. Train and Save the Model

1. Install Jupyter if needed: `pip install jupyter`
2. Run `jupyter notebook model_training.ipynb`
3. Execute the notebook; it outputs `fastapi_model/models/loan_model.pkl` (and updates `prefect_flow/sample_data.json`)

Do not skip this step—the API needs the saved model file.

## 2. Run the FastAPI Service

From the project root:

```bash
docker-compose up --build
# or docker-compose up -d --build to run in the background
```

Open these URLs to confirm it works:
- `http://localhost:8000/health`
- `http://localhost:8000/docs`

Keep this container running while you test Prefect.

## 3. Run the Prefect Flow

```bash
python -m venv venv
source venv/bin/activate  # or venv\Scripts\activate on Windows
cd prefect_flow
pip install -r requirements.txt
python flow.py
```

The flow performs a health check, sends batch predictions (using `sample_data.json`), and writes two files inside `results/`:

- `prefect_results_<timestamp>.json`
- `prefect_results_latest.json`

Optional: run `prefect server start` in another terminal for a UI at `http://localhost:4200`.

## Handy Commands

- Check containers: `docker ps`
- View API logs: `docker-compose logs -f`
- Rebuild after code changes: `docker-compose up --build`

## When You're Done

```bash
docker-compose down
deactivate  # if the venv is active
```

That’s it—you now have a simple, end-to-end workflow that trains a model, serves it, and monitors it. Have fun experimenting!
# LOAN-APPROVAL-PREDICTOR
