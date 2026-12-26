"""Simulated GPS pings for devices you own, used for demos and tests      .

Each simulated vehicle drives a random walk with occasional stops and speeding
spikes, so the alert logic has something to find.
"""

from datetime import datetime

import numpy as np
import pandas as pd

from .geo import offset_position

CENTER_LAT = 12.97
CENTER_LON = 77.59
INTERVAL_S = 60


def simulate_pings(n_devices: int = 5, pings_per_device: int = 240, seed: int = 42,
                   start: datetime = datetime(2026, 12, 1, 8, 0)) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    rows = []
    for d in range(1, n_devices + 1):
        device_id = f"VEH-{d:03d}"
        lat = CENTER_LAT + rng.uniform(-0.04, 0.04)
        lon = CENTER_LON + rng.uniform(-0.04, 0.04)
        heading = rng.uniform(0, 2 * np.pi)
        stopped = False
        ts = pd.Timestamp(start)

        for _ in range(pings_per_device):
            if stopped:
                speed = 0.0
                stopped = rng.random() > 0.2  # stops last several minutes
            elif rng.random() < 0.03:
                stopped = True
                speed = 0.0
            elif rng.random() < 0.04:
                speed = rng.uniform(105, 125)  # one-off speeding spike
            else:
                speed = max(0.0, rng.normal(35, 10))

            rows.append({
                "device_id": device_id,
                "timestamp": ts.strftime("%Y-%m-%d %H:%M:%S"),
                "lat": round(lat, 6),
                "lon": round(lon, 6),
            })

            heading += rng.normal(0, 0.2)
            lat, lon = offset_position(lat, lon, speed / 3.6 * INTERVAL_S, heading)
            ts += pd.Timedelta(seconds=INTERVAL_S)

    return pd.DataFrame(rows)
