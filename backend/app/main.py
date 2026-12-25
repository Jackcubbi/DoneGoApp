from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.bootstrap import init_db
from app.config import settings
from app.routers import auth, reports, work_codes, projects, stats, avatars, admin, support, firms, notifications, price_lists, downloads, timer, push


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(title="DoneGo API", version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(reports.router)
app.include_router(work_codes.router)
app.include_router(projects.router)
app.include_router(price_lists.router)
app.include_router(stats.router)
app.include_router(avatars.router)
app.include_router(admin.router)
app.include_router(support.router)
app.include_router(support.admin_router)
app.include_router(firms.router)
app.include_router(notifications.router)
app.include_router(downloads.router)
app.include_router(timer.router)
app.include_router(push.router)


@app.get("/health", tags=["health"])
def health():
    return {"status": "ok"}
