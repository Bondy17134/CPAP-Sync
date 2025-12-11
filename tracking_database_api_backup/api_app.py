from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from classes.tracking_db import TrackingDB

app = FastAPI(title="CPAP SYNC Dashboard API")

# Allow React Frontend to talk to FastAPI
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

db = TrackingDB("tracking_sales.db")

@app.get("/health")
def health():
    return {"status": "ok"}

@app.get("/sync-items")
def list_sync_items(
    job_type: str | None = None,
    status: str | None = None,
    limit: int = 100
):
   """
   Simple endpoint to read from tracking_sales.db
   This uses existing TrackingDB.list_items method 
   """
   items = db.list_items(job_type=job_type, status=status, limit=limit)
   return {"items": items}
