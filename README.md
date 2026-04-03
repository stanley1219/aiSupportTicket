# AI Support Ticket Triage

A full-stack application that accepts support ticket text, classifies it using local heuristic/NLP logic, persists results to a SQLite database, and displays them in a simple UI.

## Quick Start

```bash
docker-compose up --build
```

Open http://localhost:3000 in your browser.

## Architecture

### Backend (Python + FastAPI)
Three-layer architecture:
- **Controller** (`controllers/ticket_controller.py`): Validates requests, calls service, returns responses
- **Service** (`services/ticket_service.py`): Orchestrates classifier and database operations
- **Analyzer** (`analyzer/classifier.py`): Pure classification logic with no DB or HTTP imports
- **Model** (`models/ticket.py`): Database schema and query helpers

### Frontend
Plain HTML/CSS/JS served by nginx. Single-page application with:
- Submit form for new tickets
- Result panel showing classification
- Table of previous tickets

### Database
SQLite (tickets.db) - zero-configuration, file-based storage

## API Reference

### POST /tickets/analyze
Analyzes and creates a new ticket.

**Request:**
```json
{ "message": "string" }
```

**Response:**
```json
{
  "id": 1,
  "message": "string",
  "category": "Billing|Technical|Account|Security|Feature Request|Other",
  "priority": "P0|P1|P2|P3",
  "urgency": true|false,
  "keywords": ["array", "of", "matched", "keywords"],
  "confidence": 0.0-1.0,
  "security_escalated": true|false,
  "created_at": "ISO timestamp"
}
```

**Validation:**
- 400 if message is missing or empty
- 400 if message exceeds 5000 characters

### GET /tickets
Returns all tickets, latest first.

**Query params:** `?limit=20&offset=0`

**Response:**
```json
{
  "tickets": [...],
  "total": integer
}
```

### GET /health
Health check endpoint.

**Response:** `{ "status": "ok" }`

## Design Decisions

### Why SQLite?
- Zero-configuration, no external dependencies
- Single file, easy to backup and persist
- Perfect for single-instance applications
- No connection pooling overhead

### Why this layer split?
- **Separation of concerns**: Each layer has a single responsibility
- **Testability**: Classifier can be tested without DB or HTTP
- **Maintainability**: Changes in one layer don't affect others
- **Business logic isolation**: No business logic in controllers per requirements

### Why keyword config?
- Non-technical users can modify classification rules
- Easy to add new categories or keywords without code changes
- No hardcoded strings in classifier code
- Version control friendly - config changes are auditable

## Custom Rule: Security Escalation

**Rationale:** Security incidents are high-blast-radius by nature. Even a weak signal like "I think someone accessed my account" must be P0 until proven otherwise. This prevents score-based logic from under-triaging breaches.

**Implementation:**
- If category == "Security" AND any security_escalation_triggers match (hack, breach, compromised, stolen, unauthorized):
  - Force priority = P0 (ignore score)
  - Force urgency = true
  - Set security_escalated = true

**Demo:**
1. Submit: "My account was hacked and someone compromised it"
2. Result: Security category, P0, security_escalated=true, security banner shown

## Trade-offs and Limitations

1. **No ML model**: Keyword-based classification is simple but limited
2. **Single instance**: SQLite not suitable for horizontal scaling
3. **No authentication**: Anyone can submit/view tickets
4. **Basic UI**: No pagination, search, or filtering in frontend
5. **No rate limiting**: Vulnerable to abuse

## What You'd Improve With More Time

1. **Better classification**: TF-IDF or embeddings-based approach
2. **Add authentication**: JWT-based auth for admin panel
3. **Pagination**: Server-side pagination for large datasets
4. **Search/filter**: Search tickets by keyword, category, date
5. **Charts/dashboard**: Visual analytics of ticket trends
6. **WebSockets**: Real-time updates when new tickets arrive
7. **Multi-language**: Support for non-English tickets

## Running Tests

N/A - Classifier now uses keyword-based classification without unit tests

## Sample Classification Results

| Category | Priority | Urgency | Message | Confidence |
|----------|----------|---------|---------|-------------|
| Technical | P3 | No | Minor delays observed in loading certain pages. | 100 |
| Technical | P2 | Yes | Noticeable latency affecting performance during usage. | 83 |
| Technical | P1 | Yes | Frequent crashes during core application workflows. | 74 |
| Technical | P0 | Yes | Application completely down, all services inaccessible. | 73 |
| Account | P1 | Yes | Unable to access account due to login failures. | 90 |
| Account | P3 | No | Need assistance updating account details and information. | 61 |
| Feature Request | P3 | No | Advanced filtering feature would improve operational efficiency. | 67 |
| Feature Request | P0 | Yes | Missing export feature blocking critical operational workflows. | 96 |
| Security | P0 | Yes | Critical security breach, account fully compromised by attacker | 100 |