import sqlite3
import json
from datetime import datetime
from typing import Optional


class TicketModel:
    def __init__(self, db_path: str = "tickets.db"):
        self.db_path = db_path
        self._init_db()
    
    def _get_connection(self):
        return sqlite3.connect(self.db_path)
    
    def _init_db(self):
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS tickets (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                message TEXT NOT NULL,
                category TEXT NOT NULL,
                priority TEXT NOT NULL,
                urgency BOOLEAN NOT NULL,
                keywords TEXT,
                confidence REAL NOT NULL,
                security_escalated BOOLEAN DEFAULT 0,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        conn.commit()
        conn.close()
    
    def create(self, message: str, category: str, priority: str, urgency: bool, 
               keywords: list, confidence: float, security_escalated: bool) -> dict:
        conn = self._get_connection()
        cursor = conn.cursor()
        
        keywords_json = json.dumps(keywords)
        
        cursor.execute('''
            INSERT INTO tickets (message, category, priority, urgency, keywords, confidence, security_escalated)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', (message, category, priority, urgency, keywords_json, confidence, security_escalated))
        
        ticket_id = cursor.lastrowid
        conn.commit()
        conn.close()
        
        return self.get_by_id(ticket_id)
    
    def get_by_id(self, ticket_id: int) -> Optional[dict]:
        conn = self._get_connection()
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        cursor.execute('SELECT * FROM tickets WHERE id = ?', (ticket_id,))
        row = cursor.fetchone()
        conn.close()
        
        if row is None:
            return None
        
        return self._row_to_dict(row)
    
    def get_all(self, limit: int = 20, offset: int = 0) -> tuple:
        conn = self._get_connection()
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        cursor.execute('SELECT COUNT(*) as total FROM tickets')
        total = cursor.fetchone()['total']
        
        cursor.execute('''
            SELECT * FROM tickets 
            ORDER BY created_at DESC 
            LIMIT ? OFFSET ?
        ''', (limit, offset))
        
        rows = cursor.fetchall()
        conn.close()
        
        tickets = [self._row_to_dict(row) for row in rows]
        return tickets, total
    
    def _row_to_dict(self, row) -> dict:
        return {
            'id': row['id'],
            'message': row['message'],
            'category': row['category'],
            'priority': row['priority'],
            'urgency': bool(row['urgency']),
            'keywords': json.loads(row['keywords']) if row['keywords'] else [],
            'confidence': row['confidence'],
            'security_escalated': bool(row['security_escalated']),
            'created_at': row['created_at']
        }