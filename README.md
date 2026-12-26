# mobile-tracking-fleet-monitor

A GPS monitoring toolkit for vehicles or devices **you own**. It takes location pings, computes speed and distance, raises overspeed, idle and geofence alerts, summarizes each device, and draws a route map. A simulator generates demo data, so it runs without real hardware.

This project is not built to track people's phones without their knowledge. Only use it with devices whose owners know about and agree to the tracking.

## Features

- **Motion analytics**: distance between pings (haversine) and observed speed for each device.
- **Alerts**: overspeed, idle (stationary for a set time) and geofence enter/exit events.
- **Per-device summary**: pings, distance, average and maximum speed, alert counts.
- **Route map**: device routes with geofence circles, saved as PNG.
- **Simulator**: reproducible random-walk tracks with stops and speeding spikes.
- **CLI**: `simulate` and `analyze` subcommands.
- **Quality**: pytest suite, GitHub Actions CI, and a Dockerfile.

## Quick start

```bash
python -m venv .venv
source .venv/bin/activate            # Windows: .venv\Scripts\activate
pip install -e ".[dev]"

fleettrack simulate --devices 5 --pings 240 --out data/pings.csv
fleettrack analyze --input data/pings.csv --artifacts artifacts --speed-limit 100 --idle-minutes 10
pytest -q
```

## Input format

A CSV with these columns: `device_id, timestamp, lat, lon`. Timestamps should be parseable by pandas, for example `2026-12-01 08:00:00`. Pings are sorted per device before analysis.

## Outputs

| File | Contents |
| --- | --- |
| `summary.json` | Device count, ping count, total distance, alert counts by type |
| `alerts.csv` | Every alert with device, time, type and detail |
| `device_summary.csv` | One row per device |
| `route_map.png` | Routes and geofence circles |

## Configuration

Defaults live in `src/fleettrack/config.py`:

- `speed_limit_kmh`: 100 (set with `--speed-limit`)
- `idle_minutes`: 10 (set with `--idle-minutes`)
- `stationary_kmh`: 1.0, below which a ping counts as stationary
- `geofences`: circular zones with name, latitude, longitude and radius

## Project layout

```
src/fleettrack/
  config.py      # Thresholds and geofences
  geo.py         # Distance and offset helpers
  simulate.py    # Demo GPS data generator
  analytics.py   # Speed, alerts, device summaries
  report.py      # JSON, CSV and route map outputs
  cli.py         # Command-line interface
tests/           # pytest suite
.github/workflows/ci.yml
Dockerfile
```

## Docker

```bash
docker build -t fleet-monitor .
docker run --rm -v "$PWD/data:/app/data" fleet-monitor analyze --input /app/data/pings.csv
```

## Extending

- Replace the simulator with real GPS exports that use the same columns.
- Add zones in `DEFAULT_GEOFENCES` or pass them through `Config`.
- Add alert types in `analytics.py` and include them in `ALERT_COLUMNS`.

## License

MIT. Add a `LICENSE` file before publishing.
