from fastapi import APIRouter

from app.api.v1.endpoints import auth, requirements, test_design, test_plans, system, projects, files

api_router = APIRouter()
api_router.include_router(auth.router, prefix="/auth", tags=["auth"])
api_router.include_router(projects.router, prefix="/projects", tags=["projects"])
api_router.include_router(files.router, prefix="/files", tags=["files"])
api_router.include_router(requirements.router, prefix="/requirements", tags=["requirements"])
api_router.include_router(test_design.router, prefix="/test-design", tags=["test-design"])
api_router.include_router(test_plans.router, prefix="/test-plans", tags=["test-plans"])
api_router.include_router(system.router, prefix="/system", tags=["system"])
