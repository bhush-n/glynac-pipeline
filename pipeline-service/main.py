from contextlib import asynccontextmanager
from fastapi import FastAPI, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import func

from database import get_db, init_db
from models.customer import Customer
from services.ingestion import fetch_all_customers, upsert_customers


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(title="Customer Pipeline Service", lifespan=lifespan)


@app.get("/api/health")
def health():
    return {"status": "ok", "service": "pipeline-service"}


@app.post("/api/ingest")
def ingest(db: Session = Depends(get_db)):
    try:
        customers = fetch_all_customers()
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Failed to fetch from mock server: {exc}")

    try:
        count = upsert_customers(db, customers)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Database upsert failed: {exc}")

    return {"status": "success", "records_processed": count}


@app.get("/api/customers")
def list_customers(
    page: int = Query(1, ge=1),
    limit: int = Query(10, ge=1, le=100),
    db: Session = Depends(get_db),
):
    total = db.query(func.count(Customer.customer_id)).scalar()
    offset = (page - 1) * limit
    rows = db.query(Customer).offset(offset).limit(limit).all()

    data = [
        {
            "customer_id": r.customer_id,
            "first_name": r.first_name,
            "last_name": r.last_name,
            "email": r.email,
            "phone": r.phone,
            "address": r.address,
            "date_of_birth": r.date_of_birth.isoformat() if r.date_of_birth else None,
            "account_balance": float(r.account_balance) if r.account_balance is not None else None,
            "created_at": r.created_at.isoformat() if r.created_at else None,
        }
        for r in rows
    ]

    return {"data": data, "total": total, "page": page, "limit": limit}


@app.get("/api/customers/{customer_id}")
def get_customer(customer_id: str, db: Session = Depends(get_db)):
    customer = db.query(Customer).filter(Customer.customer_id == customer_id).first()
    if customer is None:
        raise HTTPException(status_code=404, detail="Customer not found")

    return {
        "data": {
            "customer_id": customer.customer_id,
            "first_name": customer.first_name,
            "last_name": customer.last_name,
            "email": customer.email,
            "phone": customer.phone,
            "address": customer.address,
            "date_of_birth": customer.date_of_birth.isoformat() if customer.date_of_birth else None,
            "account_balance": float(customer.account_balance) if customer.account_balance is not None else None,
            "created_at": customer.created_at.isoformat() if customer.created_at else None,
        }
    }
