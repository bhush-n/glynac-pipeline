# Customer Data Pipeline

A 3-service Docker pipeline: Flask mock server → FastAPI ingestion → PostgreSQL.

## Quick Start

```bash
docker compose up -d
```

Wait ~10 seconds for all services to be healthy, then:

```bash
# Health checks
curl http://localhost:5001/api/health
curl http://localhost:8001/api/health

# Browse mock data (Flask)
curl "http://localhost:5001/api/customers?page=1&limit=5"
curl http://localhost:5001/api/customers/CUST001

# Ingest all data into PostgreSQL
curl -X POST http://localhost:8001/api/ingest

# Query ingested data (FastAPI → PostgreSQL)
curl "http://localhost:8001/api/customers?page=1&limit=5"
curl http://localhost:8001/api/customers/CUST001
```

## Services

| Service | Port (host) | Description |
|---------|-------------|-------------|
| mock-server | 5001 | Flask REST API serving 20 customers from JSON |
| pipeline-service | 8001 | FastAPI ingestion + query service |
| postgres | 5433 | PostgreSQL 15 database |

## Endpoints

### Flask Mock Server (port 5000)
| Method | Path | Description |
|--------|------|-------------|
| GET | /api/health | Health check |
| GET | /api/customers | Paginated list (`page`, `limit` params) |
| GET | /api/customers/{id} | Single customer or 404 |

### FastAPI Pipeline Service (port 8000)
| Method | Path | Description |
|--------|------|-------------|
| GET | /api/health | Health check |
| POST | /api/ingest | Fetch all from Flask, upsert into PostgreSQL |
| GET | /api/customers | Paginated list from database |
| GET | /api/customers/{id} | Single customer from database or 404 |

Interactive API docs: http://localhost:8001/docs

## Teardown

```bash
docker compose down -v
```
