"""Configuration: alert thresholds and geofences."""

from dataclasses import dataclass
from pathlib import Path

               
@dataclass(frozen=True)
class Geofence:
    name: str
    lat: float
    lon: float
    radius_m: float


DEFAULT_GEOFENCES = (
    Geofence("depot", 12.97, 77.59, 1500.0),
    Geofence("client_site", 13.02, 77.65, 1000.0),
)


@dataclass(frozen=True)
class Config:
    speed_limit_kmh: float = 100.0
    idle_minutes: float = 10.0
    stationary_kmh: float = 1.0
    geofences: tuple = DEFAULT_GEOFENCES
    artifacts_dir: Path = Path("artifacts")
