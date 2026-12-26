"""Motion analytics, alerts and per-device summaries."      ""

import numpy as np
import pandas as pd

from .config import Config
from .geo import haversine_m

REQUIRED_COLUMNS = ("device_id", "timestamp", "lat", "lon")
ALERT_COLUMNS = ["device_id", "timestamp", "type", "detail"]


def _round(x, nd):
    return None if pd.isna(x) else round(float(x), nd)


def load_pings(path) -> pd.DataFrame:
    df = pd.read_csv(path)
    missing = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing:
        raise ValueError(f"Missing required columns: {', '.join(missing)}")
    df = df.dropna(subset=list(REQUIRED_COLUMNS)).copy()
    df["timestamp"] = pd.to_datetime(df["timestamp"])
    df["lat"] = df["lat"].astype(float)
    df["lon"] = df["lon"].astype(float)
    return df.sort_values(["device_id", "timestamp"]).reset_index(drop=True)


def add_motion(df: pd.DataFrame) -> pd.DataFrame:
    """Add step distance (m) and observed speed (km/h) from consecutive pings."""
    out = df.copy()
    out["timestamp"] = pd.to_datetime(out["timestamp"])
    out = out.sort_values(["device_id", "timestamp"]).reset_index(drop=True)
    grouped = out.groupby("device_id")
    prev_lat = grouped["lat"].shift()
    prev_lon = grouped["lon"].shift()
    prev_ts = grouped["timestamp"].shift()

    dt_s = (out["timestamp"] - prev_ts).dt.total_seconds()
    step = haversine_m(prev_lat, prev_lon, out["lat"], out["lon"])
    out["step_m"] = step
    out["observed_kmh"] = np.where(dt_s > 0, step / dt_s * 3.6, np.nan)
    return out


def overspeed_alerts(moves: pd.DataFrame, cfg: Config) -> list:
    hot = moves[moves["observed_kmh"] > cfg.speed_limit_kmh]
    return [
        {
            "device_id": r.device_id,
            "timestamp": r.timestamp,
            "type": "overspeed",
            "detail": f"{r.observed_kmh:.1f} km/h (limit {cfg.speed_limit_kmh:g})",
        }
        for r in hot.itertuples()
    ]


def idle_alerts(moves: pd.DataFrame, cfg: Config) -> list:
    """Report runs of consecutive stationary pings lasting at least idle_minutes."""
    alerts = []
    for device, g in moves.groupby("device_id"):
        still = (g["observed_kmh"] < cfg.stationary_kmh).to_numpy()
        ts = g["timestamp"].to_numpy()
        n = len(still)
        i = 0
        while i < n:
            if not still[i]:
                i += 1
                continue
            j = i
            while j + 1 < n and still[j + 1]:
                j += 1
            minutes = (ts[j] - ts[i]) / np.timedelta64(1, "m")
            if minutes >= cfg.idle_minutes:
                alerts.append({
                    "device_id": device,
                    "timestamp": pd.Timestamp(ts[i]),
                    "type": "idle",
                    "detail": f"stationary for {minutes:.0f} min",
                })
            i = j + 1
    return alerts


def geofence_alerts(moves: pd.DataFrame, cfg: Config) -> list:
    """Report enter and exit events for each circular geofence."""
    alerts = []
    for device, g in moves.groupby("device_id"):
        timestamps = g["timestamp"].to_numpy()
        for zone in cfg.geofences:
            dist = haversine_m(g["lat"].to_numpy(), g["lon"].to_numpy(), zone.lat, zone.lon)
            inside = dist <= zone.radius_m
            for k in range(1, len(inside)):
                if inside[k] != inside[k - 1]:
                    alerts.append({
                        "device_id": device,
                        "timestamp": pd.Timestamp(timestamps[k]),
                        "type": "geofence_enter" if inside[k] else "geofence_exit",
                        "detail": zone.name,
                    })
    return alerts


def device_summary(moves: pd.DataFrame, alerts: pd.DataFrame) -> pd.DataFrame:
    counts = alerts.groupby("device_id").size() if len(alerts) else pd.Series(dtype=int)
    rows = []
    for device, g in moves.groupby("device_id"):
        rows.append({
            "device_id": device,
            "pings": int(len(g)),
            "distance_km": _round(g["step_m"].sum() / 1000, 2),
            "avg_speed_kmh": _round(g["observed_kmh"].mean(), 1),
            "max_speed_kmh": _round(g["observed_kmh"].max(), 1),
            "alerts": int(counts.get(device, 0)),
        })
    return pd.DataFrame(rows)


def analyze(df: pd.DataFrame, cfg: Config) -> dict:
    """Run all analytics. Returns summary, alerts, per-device table and motion data."""
    moves = add_motion(df)
    alerts = pd.DataFrame(
        overspeed_alerts(moves, cfg) + idle_alerts(moves, cfg) + geofence_alerts(moves, cfg),
        columns=ALERT_COLUMNS,
    ).sort_values(["device_id", "timestamp"]).reset_index(drop=True)

    summary = {
        "devices": int(moves["device_id"].nunique()),
        "pings": int(len(moves)),
        "total_distance_km": _round(moves["step_m"].sum() / 1000, 2),
        "total_alerts": int(len(alerts)),
        "alerts_by_type": {str(k): int(v) for k, v in alerts["type"].value_counts().items()},
    }
    return {
        "summary": summary,
        "alerts": alerts,
        "devices": device_summary(moves, alerts),
        "moves": moves,
    }
