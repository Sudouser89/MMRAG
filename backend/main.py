from fastapi import FastAPI, HTTPException, Body, UploadFile, File, BackgroundTasks
from pydantic import BaseModel
import uvicorn
import uuid
import time
from dotenv import load_dotenv
from app.ingestion import ChatProcessor
from app.extraction import MentalModelExtractor
from app.storage import HybridStorage
from app.reasoning import ReasoningEngine
from fastapi.middleware.cors import CORSMiddleware

load_dotenv()

app = FastAPI(title="Mental Model RAG API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize Singletons
processor = ChatProcessor()
extractor = MentalModelExtractor()
storage = HybridStorage()
reasoner = ReasoningEngine(storage)

# In-memory task store
ingestion_tasks = {}

class IngestRequest(BaseModel):
    text: str
    source_name: str = "chat_log"

class QueryRequest(BaseModel):
    query: str

@app.get("/")
def read_root():
    return {"message": "Mental Model RAG API is running"}

def process_ingestion_task(task_id: str, text: str, source_name: str):
    try:
        ingestion_tasks[task_id]["status"] = "processing"
        
        # 1. Processing
        norm_text = processor.normalize_log(text)
        chunks = processor.chunk_by_topic(norm_text)
        
        total_chunks = len(chunks)
        ingestion_tasks[task_id]["total_chunks"] = total_chunks
        
        # 2. Extraction & Storage
        for i, chunk in enumerate(chunks):
             # Update progress
             ingestion_tasks[task_id]["processed_chunks"] = i
             ingestion_tasks[task_id]["progress"] = int((i / total_chunks) * 100) if total_chunks > 0 else 0
             
             # Extract structured model
             extraction = extractor.extract(chunk)
             
             # Save to Neo4j
             storage.save_model_to_graph(extraction, f"{source_name}_chunk_{i}")
             
             # Save to Vector Store
             storage.save_chunks_to_vector([chunk], [{"source": source_name, "chunk_id": i}])
        
        ingestion_tasks[task_id]["status"] = "completed"
        ingestion_tasks[task_id]["progress"] = 100
        ingestion_tasks[task_id]["processed_chunks"] = total_chunks
        
    except Exception as e:
        ingestion_tasks[task_id]["status"] = "failed"
        ingestion_tasks[task_id]["error"] = str(e)

@app.post("/ingest")
async def ingest_data(request: IngestRequest, background_tasks: BackgroundTasks):
    task_id = str(uuid.uuid4())
    ingestion_tasks[task_id] = {
        "status": "pending",
        "progress": 0,
        "total_chunks": 0,
        "processed_chunks": 0,
        "start_time": time.time()
    }
    
    background_tasks.add_task(process_ingestion_task, task_id, request.text, request.source_name)
    
    return {"task_id": task_id, "status": "pending"}

@app.post("/ingest/file")
async def ingest_file(background_tasks: BackgroundTasks, file: UploadFile = File(...), source_name: str = "uploaded_file"):
    try:
        content = await file.read()
        text = content.decode("utf-8")
        
        task_id = str(uuid.uuid4())
        ingestion_tasks[task_id] = {
            "status": "pending",
            "progress": 0,
            "total_chunks": 0,
            "processed_chunks": 0,
            "start_time": time.time()
        }
        
        background_tasks.add_task(process_ingestion_task, task_id, text, source_name)
             
        return {"task_id": task_id, "status": "pending"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/ingest/status/{task_id}")
def get_ingest_status(task_id: str):
    if task_id not in ingestion_tasks:
        raise HTTPException(status_code=404, detail="Task not found")
    
    task = ingestion_tasks[task_id]
    
    # Calculate ETA if processing
    eta_seconds = None
    if task["status"] == "processing" and task["processed_chunks"] > 0:
        elapsed = time.time() - task["start_time"]
        chunks_per_sec = task["processed_chunks"] / elapsed
        remaining = task["total_chunks"] - task["processed_chunks"]
        eta_seconds = int(remaining / chunks_per_sec) if chunks_per_sec > 0 else 0

    return {
        "status": task["status"],
        "progress": task.get("progress", 0),
        "processed_chunks": task.get("processed_chunks", 0),
        "total_chunks": task.get("total_chunks", 0),
        "eta_seconds": eta_seconds,
        "error": task.get("error")
    }

@app.post("/query")
def query_model(request: QueryRequest):
    try:
        return reasoner.query(request.query)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/health")
def health_check():
    return {"status": "healthy"}

@app.get("/graph")
def get_graph():
    try:
        data = storage.get_graph_data()
        return data
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
