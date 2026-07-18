"""Sensify Dashboard v2 API.

Provides aggregated/derived data for the Glass dashboard:
  /api/dashboard/summary       - current room snapshot + 5-min stats
  /api/dashboard/timeseries    - bucketed timeseries for charts
  /api/dashboard/gates/latest  - latest 9-gate engineering data (or empty)
  /api/dashboard/health        - data freshness + DB stats

All endpoints read from the existing SQLite events table populated by the
LD2410C listener. They do NOT modify the DB.
"""

import json
import logging
import os
import sqlite3
import time
from datetime import datetime, timezone, timedelta
from pathlib import Path

from fastapi import APIRouter, Query
from typing import Any

from .database import DB_PATH  # we use the configured DB path
from .config import DEFAULT_ROOM_ID

log = logging.getLogger("sensify.dashboard")
router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])


def _connect() -> sqlite3.Connection:
    """Short-lived read-only connection to the events DB."""
    db_path = Path(DB_PATH)
    if not db_path.exists():
        raise FileNotFoundError(f"DB not found: {db_path}")
    uri = f"file:{db_path}?mode=ro"
    return sqlite3.connect(uri, uri=True)


@router.get("/summary")
async def summary(room_id: str = Query("TestRoom")) -> dict[str, Any]:
    """Current room snapshot: latest event + last 5 min aggregates."""
    conn = _connect()
    try:
        cur = conn.cursor()
        # Latest event (handle missing columns gracefully)
        cur.execute(
            "SELECT ts, presence, motion, motion_energy, static_energy, distance_m, "
            "       motion_distance_m, static_distance_m, detection_distance_m, detection_resolution_cm, "
            "       n_persons, raw_subtype "
            "FROM events WHERE room_id=? ORDER BY ts DESC LIMIT 1",
            (room_id,),
        )
        row = cur.fetchone()
        if row is None:
            return {"room_id": room_id, "no_data": True, "latest": None}

        keys = ["ts", "presence", "motion", "motion_energy", "static_energy",
                "distance_m", "motion_distance_m", "static_distance_m",
                "detection_distance_m", "detection_resolution_cm",
                "n_persons", "raw_subtype"]
        latest = dict(zip(keys, row))
        # Convert SQL datetime string to epoch seconds for age calc
        latest_ts_epoch = _ts_to_epoch(latest.get("ts"))

        # 5-min aggregates: SQL ts is string, so compare with ISO string
        cutoff_dt = datetime.now(timezone.utc) - timedelta(minutes=5)
        cutoff_str = cutoff_dt.strftime("%Y-%m-%d %H:%M:%S")
        cur.execute(
            "SELECT COUNT(*) FROM events WHERE room_id=? AND ts>=?",
            (room_id, cutoff_str),
        )
        n_events_5min = cur.fetchone()[0]
        cur.execute(
            "SELECT AVG(motion_energy), MAX(motion_energy), AVG(static_energy) "
            "FROM events WHERE room_id=? AND ts>=?",
            (room_id, cutoff_str),
        )
        avg_motion, max_motion, avg_static = cur.fetchone()

        # Time since last event
        age_sec = time.time() - latest_ts_epoch if latest_ts_epoch else None

        return {
            "room_id": room_id,
            "latest": latest,
            "stats_5min": {
                "n_events": n_events_5min,
                "avg_motion_energy": round(avg_motion or 0, 1),
                "max_motion_energy": round(max_motion or 0, 1),
                "avg_static_energy": round(avg_static or 0, 1),
            },
            "data_age_sec": round(age_sec, 1) if age_sec is not None else None,
        }
    finally:
        conn.close()


