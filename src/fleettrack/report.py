"""Saving analysis outputs: JSON summary, CSV tables and a route map.          """

import json
from pathlib import Path

import numpy as np

from .config import Config


def save_route_map(moves, cfg: Config, out_path: Path) -> Path:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(8, 7))
    for device, g in moves.groupby("device_id"):
        ax.plot(g["lon"], g["lat"], linewidth=1, label=device)

    theta = np.linspace(0, 2 * np.pi, 120)
    for zone in cfg.geofences:
        dlat = zone.radius_m / 111_320 * np.cos(theta)
        dlon = zone.radius_m / (111_320 * np.cos(np.radians(zone.lat))) * np.sin(theta)
        ax.plot(zone.lon + dlon, zone.lat + dlat, linestyle="--", color="grey")
        ax.annotate(zone.name, (zone.lon, zone.lat), fontsize=8)

    ax.set_xlabel("Longitude")
    ax.set_ylabel("Latitude")
    ax.set_title("Device routes and geofences")
    ax.set_aspect(1 / np.cos(np.radians(moves["lat"].mean())))
    ax.legend(fontsize=8, loc="best")
    fig.tight_layout()
    fig.savefig(out_path, dpi=120)
    plt.close(fig)
    return out_path


def save_outputs(result: dict, cfg: Config) -> Path:
    out = Path(cfg.artifacts_dir)
    out.mkdir(parents=True, exist_ok=True)
    (out / "summary.json").write_text(json.dumps(result["summary"], indent=2))
    result["alerts"].to_csv(out / "alerts.csv", index=False)
    result["devices"].to_csv(out / "device_summary.csv", index=False)
    save_route_map(result["moves"], cfg, out / "route_map.png")
    return out
