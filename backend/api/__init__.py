"""
API router initialization
"""

from fastapi import APIRouter
from backend.api import plan as plan_module

# Import actual routers
plan = plan_module.router

# Create placeholder routers for future implementation
auth = APIRouter()
events = APIRouter()
functions = APIRouter()
mcp = APIRouter()
react = APIRouter()

__all__ = ["auth", "plan", "events", "functions", "mcp", "react"]
