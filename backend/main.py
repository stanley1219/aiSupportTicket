import os
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

from controllers.ticket_controller import TicketController, AnalyzeRequest
from services.ticket_service import TicketService


db_path = os.environ.get('DB_PATH', '/data/tickets.db')
service = TicketService(db_path)
controller = TicketController(service)


@asynccontextmanager
async def lifespan(app: FastAPI):
    os.makedirs('/data', exist_ok=True)
    yield


app = FastAPI(title="AI Support Ticket Triage", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/tickets/analyze")
def analyze(request: AnalyzeRequest):
    try:
        return controller.analyze(request)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.get("/tickets")
def get_tickets(limit: int = 20, offset: int = 0):
    return controller.get_tickets(limit, offset)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)