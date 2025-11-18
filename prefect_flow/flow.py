"""
Prefect Flow for Orchestrating FastAPI ML Model Calls

This flow:
1. Checks API health
2. Sends sample predictions
3. Saves results to JSON file
"""

from prefect import flow, task, get_run_logger
import requests
import json
import os
from datetime import datetime
from typing import Dict, List, Any
import time

# Configuration
API_BASE_URL = "http://localhost:8000"
RESULTS_DIR = "results"
SAMPLE_DATA_FILE = "sample_data.json"

@task(name="check_health", log_prints=True)
def check_health() -> Dict[str, Any]:
    """
    Task to check the health of the FastAPI endpoint
    
    Returns:
        dict: Health check response
    """
    logger = get_run_logger()
    logger.info(f"Checking health of API at {API_BASE_URL}/health")
    
    try:
        response = requests.get(f"{API_BASE_URL}/health", timeout=10)
        response.raise_for_status()
        
        health_data = response.json()
        logger.info(f"Health check successful: {health_data}")
        
        if health_data.get("status") == "healthy":
            logger.info("✅ API is healthy and ready")
        else:
            logger.warning("⚠️ API health check returned non-healthy status")
        
        return {
            "status": "success",
            "health_data": health_data,
            "timestamp": datetime.now().isoformat()
        }
    except requests.exceptions.ConnectionError:
        error_msg = f"❌ Cannot connect to API at {API_BASE_URL}. Is the Docker container running?"
        logger.error(error_msg)
        return {
            "status": "error",
            "error": "Connection failed",
            "message": error_msg,
            "timestamp": datetime.now().isoformat()
        }
    except requests.exceptions.Timeout:
        error_msg = "❌ API health check timed out"
        logger.error(error_msg)
        return {
            "status": "error",
            "error": "Timeout",
            "message": error_msg,
            "timestamp": datetime.now().isoformat()
        }
    except Exception as e:
        error_msg = f"❌ Health check failed: {str(e)}"
        logger.error(error_msg)
        return {
            "status": "error",
            "error": str(e),
            "message": error_msg,
            "timestamp": datetime.now().isoformat()
        }

@task(name="send_sample_prediction", log_prints=True)
def send_sample_prediction() -> Dict[str, Any]:
    """
    Task to send sample predictions to the FastAPI endpoint
    
    Returns:
        dict: Prediction results
    """
    logger = get_run_logger()
    logger.info("Sending sample predictions to API")
    
    # Load sample data
    try:
        if os.path.exists(SAMPLE_DATA_FILE):
            with open(SAMPLE_DATA_FILE, 'r') as f:
                sample_data = json.load(f)
            logger.info(f"Loaded sample data from {SAMPLE_DATA_FILE}")
        else:
            # Fallback: use default sample data
            logger.warning(f"Sample data file not found, using default data")
            sample_data = {
                "samples": [
                    {"age": 35, "income": 75000, "credit_score": 650},
                    {"age": 25, "income": 35000, "credit_score": 450},
                    {"age": 45, "income": 95000, "credit_score": 720}
                ]
            }
    except Exception as e:
        logger.error(f"Error loading sample data: {e}")
        return {
            "status": "error",
            "error": f"Failed to load sample data: {str(e)}",
            "timestamp": datetime.now().isoformat()
        }
    
    # Send batch prediction request
    try:
        logger.info(f"Sending batch prediction request with {len(sample_data['samples'])} samples")
        response = requests.post(
            f"{API_BASE_URL}/predict/batch",
            json=sample_data,
            timeout=30
        )
        response.raise_for_status()
        
        predictions = response.json()
        logger.info(f"✅ Received {len(predictions['predictions'])} predictions")
        
        # Log individual predictions
        for i, pred in enumerate(predictions['predictions']):
            result = "APPROVED" if pred['prediction'] == 1 else "REJECTED"
            prob = pred['probability']
            logger.info(
                f"  Sample {i+1}: {result} (probability: {prob:.4f}) - "
                f"Age: {pred['features']['age']}, "
                f"Income: ${pred['features']['income']:,.0f}, "
                f"Credit Score: {pred['features']['credit_score']}"
            )
        
        return {
            "status": "success",
            "predictions": predictions,
            "samples_sent": len(sample_data['samples']),
            "timestamp": datetime.now().isoformat()
        }
    except requests.exceptions.ConnectionError:
        error_msg = f"❌ Cannot connect to API at {API_BASE_URL}. Is the Docker container running?"
        logger.error(error_msg)
        return {
            "status": "error",
            "error": "Connection failed",
            "message": error_msg,
            "timestamp": datetime.now().isoformat()
        }
    except requests.exceptions.HTTPError as e:
        error_msg = f"❌ HTTP error: {e.response.status_code} - {e.response.text}"
        logger.error(error_msg)
        return {
            "status": "error",
            "error": f"HTTP {e.response.status_code}",
            "message": error_msg,
            "timestamp": datetime.now().isoformat()
        }
    except Exception as e:
        error_msg = f"❌ Prediction request failed: {str(e)}"
        logger.error(error_msg)
        return {
            "status": "error",
            "error": str(e),
            "message": error_msg,
            "timestamp": datetime.now().isoformat()
        }

