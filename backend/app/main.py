from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.env import get_settings
from app.dependencies import get_graph
from app.routers.blogs import router as blogs_router
from app.routers.chat import router as chat_router
from app.routers.health import router as health_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    get_graph()
    yield


settings = get_settings()
app = FastAPI(title="Portfolio API", lifespan=lifespan)
app.include_router(blogs_router, prefix="/api/v1")
app.include_router(chat_router, prefix="/api/v1")
app.include_router(health_router)

app.add_middleware(
    CORSMiddleware,
    allow_origins=list(settings.cors_allow_origins),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)
