from fastapi import HTTPException
from pydantic import BaseModel, Field, field_validator


class AnalyzeRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=5000)
    
    @field_validator('message')
    @classmethod
    def message_not_empty(cls, v):
        if not v or not v.strip():
            raise ValueError('Message cannot be empty')
        return v.strip()


class TicketController:
    def __init__(self, ticket_service):
        self.service = ticket_service
    
    def analyze(self, request: AnalyzeRequest) -> dict:
        return self.service.analyze_and_create(request.message)
    
    def get_tickets(self, limit: int = 20, offset: int = 0) -> dict:
        return self.service.get_all_tickets(limit, offset)