@router.get("/timeseries")
async def timeseries(
    minutes: int = Query(5, ge=1, le=1440),
    room_id: str = Query("TestRoom"),
) -> dict[str, Any]:
    """Bucketed timeseries for smooth chart rendering.

    Range buckets:
      <=60 min   → 2s buckets  (≤ 1800 points)
      1-6h       → 30s buckets (≤ 720 points)
      >6h        → 5min buckets (≤ 288 points)

    Returns arrays aligned by index:
      ts                - bucket start (epoch seconds, UTC)
      intensity         - max(motion, static) 0-100, single "activity" line
      motion_energy     - avg motion energy in bucket
      static_energy     - avg static energy
      presence          - 1 if any event in bucket had presence
      distance_m        - avg distance in bucket (None if no events)
      confidence        - inverse of detection_resolution_cm, 0-100 (100 = perfect)
    """
    # Adaptive bucket size
    if minutes <= 60:
        bucket_sec = 2
    elif minutes <= 360:  # 6h
        bucket_sec = 30
    else:
        bucket_sec = 300  # 5min

    conn = _connect()
    try:
        cur = conn.cursor()
        cutoff_dt = datetime.now(timezone.utc) - timedelta(minutes=minutes)
        cutoff_str = cutoff_dt.strftime("%Y-%m-%d %H:%M:%S")
        cur.execute(
            "SELECT (strftime('%s', ts)/?)*? AS bucket, "
            "       AVG(motion_energy) AS avg_me, "
            "       MAX(motion_energy) AS max_me, "
            "       AVG(static_energy) AS avg_se, "
            "       MAX(static_energy) AS max_se, "
            "       MAX(presence) AS presence, "
            "       AVG(distance_m) AS avg_dist, "
            "       AVG(detection_resolution_cm) AS avg_res, "
            "       AVG(detection_distance_m) AS avg_det_dist "
            "FROM events "
            "WHERE room_id=? AND ts>=? "
            "GROUP BY bucket ORDER BY bucket ASC",
            (bucket_sec, bucket_sec, room_id, cutoff_str),
        )
        rows = cur.fetchall()
        intensity = []
        confidence = []
        for r in rows:
            avg_me = r[1] or 0
            max_me = r[2] or 0
            avg_se = r[3] or 0
            max_se = r[4] or 0
            presence = r[5] or 0
            # Intensity = max of any energy signal
            intensity.append(round(max(max_me, max_se, avg_se), 1))
            # Confidence: 100 if no resolution data, else clamp(0, 100, 100 - resolution_cm)
            avg_res = r[7]
            if avg_res is None or avg_res == 0:
                confidence.append(0)  # no target = no confidence
            else:
                # smooth 0..100: 0cm = 100%, 100cm = 0%
                confidence.append(max(0, min(100, round(100 - avg_res))))
        return {
            "room_id": room_id,
            "minutes": minutes,
            "bucket_sec": bucket_sec,
            "n_buckets": len(rows),
            "ts": [r[0] for r in rows],
            "intensity": intensity,
            "confidence": confidence,
            "motion_energy": [round(r[1] or 0, 1) for r in rows],
            "motion_energy_max": [round(r[2] or 0, 1) for r in rows],
            "static_energy": [round(r[3] or 0, 1) for r in rows],
            "static_energy_max": [round(r[4] or 0, 1) for r in rows],
            "presence": [int(r[5] or 0) for r in rows],
            "distance_m": [round(r[8] or 0, 2) for r in rows],
        }
    finally:
        conn.close()