@task(name="save_results_to_file", log_prints=True)
def save_results_to_file(health_result: Dict[str, Any], prediction_result: Dict[str, Any]) -> Dict[str, Any]:
    """
    Task to save all results to a JSON file
    
    Args:
        health_result: Result from health check task
        prediction_result: Result from prediction task
    
    Returns:
        dict: File save confirmation
    """
    logger = get_run_logger()
    logger.info("Saving results to JSON file")
    
    # Create results directory if it doesn't exist
    os.makedirs(RESULTS_DIR, exist_ok=True)
    
    # Prepare results data
    results = {
        "flow_run": {
            "timestamp": datetime.now().isoformat(),
            "api_url": API_BASE_URL
        },
        "health_check": health_result,
        "predictions": prediction_result,
        "summary": {
            "health_check_status": health_result.get("status", "unknown"),
            "prediction_status": prediction_result.get("status", "unknown"),
            "total_samples": prediction_result.get("samples_sent", 0) if prediction_result.get("status") == "success" else 0
        }
    }
    
    # Generate filename with timestamp
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"{RESULTS_DIR}/prefect_results_{timestamp}.json"
    
    try:
        with open(filename, 'w') as f:
            json.dump(results, f, indent=2)
        
        logger.info(f"✅ Results saved to {filename}")
        
        # Also save as latest
        latest_filename = f"{RESULTS_DIR}/prefect_results_latest.json"
        with open(latest_filename, 'w') as f:
            json.dump(results, f, indent=2)
        logger.info(f"✅ Results also saved as {latest_filename}")
        
        return {
            "status": "success",
            "filename": filename,
            "latest_filename": latest_filename,
            "timestamp": datetime.now().isoformat()
        }
    except Exception as e:
        error_msg = f"❌ Failed to save results: {str(e)}"
        logger.error(error_msg)
        return {
            "status": "error",
            "error": str(e),
            "message": error_msg,
            "timestamp": datetime.now().isoformat()
        }

@flow(name="orchestrate_ml_api", log_prints=True)
def orchestrate_ml_api():
    """
    Main Prefect flow that orchestrates:
    1. Health check
    2. Sample predictions
    3. Save results
    """
    logger = get_run_logger()
    logger.info("🚀 Starting Prefect flow: Orchestrating ML API calls")
    logger.info(f"API URL: {API_BASE_URL}")
    
    # Task 1: Check health
    logger.info("=" * 50)
    logger.info("Task 1: Checking API health...")
    health_result = check_health()
    
    # If health check fails, we can still try predictions (depending on requirements)
    if health_result.get("status") != "success":
        logger.warning("Health check failed, but continuing with predictions...")
    
    # Task 2: Send sample predictions
    logger.info("=" * 50)
    logger.info("Task 2: Sending sample predictions...")
    prediction_result = send_sample_prediction()
    
    # Task 3: Save results
    logger.info("=" * 50)
    logger.info("Task 3: Saving results to file...")
    save_result = save_results_to_file(health_result, prediction_result)
    
    # Final summary
    logger.info("=" * 50)
    logger.info("📊 Flow Summary:")
    logger.info(f"  Health Check: {health_result.get('status', 'unknown')}")
    logger.info(f"  Predictions: {prediction_result.get('status', 'unknown')}")
    logger.info(f"  Results Saved: {save_result.get('status', 'unknown')}")
    
    if save_result.get("status") == "success":
        logger.info(f"  Results File: {save_result.get('filename')}")
    
    logger.info("✅ Flow completed!")
    
    return {
        "health_check": health_result,
        "predictions": prediction_result,
        "save_results": save_result
    }

if __name__ == "__main__":
    # Run the flow
    result = orchestrate_ml_api()

