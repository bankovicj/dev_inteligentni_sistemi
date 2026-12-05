"""Pydantic models for API requests and responses."""

from pydantic import BaseModel


class HealthOut(BaseModel):
    status: str
    version: str
    detector: str
    geocoder: str
    auto_report: bool
