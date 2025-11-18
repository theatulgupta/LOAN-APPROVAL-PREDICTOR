# ML Model Orchestration with Prefect and FastAPI

A production-ready machine learning workflow orchestrator that uses Prefect to monitor and coordinate predictions from a FastAPI-based ML model deployed in Docker. This project demonstrates best practices for ML operations, workflow orchestration, and containerized API deployment.

## Project Overview

This project includes:
- **Machine Learning Model**: Random Forest classifier for loan predictions
- **FastAPI Application**: RESTful API serving the ML model
- **Docker Deployment**: Containerized API for easy deployment
- **Prefect Orchestration**: Workflow management and monitoring
- **Automated Testing**: Health checks and batch prediction validation

## Project Structure

```
ml-model-orchestration/
├── model_training.ipynb          # Jupyter notebook for model training/exploration
├── fastapi_model/
│   ├── app.py                    # FastAPI application
│   ├── Dockerfile                # Docker configuration
│   ├── requirements.txt          # FastAPI dependencies
│   └── models/                   # Trained model files (created after training)
├── prefect_flow/
│   ├── flow.py                   # Prefect flow and tasks
│   ├── requirements.txt          # Prefect dependencies
│   └── sample_data.json          # Sample data for predictions
├── results/                      # Output directory for JSON results
├── docker-compose.yml            # Docker Compose configuration
└── README.md                     # This file
```

## Prerequisites

- Python 3.9+
- Docker and Docker Compose
- Jupyter Notebook (for model training)
- pip

## Quick Start Guide

Follow these steps in order to get the project running on your machine.

### Step 1: Clone the Repository

```bash
git clone <repository-url>
cd ml-model-orchestration
```

### Step 2: Train the Model

Before running the API, you need to train and save the machine learning model:

1. Install Jupyter Notebook (if not already installed):
```bash
pip install jupyter notebook
```

2. Open the training notebook:
```bash
jupyter notebook model_training.ipynb
```

3. Run all cells in the notebook to:
   - Generate synthetic loan application dataset
   - Train the Random Forest classifier
   - Save the trained model to `fastapi_model/models/loan_model.pkl`
   - Create `sample_data.json` for testing

**Important**: The model file must exist before proceeding to Step 3.

### Step 3: Build and Run the FastAPI Service

Build and start the Docker container:

```bash
# Build and start (with logs visible)
docker-compose up --build

# Or run in detached mode (background)
docker-compose up -d --build
```

**Verify the API is running:**
- API Documentation: http://localhost:8000/docs
- Health Check: http://localhost:8000/health
- API Info: http://localhost:8000/

The API will be available at `http://localhost:8000`. Keep this running in the background.

### Step 4: Set Up Prefect Environment

Open a new terminal window and set up the Prefect dependencies:

```bash
# Create a virtual environment (recommended)
python -m venv venv

# Activate the virtual environment
venv\Scripts\activate

# Navigate to prefect_flow directory
cd prefect_flow

# Install required packages
pip install -r requirements.txt
```

### Step 5: Run the Prefect Workflow

You have two options to run the workflow:

#### Option A: Simple Execution (Quick Test)

```bash
# Make sure you're in the prefect_flow directory with venv activated
python flow.py
```

This will execute the workflow and display results in the console.

#### Option B: Run with Prefect UI (Recommended for Monitoring)

1. **Start the Prefect server** (in your current terminal):
```bash
prefect server start
```

The Prefect UI will be available at `http://localhost:4200`

2. **Run the workflow** (open a new terminal):
```bash
# Activate virtual environment
venv\Scripts\activate

# Navigate to prefect_flow
cd prefect_flow

# Execute the flow
python flow.py
```

3. **Monitor execution** in the Prefect UI:
   - Open http://localhost:4200 in your browser
   - Go to "Flow Runs" to see execution history
   - Click on any run to see:
     - Task execution timeline
     - Detailed logs for each task
     - Success/failure status
     - Performance metrics

### Step 6: View Results

After the workflow completes, check the `results/` directory:
- `prefect_results_YYYYMMDD_HHMMSS.json` - Timestamped results from each run
- `prefect_results_latest.json` - Most recent execution results

Results include health check status and all prediction outputs.

## Prefect Tasks

The flow contains three main tasks:

1. **check_health()**: Checks if the FastAPI endpoint is healthy
2. **send_sample_prediction()**: Sends sample predictions to the API
3. **save_results_to_file()**: Saves all results to a JSON file

## API Endpoints

- `GET /health` - Health check endpoint
- `GET /` - API information
- `POST /predict` - Single prediction
- `POST /predict/batch` - Batch predictions
- `GET /docs` - Interactive API documentation

## Manual API Testing (Optional)

You can test the API directly using curl or PowerShell:

**Using PowerShell:**
```powershell
# Health check
Invoke-RestMethod -Uri http://localhost:8000/health

# Single prediction
Invoke-RestMethod -Uri http://localhost:8000/predict -Method Post -Body '{"age": 35, "income": 75000, "credit_score": 650}' -ContentType "application/json"

# Batch prediction
Invoke-RestMethod -Uri http://localhost:8000/predict/batch -Method Post -InFile prefect_flow/sample_data.json -ContentType "application/json"
```

**Or visit the interactive API docs** at http://localhost:8000/docs to test endpoints in your browser.

## Troubleshooting

### Docker container won't start
- **Verify Docker is running**: Check Docker Desktop is active
- **Port conflict**: Ensure port 8000 is not in use by another application
  ```bash
  netstat -ano | findstr :8000
  ```
- **Model file missing**: Make sure you ran `model_training.ipynb` completely
- **Check logs**: Run `docker-compose logs` to see error messages

### Prefect flow can't connect to API
- **Verify container is running**: 
  ```bash
  docker ps
  ```
  You should see the fastapi container listed
- **Test API manually**: Visit http://localhost:8000/health in your browser
- **Check firewall**: Ensure Windows Firewall isn't blocking port 8000
- **Verify API_BASE_URL**: Check the URL in `prefect_flow/flow.py` is `http://localhost:8000`

### Model not found error in API
- **Complete model training**: Run all cells in `model_training.ipynb`
- **Check model location**: Verify `fastapi_model/models/loan_model.pkl` exists
- **Rebuild container**: After adding the model, rebuild with `docker-compose up --build`

### Virtual environment issues
- **Python version**: Ensure you have Python 3.9 or higher installed
- **Activation failed**: Make sure you're using PowerShell, not Command Prompt
- **Package installation errors**: Try upgrading pip first: `python -m pip install --upgrade pip`

## Stopping the Services

When you're done:

```bash
# Stop Docker containers
docker-compose down

# Deactivate virtual environment
deactivate
```

## Technologies Used

- **Python 3.9+**: Core programming language
- **FastAPI**: High-performance web framework for building APIs
- **Prefect**: Modern workflow orchestration
- **Docker**: Containerization platform
- **Scikit-learn**: Machine learning library
- **Uvicorn**: ASGI server for FastAPI

## License

This project is open source and available for educational purposes.

