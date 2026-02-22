import sys
from pathlib import Path

# Add backend directory to sys.path to resolve 'app' module
# This allows running the script directly from any directory
current_dir = Path(__file__).resolve().parent
backend_dir = current_dir.parent
sys.path.insert(0, str(backend_dir))

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from app.core.config import settings
from app.db.session import engine, Base
from app.api.api import api_router
from app.models import user, project, requirement, requirement_file, test_design, test_plan, system  # Import ALL models to ensure they are registered
import uvicorn
import os

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: Create tables
    print("Creating database tables...")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    print("Database tables created successfully.")
    yield
    # Shutdown

app = FastAPI(
    title=settings.PROJECT_NAME,
    openapi_url=f"{settings.API_V1_STR}/openapi.json",
    lifespan=lifespan
)

# CORS
if settings.BACKEND_CORS_ORIGINS:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[str(origin) for origin in settings.BACKEND_CORS_ORIGINS],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

# API Router
app.include_router(api_router, prefix=settings.API_V1_STR)

# Static Files (Frontend)
frontend_dir = Path(backend_dir).parent / "frontend"
if frontend_dir.exists():
    print(f"Mounting frontend from: {frontend_dir}")
    
    # 1. 优先挂载 /src 目录下的静态文件（Vue组件等）
    app.mount("/src", StaticFiles(directory=str(frontend_dir / "src")), name="src")
    
    # 2. 挂载其他静态资源（如果 index.html 引用了相对路径的 favicon.ico 等）
    # 但不要挂载根目录，以免拦截所有请求
    
    from fastapi.responses import FileResponse
    
    # 3. 处理根路径请求
    @app.get("/")
    async def serve_index():
        return FileResponse(str(frontend_dir / "index.html"))

    # 4. 捕获所有非 API 的前端路由（SPA 支持）
    @app.get("/{full_path:path}")
    async def serve_frontend(full_path: str):
        # 排除 API 请求
        if full_path.startswith(settings.API_V1_STR.lstrip("/")):
             return None # 让 FastAPI 继续匹配 API 路由
        
        # 检查请求的是否是具体文件（如 favicon.ico）
        file_path = frontend_dir / full_path
        if file_path.is_file():
            return FileResponse(str(file_path))
            
        # 默认返回 index.html 以支持前端路由
        return FileResponse(str(frontend_dir / "index.html"))
else:
    print(f"WARNING: Frontend directory not found at {frontend_dir}")

if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
