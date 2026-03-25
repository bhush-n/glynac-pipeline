import os
import requests
from datetime import datetime, date
from decimal import Decimal
from sqlalchemy.orm import Session
from sqlalchemy.dialects.postgresql import insert
from models.customer import Customer

MOCK_SERVER_URL = os.getenv("MOCK_SERVER_URL", "http://mock-server:5000")


def fetch_all_customers() -> list[dict]:
    """Fetch all customers from the Flask mock server, handling pagination."""
    customers = []
    page = 1
    limit = 50

    while True:
        resp = requests.get(
            f"{MOCK_SERVER_URL}/api/customers",
            params={"page": page, "limit": limit},
            timeout=10,
        )
        resp.raise_for_status()
        payload = resp.json()

        batch = payload.get("data", [])
        customers.extend(batch)

        total = payload.get("total", 0)
        if len(customers) >= total or not batch:
            break

        page += 1

    return customers


def _parse_customer(raw: dict) -> dict:
    """Coerce raw dict fields to correct Python types."""
    dob = raw.get("date_of_birth")
    created = raw.get("created_at")
    balance = raw.get("account_balance")

    return {
        "customer_id": raw["customer_id"],
        "first_name": raw["first_name"],
        "last_name": raw["last_name"],
        "email": raw["email"],
        "phone": raw.get("phone"),
        "address": raw.get("address"),
        "date_of_birth": date.fromisoformat(dob) if dob else None,
        "account_balance": Decimal(str(balance)) if balance is not None else None,
        "created_at": datetime.fromisoformat(created.replace("Z", "+00:00")) if created else None,
    }


def upsert_customers(db: Session, customers: list[dict]) -> int:
    """Upsert customer records into PostgreSQL. Returns count of processed rows."""
    if not customers:
        return 0

    records = [_parse_customer(c) for c in customers]

    stmt = insert(Customer).values(records)
    stmt = stmt.on_conflict_do_update(
        index_elements=["customer_id"],
        set_={
            "first_name": stmt.excluded.first_name,
            "last_name": stmt.excluded.last_name,
            "email": stmt.excluded.email,
            "phone": stmt.excluded.phone,
            "address": stmt.excluded.address,
            "date_of_birth": stmt.excluded.date_of_birth,
            "account_balance": stmt.excluded.account_balance,
            "created_at": stmt.excluded.created_at,
        },
    )
    db.execute(stmt)
    db.commit()
    return len(records)
