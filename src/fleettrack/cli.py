"""Command-line interface: fleettrack {simulate,analyze}."        ""

import argparse
import json
import sys
from dataclasses import replace
from pathlib import Path

from .analytics import analyze, load_pings
from .config import Config
from .report import save_outputs
from .simulate import simulate_pings


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="fleettrack", description="GPS monitoring for devices you own.")
    sub = parser.add_subparsers(dest="command", required=True)

    sim = sub.add_parser("simulate", help="Generate simulated pings for demos and testing.")
    sim.add_argument("--devices", type=int, default=5)
    sim.add_argument("--pings", type=int, default=240)
    sim.add_argument("--seed", type=int, default=42)
    sim.add_argument("--out", type=Path, default=Path("data/pings.csv"))

    ana = sub.add_parser("analyze", help="Compute alerts, device summaries and a route map.")
    ana.add_argument("--input", type=Path, required=True)
    ana.add_argument("--artifacts", type=Path, default=Path("artifacts"))
    ana.add_argument("--speed-limit", type=float, default=Config.speed_limit_kmh)
    ana.add_argument("--idle-minutes", type=float, default=Config.idle_minutes)

    return parser


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)

    if args.command == "simulate":
        df = simulate_pings(n_devices=args.devices, pings_per_device=args.pings, seed=args.seed)
        args.out.parent.mkdir(parents=True, exist_ok=True)
        df.to_csv(args.out, index=False)
        print(f"Wrote {len(df)} simulated pings for {args.devices} devices to {args.out}")

    elif args.command == "analyze":
        cfg = replace(
            Config(),
            artifacts_dir=args.artifacts,
            speed_limit_kmh=args.speed_limit,
            idle_minutes=args.idle_minutes,
        )
        result = analyze(load_pings(args.input), cfg)
        save_outputs(result, cfg)
        print(json.dumps(result["summary"], indent=2))

    return 0


if __name__ == "__main__":
    sys.exit(main())
