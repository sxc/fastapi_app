import asyncio
from typing import List, Optional

from app.models import Product, ProductCreate

products = []
next_id = 1
SLOW_OPERATION_SECONDS = 1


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
