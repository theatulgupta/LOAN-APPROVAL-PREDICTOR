"""
FastAPI ML Model Application
Serves a loan approval prediction model via REST API
"""

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
import joblib
import json
import os
from typing import List
import numpy as np

# Initialize FastAPI app
app = FastAPI(
    title="Loan Approval Prediction API",
    description="ML model API for loan approval predictions",
    version="1.0.0"
)

# Load model and metadata
MODEL_PATH = "models/loan_model.pkl"
METADATA_PATH = "models/model_metadata.json"

model = None
model_metadata = None

def load_model():
    """Load the trained model and metadata"""
    global model, model_metadata
    try:
        if os.path.exists(MODEL_PATH):
            model = joblib.load(MODEL_PATH)
            print(f"Model loaded from {MODEL_PATH}")
        else:
            print(f"Warning: Model file not found at {MODEL_PATH}")
            print("Please train the model first using model_training.ipynb")
        
        if os.path.exists(METADATA_PATH):
            with open(METADATA_PATH, 'r') as f:
                model_metadata = json.load(f)
            print(f"Metadata loaded from {METADATA_PATH}")
    except Exception as e:
        print(f"Error loading model: {e}")

# Load model on startup
@app.on_event("startup")
async def startup_event():
    load_model()

# Pydantic models for request/response
class PredictionRequest(BaseModel):
    age: float = Field(..., ge=18, le=100, description="Applicant age")
    income: float = Field(..., ge=0, description="Annual income")
    credit_score: float = Field(..., ge=300, le=850, description="Credit score")

class PredictionResponse(BaseModel):
    prediction: int = Field(..., description="0 = Rejected, 1 = Approved")
    probability: float = Field(..., description="Probability of approval")
    features: dict = Field(..., description="Input features")

class BatchPredictionRequest(BaseModel):
    samples: List[PredictionRequest]

class BatchPredictionResponse(BaseModel):
    predictions: List[dict]

# Health check endpoint
@app.get("/health")
async def health_check():
    """Health check endpoint for monitoring"""
    return {
        "status": "healthy",
        "model_loaded": model is not None,
        "metadata": model_metadata if model_metadata else None
    }

# Root endpoint
@app.get("/")
async def root():
    """Root endpoint with API information"""
    return {
        "message": "Loan Approval Prediction API",
        "version": "1.0.0",
        "endpoints": {
            "health": "/health",
            "predict": "/predict",
            "predict_batch": "/predict/batch",
            "docs": "/docs"
        }
    }

# Single prediction endpoint
@app.post("/predict", response_model=PredictionResponse)
async def predict(request: PredictionRequest):
    """
    Make a single prediction
    
    - **age**: Applicant age (18-100)
    - **income**: Annual income
    - **credit_score**: Credit score (300-850)
    """
    if model is None:
        raise HTTPException(status_code=503, detail="Model not loaded. Please train the model first.")
    
    try:
        # Prepare features in correct order: [age, income, credit_score]
        features = np.array([[request.age, request.income, request.credit_score]])
        
        # Make prediction
        prediction = model.predict(features)[0]
        probability = model.predict_proba(features)[0][1]  # Probability of approval (class 1)
        
        return PredictionResponse(
            prediction=int(prediction),
            probability=float(probability),
            features={
                "age": request.age,
                "income": request.income,
                "credit_score": request.credit_score
            }
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Prediction error: {str(e)}")

# Batch prediction endpoint
@app.post("/predict/batch", response_model=BatchPredictionResponse)
async def predict_batch(request: BatchPredictionRequest):
    """
    Make batch predictions for multiple samples
    """
    if model is None:
        raise HTTPException(status_code=503, detail="Model not loaded. Please train the model first.")
    
    try:
        # Prepare features array
        features_list = []
        for sample in request.samples:
            features_list.append([sample.age, sample.income, sample.credit_score])
        
        features = np.array(features_list)
        
        # Make predictions
        predictions = model.predict(features)
        probabilities = model.predict_proba(features)[:, 1]  # Probability of approval
        
        # Format results
        results = []
        for i, sample in enumerate(request.samples):
            results.append({
                "prediction": int(predictions[i]),
                "probability": float(probabilities[i]),
                "features": {
                    "age": sample.age,
                    "income": sample.income,
                    "credit_score": sample.credit_score
                }
            })
        
        return BatchPredictionResponse(predictions=results)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Batch prediction error: {str(e)}")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)

