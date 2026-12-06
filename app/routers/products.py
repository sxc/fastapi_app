from typing import List, Optional

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse

from app.auth import get_current_user, require_admin
from app.models import Product, ProductCreate
from app.services import product_service

router = APIRouter(dependencies=[Depends(get_current_user)])


@router.post("/products", response_model=Product, status_code=201)
def create_product(product: ProductCreate) -> Product:
    return product_service.create_product(product)


@router.get("/products", response_model=List[Product])
def list_products(
    skip: int = Query(0, ge=0),
    limit: Optional[int] = Query(None, ge=1),
) -> List[Product]:
    return product_service.list_products(skip=skip, limit=limit)


@router.get("/products/stream")
async def stream_products() -> StreamingResponse:
    return StreamingResponse(product_service.stream_products(), media_type="application/x-ndjson")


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


@router.post("/products/{product_id}/index", status_code=202)
def index_product(product_id: int, background_tasks: BackgroundTasks) -> dict:
    if product_service.get_product(product_id) is None:
        raise HTTPException(status_code=404, detail=f"Product with id {product_id} not found")
    background_tasks.add_task(product_service.index_product, product_id)
    return {"message": "Product indexing started", "product_id": product_id}


@router.get("/products/{product_id}/index-status")
def get_index_status(product_id: int) -> dict:
    if product_service.get_product(product_id) is None:
        raise HTTPException(status_code=404, detail=f"Product with id {product_id} not found")
    return {"product_id": product_id, "indexed": product_service.is_product_indexed(product_id)}


@router.put("/products/{product_id}", response_model=Product, status_code=200)
def update_product(product_id: int, updated: ProductCreate) -> Product:
    updated_product = product_service.update_product(product_id, updated)
    if updated_product is None:
        raise HTTPException(status_code=404, detail=f"Product with id {product_id} not found")
    return updated_product


@router.delete("/products/{product_id}", dependencies=[Depends(require_admin)])
def delete_product(product_id: int) -> dict:
    if not product_service.delete_product(product_id):
        raise HTTPException(status_code=404, detail=f"Product with id {product_id} not found")
    return {"message": "Product deleted"}
