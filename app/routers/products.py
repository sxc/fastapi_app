from typing import List

from fastapi import APIRouter, HTTPException

from app.models import Product, ProductCreate
from app.services import product_service

router = APIRouter()


@router.post("/products", response_model=Product, status_code=201)
def create_product(product: ProductCreate) -> Product:
    return product_service.create_product(product)


@router.get("/products", response_model=List[Product])
def list_products() -> List[Product]:
    return product_service.list_products()


@router.get("/products/{product_id}", response_model=Product)
def get_product(product_id: int) -> Product:
    product = product_service.get_product(product_id)
    if product is None:
        raise HTTPException(status_code=404, detail=f"Product with id {product_id} not found")
    return product


@router.get("/products/{product_id}/slow")
async def slow_product_operation(product_id: int) -> dict:
    product = await product_service.get_product_slowly(product_id)
    if product is None:
        raise HTTPException(status_code=404, detail=f"Product with id {product_id} not found")
    return {"status": "completed", "product_id": product_id, "product": product}


@router.put("/products/{product_id}", response_model=Product, status_code=200)
def update_product(product_id: int, updated: ProductCreate) -> Product:
    updated_product = product_service.update_product(product_id, updated)
    if updated_product is None:
        raise HTTPException(status_code=404, detail=f"Product with id {product_id} not found")
    return updated_product


@router.delete("/products/{product_id}")
def delete_product(product_id: int) -> dict:
    if not product_service.delete_product(product_id):
        raise HTTPException(status_code=404, detail=f"Product with id {product_id} not found")
    return {"message": "Product deleted"}
