from typing import List

from fastapi import APIRouter, HTTPException

from app import storage
from app.models import Product, ProductCreate

router = APIRouter()


@router.post("/products", response_model=Product, status_code=201)
def create_product(product: ProductCreate) -> Product:
    new_product = Product(id=storage.next_id, **product.model_dump())
    storage.products.append(new_product)
    storage.next_id += 1
    return new_product


@router.get("/products", response_model=List[Product])
def list_products() -> List[Product]:
    return storage.products


@router.get("/products/{product_id}", response_model=Product)
def get_product(product_id: int) -> Product:
    for product in storage.products:
        if product.id == product_id:
            return product
    raise HTTPException(status_code=404, detail=f"Product with id {product_id} not found")


@router.put("/products/{product_id}", response_model=Product, status_code=200)
def update_product(product_id: int, updated: ProductCreate) -> Product:
    for index, product in enumerate(storage.products):
        if product.id == product_id:
            updated_product = Product(id=product_id, **updated.model_dump())
            storage.products[index] = updated_product
            return updated_product
    raise HTTPException(status_code=404, detail=f"Product with id {product_id} not found")


@router.delete("/products/{product_id}")
def delete_product(product_id: int) -> dict:
    for index, product in enumerate(storage.products):
        if product.id == product_id:
            storage.products.pop(index)
            return {"message": "Product deleted"}
    raise HTTPException(status_code=404, detail=f"Product with id {product_id} not found")
