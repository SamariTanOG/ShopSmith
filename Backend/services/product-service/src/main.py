import time
import uuid

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from config import settings
from db.session import Base, engine
from models import product  # noqa: F401 - ensures Product model registers with Base.metadata
from routers.products import router as products_router
from shared import register_exception_handlers

app = FastAPI(title=settings.APP_NAME)

register_exception_handlers(app)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def request_context_middleware(request: Request, call_next):
    request_id = str(uuid.uuid4())
    start_time = time.perf_counter()
    response = await call_next(request)
    process_time_ms = (time.perf_counter() - start_time) * 1000
    response.headers["X-Request-ID"] = request_id
    response.headers["X-Process-Time-Ms"] = f"{process_time_ms:.2f}"
    return response


Base.metadata.create_all(bind=engine)

app.include_router(products_router)


@app.get("/health", tags=["Health"])
def health_check():
    return {"status": "ok", "service": "product-service"}