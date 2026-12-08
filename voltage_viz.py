"""Patient voltage monitoring: load, clean and chart readings per patient.

Usage:
    python voltage_viz.py data.csv --low 0.5 --high 1.5 --out charts/
    python voltage_viz.py --demo            # generates synthetic data first

Expected CSV columns (names are configurable with --cols):
    patient_id, timestamp, voltage
"""
from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


def load_and_clean(path: Path, cols: tuple[str, str, str]) -> pd.DataFrame:
    pid, ts, v = cols
    df = pd.read_csv(path)
    df = df.rename(columns={pid: "patient_id", ts: "timestamp", v: "voltage"})
    df["timestamp"] = pd.to_datetime(df["timestamp"], errors="coerce")
    df["voltage"] = pd.to_numeric(df["voltage"], errors="coerce")
    before = len(df)
    df = df.dropna(subset=["patient_id", "timestamp", "voltage"])
    df = df.drop_duplicates(subset=["patient_id", "timestamp"])
    df = df.sort_values(["patient_id", "timestamp"]).reset_index(drop=True)
    print(f"Loaded {before} rows, kept {len(df)} after cleaning.")
    return df


def flag(df: pd.DataFrame, low: float, high: float) -> pd.DataFrame:
    df = df.copy()
    df["out_of_range"] = (df["voltage"] < low) | (df["voltage"] > high)
    return df


def plot_patient(df: pd.DataFrame, patient: str, low: float, high: float, out: Path) -> Path:
    d = df[df["patient_id"] == patient]
    fig, ax = plt.subplots(figsize=(11, 4), dpi=150)
    ax.axhspan(low, high, color="#2e7d32", alpha=0.08, label="Normal range")
    ax.axhline(low, color="#c62828", lw=1, ls="--")
    ax.axhline(high, color="#c62828", lw=1, ls="--")
    ax.plot(d["timestamp"], d["voltage"], color="#1f4e79", lw=1, label="Voltage")
    bad = d[d["out_of_range"]]
    ax.scatter(bad["timestamp"], bad["voltage"], color="#c62828", s=14, zorder=3,
               label=f"Out of range ({len(bad)})")
    ax.set_title(f"Patient {patient}: voltage over time")
    ax.set_ylabel("Voltage")
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%m-%d %H:%M"))
    ax.grid(alpha=0.25)
    ax.legend(loc="lower right", fontsize=8)
    fig.autofmt_xdate()
    fig.tight_layout()
    out.mkdir(parents=True, exist_ok=True)
    path = out / f"patient_{patient}.png"
    fig.savefig(path)
    fig.savefig(path.with_suffix(".svg"))
    plt.close(fig)
    return path


def summary(df: pd.DataFrame) -> pd.DataFrame:
    g = df.groupby("patient_id")
    return pd.DataFrame({
        "readings": g.size(),
        "mean_v": g["voltage"].mean().round(3),
        "min_v": g["voltage"].min().round(3),
        "max_v": g["voltage"].max().round(3),
        "out_of_range": g["out_of_range"].sum(),
        "out_of_range_pct": (g["out_of_range"].mean() * 100).round(1),
    })


def make_demo_csv(path: Path, patients: int = 4, hours: int = 12) -> None:
    rng = np.random.default_rng(7)
    rows = []
    start = pd.Timestamp("2026-12-01 08:00")
    for p in range(1, patients + 1):
        t = pd.date_range(start, periods=hours * 60, freq="min")
        base = 1.0 + 0.15 * np.sin(np.linspace(0, 6, len(t))) + rng.normal(0, 0.05, len(t))
        spikes = rng.choice(len(t), size=6, replace=False)
        base[spikes] += rng.choice([-0.7, 0.8], size=6)
        rows += [(f"P{p:02d}", ts, v) for ts, v in zip(t, base)]
    df = pd.DataFrame(rows, columns=["patient_id", "timestamp", "voltage"])
    df.loc[rng.choice(len(df), 20, replace=False), "voltage"] = np.nan  # missing values to clean
    df.to_csv(path, index=False)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("csv", nargs="?", type=Path)
    ap.add_argument("--low", type=float, default=0.5)
    ap.add_argument("--high", type=float, default=1.5)
    ap.add_argument("--out", type=Path, default=Path("charts"))
    ap.add_argument("--cols", default="patient_id,timestamp,voltage")
    ap.add_argument("--demo", action="store_true", help="generate synthetic data and run on it")
    a = ap.parse_args()
    if a.demo:
        a.csv = Path("demo_data.csv")
        make_demo_csv(a.csv)
    if not a.csv:
        ap.error("pass a CSV path or --demo")
    df = flag(load_and_clean(a.csv, tuple(a.cols.split(","))), a.low, a.high)
    for patient in df["patient_id"].unique():
        print("saved", plot_patient(df, patient, a.low, a.high, a.out))
    s = summary(df)
    s.to_csv(a.out / "summary.csv")
    print(s.to_string())


if __name__ == "__main__":
    main()