@router.get("/gates/latest")
async def gates_latest(room_id: str = Query("TestRoom")) -> dict[str, Any]:
    """Latest 9-gate engineering data.

    Each LD2410C has 9 motion + 9 static gates representing 75cm zones:
      gate 0:  0.00 - 0.75 m
      gate 1:  0.75 - 1.50 m
      gate 2:  1.50 - 2.25 m
      gate 3:  2.25 - 3.00 m
      gate 4:  3.00 - 3.75 m
      gate 5:  3.75 - 4.50 m
      gate 6:  4.50 - 5.25 m
      gate 7:  5.25 - 6.00 m
      gate 8:  6.00+ m
    """
    conn = _connect()
    try:
        cur = conn.cursor()
        cur.execute(
            "SELECT ts, gates_motion, gates_static, presence, motion_energy, static_energy FROM events "
            "WHERE room_id=? AND gates_motion IS NOT NULL "
            "ORDER BY ts DESC LIMIT 1",
            (room_id,),
        )
        row = cur.fetchone()
        if row is None:
            return {
                "room_id": room_id,
                "enabled": False,
                "message": "9-gate engineering mode not yet enabled on ESP32",
                "gates_motion": [0] * 9,
                "gates_static": [0] * 9,
                "presence": 0,
                "motion_energy": 0,
                "static_energy": 0,
                "gate_ranges_m": [
                    [0.0, 0.75], [0.75, 1.5], [1.5, 2.25], [2.25, 3.0],
                    [3.0, 3.75], [3.75, 4.5], [4.5, 5.25], [5.25, 6.0],
                    [6.0, 9.0],
                ],
            }
        try:
            gm = json.loads(row[1]) if isinstance(row[1], str) else (row[1] or [0] * 9)
        except Exception:
            gm = [0] * 9
        try:
            gs = json.loads(row[2]) if isinstance(row[2], str) else (row[2] or [0] * 9)
        except Exception:
            gs = [0] * 9
        return {
            "room_id": room_id,
            "enabled": True,
            "ts": row[0],
            "gates_motion": gm,
            "gates_static": gs,
            "presence": int(row[3] or 0),
            "motion_energy": float(row[4] or 0),
            "static_energy": float(row[5] or 0),
            "gate_ranges_m": [
                [0.0, 0.75], [0.75, 1.5], [1.5, 2.25], [2.25, 3.0],
                [3.0, 3.75], [3.75, 4.5], [4.5, 5.25], [5.25, 6.0],
                [6.0, 9.0],
            ],
        }
    finally:
        conn.close()


def _ts_to_epoch(ts) -> float | None:
    """Convert a SQL ts (datetime, str, or epoch) to epoch seconds (UTC).

    SQLite stores datetimes as strings; we parse common formats.
    All naive datetimes are assumed to be UTC (Sensify stores them as UTC).
    """
    if ts is None:
        return None
    if isinstance(ts, (int, float)):
        return float(ts)
    if isinstance(ts, str):
        s = ts.replace("Z", "+00:00")
        for fmt in (
            "%Y-%m-%dT%H:%M:%S.%f%z",
            "%Y-%m-%dT%H:%M:%S%z",
            "%Y-%m-%dT%H:%M:%S.%f",
            "%Y-%m-%dT%H:%M:%S",
            "%Y-%m-%d %H:%M:%S.%f",
            "%Y-%m-%d %H:%M:%S",
        ):
            try:
                dt = datetime.strptime(s, fmt)
                # If naive, assume UTC (Sensify stores UTC explicitly)
                if dt.tzinfo is None:
                    dt = dt.replace(tzinfo=timezone.utc)
                return dt.timestamp()
            except ValueError:
                continue
    return None


@router.get("/health")
async def health() -> dict[str, Any]:
    """Dashboard health check + data freshness."""
    conn = _connect()
    try:
        cur = conn.cursor()
        cur.execute("SELECT COUNT(*), MAX(ts) FROM events")
        n_total, last_ts = cur.fetchone()
        cur.execute(
            "SELECT COUNT(*) FROM events WHERE ts>=?",
            ((datetime.now(timezone.utc) - timedelta(minutes=1)).strftime("%Y-%m-%d %H:%M:%S"),),
        )
        n_last_min = cur.fetchone()[0]
        cur.execute("SELECT COUNT(DISTINCT room_id) FROM events")
        n_rooms = cur.fetchone()[0]
        cur.execute("SELECT MIN(ts), MAX(ts) FROM events")
        first_ts, latest_ts = cur.fetchone()
        last_epoch = _ts_to_epoch(latest_ts)
        return {
            "n_events_total": n_total,
            "n_events_last_min": n_last_min,
            "n_rooms": n_rooms,
            "first_event_ts": first_ts,
            "latest_event_ts": latest_ts,
            "data_age_sec": round(time.time() - last_epoch, 1) if last_epoch else None,
            "db_size_bytes": os.path.getsize(DB_PATH),
        }
    finally:
        conn.close()
