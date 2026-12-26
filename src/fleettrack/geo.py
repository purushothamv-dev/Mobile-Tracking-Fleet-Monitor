"""Geographic helpers."""

import numpy as np
        
EARTH_RADIUS_M = 6_371_000.0
METERS_PER_DEGREE_LAT = 111_320.0


def haversine_m(lat1, lon1, lat2, lon2):
    """Great-circle distance in metres. Accepts scalars or array-likes."""
    lat1, lon1, lat2, lon2 = (np.radians(np.asarray(v, dtype=float)) for v in (lat1, lon1, lat2, lon2))
    dlat = lat2 - lat1
    dlon = lon2 - lon1
    a = np.sin(dlat / 2) ** 2 + np.cos(lat1) * np.cos(lat2) * np.sin(dlon / 2) ** 2
    return 2 * EARTH_RADIUS_M * np.arcsin(np.sqrt(a))


def offset_position(lat, lon, distance_m, heading_rad):
    """Move a point by distance_m along a compass-like heading (radians from east)."""
    dlat = distance_m * np.cos(heading_rad) / METERS_PER_DEGREE_LAT
    dlon = distance_m * np.sin(heading_rad) / (METERS_PER_DEGREE_LAT * np.cos(np.radians(lat)))
    return lat + dlat, lon + dlon
