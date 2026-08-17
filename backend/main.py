import os
import subprocess
import json
import logging
from typing import List, Dict, Any
from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from .quiz_engine import generate_quiz, get_llm, get_vectorstore
from .ingest import run_ingestion

# Setup Logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("neuralquest_backend")

app = FastAPI(
    title="NeuralQuest API",
    description="Socratic RAG Quiz Engine and Secure Code Execution Sandbox API",
    version="1.0.0"
)

# Enable CORS for external connections (like Godot Game Client)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Models
class QuizRequest(BaseModel):
    query: str

class TestCase(BaseModel):
    inputs: List[Any]
    expected: Any

class SubmitRequest(BaseModel):
    language: str
    code: str
    test_cases: List[TestCase]

# Endpoints
@app.get("/health")
def health_check():
    try:
        _, llm_type = get_llm()
        db = get_vectorstore()
        db_ok = db is not None
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        return {
            "status": "unhealthy",
            "error": str(e)
        }
        
    return {
        "status": "healthy",
        "llm_type": llm_type,
        "database_connected": db_ok
    }

@app.post("/ingest")
def trigger_ingest(background_tasks: BackgroundTasks):
    # Ingestion can take a few seconds, so we can run it and report back,
    # or run synchronously for simple client confirmation. Let's do it synchronously
    # but handle errors gracefully.
    try:
        pages, message = run_ingestion()
        return {"status": "success", "pages_ingested": pages, "message": message}
    except Exception as e:
        logger.error(f"Ingestion failed: {e}")
        raise HTTPException(status_code=500, detail=f"Ingestion error: {str(e)}")

@app.post("/quiz")
def get_quiz_questions(request: QuizRequest):
    try:
        quiz_content = generate_quiz(request.query)
        return {
            "query": request.query,
            "quiz": quiz_content
        }
    except Exception as e:
        logger.error(f"Quiz generation failed: {e}")
        raise HTTPException(status_code=500, detail=f"Error generating quiz: {str(e)}")

@app.post("/sandbox/submit")
def submit_code(request: SubmitRequest):
    # Construct input payload for validator
    payload = {
        "code": request.code,
        "test_cases": [tc.dict() for tc in request.test_cases]
    }
    payload_str = json.dumps(payload)
    
    # Try running via Docker first (secure sandbox)
    try:
        # Check if Docker is available
        subprocess.run(["docker", "info"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
        
        logger.info("Running code validation inside secure Docker sandbox...")
        # Start docker container in interactive mode and stream payload to stdin
        # We assume the image 'neuralquest-sandbox' is built. If not, fallback.
        proc = subprocess.run(
            ["docker", "run", "--rm", "-i", "neuralquest-sandbox", "python", "validator.py"],
            input=payload_str,
            text=True,
            capture_output=True,
            timeout=10 # 10 seconds execution limit
        )
        
        if proc.returncode == 0:
            return json.loads(proc.stdout)
        else:
            logger.warning(f"Docker sandbox exited with code {proc.returncode}. Stderr: {proc.stderr}")
            # Fall through to local fallback
    except (subprocess.SubprocessError, FileNotFoundError, json.JSONDecodeError) as e:
        logger.warning(f"Docker sandbox execution skipped or failed: {e}. Falling back to local execution...")
        
    # Local Fallback execution (unsandboxed, for local dev/testing comfort)
    try:
        script_dir = os.path.dirname(os.path.abspath(__file__))
        # Walk up to find sandbox/validator.py
        validator_path = os.path.abspath(os.path.join(script_dir, "..", "sandbox", "validator.py"))
        
        if not os.path.exists(validator_path):
            raise FileNotFoundError(f"Validator script not found at {validator_path}")
            
        logger.info(f"Running code validation locally via {validator_path}...")
        proc = subprocess.run(
            ["python", validator_path],
            input=payload_str,
            text=True,
            capture_output=True,
            timeout=5
        )
        
        if proc.returncode == 0:
            return json.loads(proc.stdout)
        else:
            raise HTTPException(status_code=500, detail=f"Validator error: {proc.stderr}")
            
    except subprocess.TimeoutExpired:
        raise HTTPException(status_code=408, detail="Code execution timed out.")
    except Exception as e:
        logger.error(f"Local sandbox fallback failed: {e}")
        raise HTTPException(status_code=500, detail=f"Sandbox execution error: {str(e)}")

@app.get("/")
def read_root():
    return {"message": "Welcome to NeuralQuest API! Access endpoints at /quiz, /ingest, /sandbox/submit, or check /docs for OpenAPI specs."}
