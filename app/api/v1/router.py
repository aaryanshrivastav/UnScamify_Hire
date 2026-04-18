from fastapi import APIRouter
from app.api.v1.endpoints import evaluator

api_router = APIRouter()
api_router.include_router(evaluator.router, prefix="/evaluations", tags=["evaluations"])
