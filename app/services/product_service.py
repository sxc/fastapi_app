import asyncio
import json
from typing import AsyncIterator, List, Optional

from app.database import SessionLocal
from app.db_models import ProductDB
from app.models import Product, ProductCreate

indexed_product_ids: set[int] = set()
SLOW_OPERATION_SECONDS = 1
INDEXING_SECONDS = 2
STREAM_DELAY_SECONDS = 0.5


def _to_product(row: ProductDB) -> Product:
    return Product(
        id=row.id,
        name=row.name,
        price=row.price,
        description=row.description,
    )


def create_product(product: ProductCreate) -> Product:
    with SessionLocal() as db:
        row = ProductDB(**product.model_dump())
        db.add(row)
        db.commit()
        db.refresh(row)
        return _to_product(row)


def list_products(skip: int = 0, limit: Optional[int] = None) -> List[Product]:
    with SessionLocal() as db:
        query = db.query(ProductDB).order_by(ProductDB.id).offset(skip)
        if limit is not None:
            query = query.limit(limit)
        rows = query.all()
        return [_to_product(row) for row in rows]


def get_product(product_id: int) -> Optional[Product]:
    with SessionLocal() as db:
        row = db.get(ProductDB, product_id)
        return _to_product(row) if row is not None else None


async def get_product_slowly(product_id: int) -> Optional[Product]:
    await asyncio.sleep(SLOW_OPERATION_SECONDS)
    return get_product(product_id)


async def stream_products() -> AsyncIterator[str]:
    snapshot = list_products()
    yield json.dumps({"event": "started", "count": len(snapshot)}) + "\n"
    await asyncio.sleep(STREAM_DELAY_SECONDS)
    for product in snapshot:
        yield json.dumps({"event": "product", "data": product.model_dump()}) + "\n"
        await asyncio.sleep(STREAM_DELAY_SECONDS)
    yield json.dumps({"event": "completed", "count": len(snapshot)}) + "\n"


async def index_product(product_id: int) -> None:
    await asyncio.sleep(INDEXING_SECONDS)
    indexed_product_ids.add(product_id)


def is_product_indexed(product_id: int) -> bool:
    return product_id in indexed_product_ids


def update_product(product_id: int, updated: ProductCreate) -> Optional[Product]:
    with SessionLocal() as db:
        row = db.get(ProductDB, product_id)
        if row is None:
            return None
        row.name = updated.name
        row.price = updated.price
        row.description = updated.description
        db.commit()
        db.refresh(row)
        return _to_product(row)


def delete_product(product_id: int) -> bool:
    with SessionLocal() as db:
        row = db.get(ProductDB, product_id)
        if row is None:
            return False
        db.delete(row)
        db.commit()
        indexed_product_ids.discard(product_id)
        return True
