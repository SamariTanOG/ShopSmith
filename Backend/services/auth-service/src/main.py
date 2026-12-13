import time
import uuid

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from config import settings
from db.session import Base, engine
from models import user  # noqa: F401 - ensures User model registers with Base.metadata
from routers.auth import router as auth_router
from shared import register_exception_handlers

app = FastAPI(title=settings.APP_NAME)

# 1. Global Exception Handler (from shared)
register_exception_handlers(app)

# 2. Middleware (runs before Controller)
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


# 3. Create tables on startup (for quick local dev before switching to Alembic)
Base.metadata.create_all(bind=engine)

# 4. Mount Controllers
app.include_router(auth_router)


@app.get("/health", tags=["Health"])
def health_check():
    return {"status": "ok", "service": "auth-service"}