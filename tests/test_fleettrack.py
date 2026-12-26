import json
from dataclasses import replace

import pandas as pd
import pytest

from fleettrack.analytics import ALERT_COLUMNS, add_motion, analyze, geofence_alerts, idle_alerts, overspeed_alerts
from fleettrack.cli import main
from fleettrack.config import Config, Geofence
from fleettrack.geo import haversine_m
from fleettrack.report import save_outputs
from fleettrack.simulate import simulate_pings


def _track(device, rows):
    """rows: list of (timestamp_str, lat, lon)."""
    return pd.DataFrame(
        [{"device_id": device, "timestamp": t, "lat": la, "lon": lo} for t, la, lo in rows]
    )


def test_haversine_one_degree_longitude_at_equator():
    assert abs(haversine_m(0, 0, 0, 1) - 111_195) < 200


def test_simulate_is_reproducible_and_complete():
    a = simulate_pings(n_devices=3, pings_per_device=50, seed=1)
    b = simulate_pings(n_devices=3, pings_per_device=50, seed=1)
    pd.testing.assert_frame_equal(a, b)
    assert a["device_id"].nunique() == 3
    assert len(a) == 150


def test_observed_speed_from_consecutive_pings():
    # 0.01 degrees of latitude is about 1112 m; one minute apart gives about 66.7 km/h
    df = _track("V1", [("2026-01-01 00:00:00", 13.00, 77.0), ("2026-01-01 00:01:00", 13.01, 77.0)])
    moves = add_motion(df)
    assert moves["observed_kmh"].iloc[1] == pytest.approx(66.7, abs=0.5)
    assert pd.isna(moves["observed_kmh"].iloc[0])


def test_overspeed_alert_fires_above_limit():
    df = _track("V1", [("2026-01-01 00:00:00", 13.00, 77.0), ("2026-01-01 00:01:00", 13.01, 77.0)])
    cfg = replace(Config(), speed_limit_kmh=60)
    alerts = overspeed_alerts(add_motion(df), cfg)
    assert len(alerts) == 1 and alerts[0]["type"] == "overspeed"


def test_idle_alert_after_long_stop():
    rows = [(f"2026-01-01 00:{m:02d}:00", 13.0, 77.0) for m in range(0, 15)]  # stationary 14 minutes
    alerts = idle_alerts(add_motion(_track("V1", rows)), Config())
    assert len(alerts) == 1 and alerts[0]["type"] == "idle"


def test_short_stop_is_not_idle():
    rows = [(f"2026-01-01 00:{m:02d}:00", 13.0, 77.0) for m in range(0, 4)]
    assert idle_alerts(add_motion(_track("V1", rows)), Config()) == []


def test_geofence_enter_and_exit_events():
    zone = Geofence("depot", 13.0, 77.0, 500.0)
    far = (13.05, 77.0)  # about 5.5 km away
    rows = [
        ("2026-01-01 00:00:00", *far),
        ("2026-01-01 00:01:00", 13.0, 77.0),   # enters
        ("2026-01-01 00:02:00", 13.0, 77.0),
        ("2026-01-01 00:03:00", *far),         # exits
    ]
    alerts = geofence_alerts(add_motion(_track("V1", rows)), replace(Config(), geofences=(zone,)))
    assert [a["type"] for a in alerts] == ["geofence_enter", "geofence_exit"]


def test_analyze_end_to_end_and_outputs(tmp_path):
    df = simulate_pings(n_devices=3, pings_per_device=120, seed=7)
    cfg = replace(Config(), artifacts_dir=tmp_path / "out")
    from fleettrack.analytics import load_pings  # noqa: F401  (ensures import path works)

    result = analyze(df, cfg)
    assert list(result["alerts"].columns) == ALERT_COLUMNS
    assert result["summary"]["devices"] == 3
    assert len(result["devices"]) == 3

    save_outputs(result, cfg)
    for name in ("summary.json", "alerts.csv", "device_summary.csv", "route_map.png"):
        assert (cfg.artifacts_dir / name).exists(), name
    assert json.loads((cfg.artifacts_dir / "summary.json").read_text())["pings"] == 360


def test_cli_simulate_then_analyze(tmp_path):
    data = tmp_path / "pings.csv"
    assert main(["simulate", "--devices", "2", "--pings", "60", "--out", str(data)]) == 0
    art = tmp_path / "art"
    assert main(["analyze", "--input", str(data), "--artifacts", str(art)]) == 0
    assert (art / "route_map.png").exists()
