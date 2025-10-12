from __future__ import annotations
from typing import Any, Dict, List, Optional
from fastapi import FastAPI, Query
from pydantic import BaseModel
from service import recommend

app = FastAPI(title="Emergency Landing Recommender API", version="1.0")

class RecommendRequest(BaseModel):
    aircraft_type: str
    fuel_left: float
    lat: float
    lon: float
    fuel_unit: str = "kg"
    topk: int = 10
    require_lights: bool = False
    country: Optional[str] = None
    bbox: Optional[str] = None
    weather: bool = False
    weather_timeout: Optional[float] = None
    weather_max_stations: Optional[int] = None
    weather_concurrency: Optional[int] = None

@app.post("/recommend")
def post_recommend(req: RecommendRequest) -> List[Dict[str, Any]]:
    return recommend(**req.dict())

@app.get("/health")
def health() -> Dict[str, str]:
    return {"status": "ok"}
