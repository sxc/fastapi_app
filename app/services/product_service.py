import asyncio
import json
from typing import AsyncIterator, List, Optional

from app.models import Product, ProductCreate

products = []
indexed_product_ids: set[int] = set()
next_id = 1
SLOW_OPERATION_SECONDS = 1
INDEXING_SECONDS = 2
STREAM_DELAY_SECONDS = 0.5


def create_product(product: ProductCreate) -> Product:
    global next_id
    new_product = Product(id=next_id, **product.model_dump())
    products.append(new_product)
    next_id += 1
    return new_product


def list_products() -> List[Product]:
    return products


def get_product(product_id: int) -> Optional[Product]:
    for product in products:
        if product.id == product_id:
            return product
    return None


async def get_product_slowly(product_id: int) -> Optional[Product]:
    await asyncio.sleep(SLOW_OPERATION_SECONDS)
    return get_product(product_id)


async def stream_products() -> AsyncIterator[str]:
    snapshot = list(products)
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
    for index, product in enumerate(products):
        if product.id == product_id:
            updated_product = Product(id=product_id, **updated.model_dump())
            products[index] = updated_product
            return updated_product
    return None


def delete_product(product_id: int) -> bool:
    for index, product in enumerate(products):
        if product.id == product_id:
            products.pop(index)
            return True
    return False
