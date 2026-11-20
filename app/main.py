from fastapi import FastAPI

from app.routers import products

app = FastAPI()
app.include_router(products.router)


@app.get("/health", status_code=200)
def health() -> dict:
    return {"status": "ok"}
