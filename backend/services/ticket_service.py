import os
from datetime import datetime
from analyzer.classifier import TicketClassifier
from models.ticket import TicketModel


class TicketService:
    def __init__(self, db_path: str = None):
        if db_path is None:
            db_path = os.environ.get('DB_PATH', 'tickets.db')
        
        self.classifier = TicketClassifier()
        self.model = TicketModel(db_path)
    
    def analyze_and_create(self, message: str) -> dict:
        classification = self.classifier.classify(message)
        
        ticket = self.model.create(
            message=message,
            category=classification['category'],
            priority=classification['priority'],
            urgency=classification['urgency'],
            keywords=classification['keywords'],
            confidence=classification['confidence'],
            security_escalated=classification['security_escalated']
        )
        
        return ticket
    
    def get_all_tickets(self, limit: int = 20, offset: int = 0) -> dict:
        tickets, total = self.model.get_all(limit, offset)
        return {
            'tickets': tickets,
            'total': total
        }