"""
API Package routing.
"""
from fastapi import APIRouter
from .dashboard import router as dashboard_router
from .datasets import router as datasets_router
from .tests import router as tests_router
from .analysis import router as analysis_router
from .reports import router as reports_router

api_router = APIRouter(prefix="/api")

api_router.include_router(dashboard_router, tags=["Dashboard"])
api_router.include_router(datasets_router, tags=["Datasets"])
api_router.include_router(tests_router, tags=["Tests"])
api_router.include_router(analysis_router, tags=["Analysis"])
api_router.include_router(reports_router, tags=["Reports"])
