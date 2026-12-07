#!/usr/bin/env python3
"""
SimGenPipePreparation/parametric_scenarios.py

Parametric traffic scenario generator for accidents and traffic rule violations.
Supports 9 scenario archetypes across 4 groups, each with 3 outcome modes:
  - safe: compliant driving, no rule violation, no collision
  - violation_no_crash: traffic rule broken (near-miss or pure rule violation), no collision
  - violation_crash: traffic rule broken resulting in a physical collision + 5-frame freeze

All scenarios produce real A.U.T.O. OWL ABoxes (.owl), temporal manifests (.kbs),
augmented spatial relations (GeoSPARQL + physics), and ground-truth metadata (metadata.json).
"""

from __future__ import annotations

import json
import math
import os
import sys
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Callable, Dict, List, Optional, Tuple

import numpy as np
from shapely import affinity, geometry

# Self-healing Python environment bootstrap:
# Switch to Anaconda Python automatically if current Python lacks pyauto.
try:
    import pyauto
    from pyauto import auto
except ImportError:
    conda_py = "/opt/anaconda3/bin/python3"
    if os.path.exists(conda_py) and sys.executable != conda_py:
        os.execv(conda_py, [conda_py] + sys.argv)
    else:
        raise

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from pyauto.models.scenario import Scenario
from pyauto.models.scene import Scene
from pyauto.models.scenery import Scenery


# =====================================================================
# 1. Registry of the 9 Parametric Scenario Archetypes
# =====================================================================

OUTCOME_MODES = ("safe", "violation_no_crash", "violation_crash")
BG_TRAFFIC_LEVELS = ("none", "low", "medium")

ARCHETYPE_SPECS: Dict[str, Dict[str, object]] = {
    "priority_right": {
        "group": "1_right_of_way",
        "standard_designation": "DE-StVO §8: Priority to the Right",
        "intersection_type": "x-crossing",
        "num_roads": 4,
        "collision_type": "right_of_way_angle",
        "traffic_light_state": "broken_light",
        "violated_rules": ["05_priority_to_right"],
        "description": "Uncontrolled 4-way crossing (broken lights): car fails to yield to vehicle from the right.",
    },
    "ltap": {
        "group": "1_right_of_way",
        "standard_designation": "NHTSA: TYP-32 Left Turn Across Path",
        "intersection_type": "x-crossing",
        "num_roads": 4,
        "collision_type": "ltap_oncoming",
        "traffic_light_state": "green_permissive",
        "violated_rules": ["06_left_turn_across_path"],
        "description": "4-way crossing on permissive green: left-turning car cuts across oncoming straight vehicle.",
    },
    "pedestrian_crosswalk": {
        "group": "2_vru",
        "standard_designation": "EURO-NCAP: CPNA Crosswalk",
        "intersection_type": "straight_urban_crosswalk",
        "num_roads": 1,
        "collision_type": "car_pedestrian_crosswalk",
        "traffic_light_state": "none",
        "violated_rules": ["07_crosswalk_no_yield"],
        "description": "Urban road with zebra crosswalk: car fails to yield to crossing pedestrian.",
    },
    "cyclist_turning": {
        "group": "2_vru",
        "standard_designation": "EURO-NCAP: CBNA Right-Turn Bike Lane",
        "intersection_type": "t-crossing_bike_lane",
        "num_roads": 3,
        "collision_type": "right_hook_cyclist",
        "traffic_light_state": "none",
        "violated_rules": ["08_turning_across_bike_lane"],
        "description": "T-crossing with bike lane: right-turning car cuts across straight-riding cyclist.",
    },
    "cyclist_crosswalk": {
        "group": "2_vru",
        "standard_designation": "TOBM: Cyclist vs Pedestrian Crosswalk",
        "intersection_type": "t-crossing_bike_lane",
        "num_roads": 3,
        "collision_type": "cyclist_pedestrian_crosswalk",
        "traffic_light_state": "none",
        "violated_rules": ["07_crosswalk_no_yield"],
        "description": "T-crossing with zebra crosswalk: cyclist rides across crosswalk without yielding to pedestrian.",
    },
    "red_light": {
        "group": "3_signals_signs",
        "standard_designation": "DE-StVO §37: Red Light Violation",
        "intersection_type": "x-crossing_signalized",
        "num_roads": 4,
        "collision_type": "red_light_tbone",
        "traffic_light_state": "red_vs_green",
        "violated_rules": ["09_red_light_violation"],
        "description": "Signalized 4-way crossing: car crosses wait line and enters crossing during red light.",
    },
    "no_turn_signal": {
        "group": "3_signals_signs",
        "standard_designation": "TOBM: Q04 Unsignaled Lane Change",
        "intersection_type": "multi_lane_road",
        "num_roads": 1,
        "collision_type": "lane_change_sideswipe",
        "traffic_light_state": "none",
        "violated_rules": ["04_lane_change_no_signal"],
        "description": "2-lane same-direction road: car changes to left lane without activating left turn signal.",
    },
    "overtaking_oncoming": {
        "group": "4_lane_following",
        "standard_designation": "NHTSA: TYP-01 Wrong-Way Overtaking",
        "intersection_type": "2lane_road_parked_obstacle",
        "num_roads": 1,
        "collision_type": "head_on_overtaking",
        "traffic_light_state": "none",
        "violated_rules": ["10_wrong_way_overtaking"],
        "description": "2-lane undivided road with parked vehicle: car overtakes into oncoming traffic lane.",
    },
    "rear_end_braking": {
        "group": "4_lane_following",
        "standard_designation": "EURO-NCAP: CCRb Braking Rear-End",
        "intersection_type": "straight_2lane_road",
        "num_roads": 1,
        "collision_type": "rear_end_braking",
        "traffic_light_state": "none",
        "violated_rules": ["11_unsafe_following_rear_end"],
        "description": "Straight 2-lane road: front car brakes (brake lights on) while tailgating car follows too closely.",
    },
}


# =====================================================================
# 2. Smooth 2D Path & Arc-Length Trajectory Controller
# =====================================================================

class Path2D:
    """
    Represents a smooth 2D path parameterized by arc-length `s` (in meters).
    Supports linear extrapolation before the start and after the end so
    start positions can be computed backward for any actor speed.
    """

    def __init__(self, points: List[Tuple[float, float]]):
        if len(points) < 2:
            raise ValueError("Path2D needs at least 2 points.")
        pts = np.asarray(points, dtype=float)
        diffs = np.diff(pts, axis=0)
        seg_lens = np.hypot(diffs[:, 0], diffs[:, 1])
        # Remove duplicate consecutive points
        keep = [0]
        for idx, length in enumerate(seg_lens):
            if length > 1e-6:
                keep.append(idx + 1)
        self.pts = pts[keep]
        diffs = np.diff(self.pts, axis=0)
        self.seg_lens = np.hypot(diffs[:, 0], diffs[:, 1])
        self.cum_s = np.concatenate([[0.0], np.cumsum(self.seg_lens)])
        self.total_length = float(self.cum_s[-1])

    @staticmethod
    def straight(p0: Tuple[float, float], p1: Tuple[float, float]) -> "Path2D":
        return Path2D([p0, p1])

    @staticmethod
    def quadratic_turn(
        p_start: Tuple[float, float],
        p_entry: Tuple[float, float],
        p_ctrl: Tuple[float, float],
        p_exit: Tuple[float, float],
        p_end: Tuple[float, float],
        num_curve_pts: int = 40,
    ) -> "Path2D":
        """Builds a straight approach + smooth quadratic Bezier turn + straight exit."""
        pts: List[Tuple[float, float]] = [p_start, p_entry]
        for k in range(1, num_curve_pts):
            u = k / float(num_curve_pts)
            x = (1 - u) ** 2 * p_entry[0] + 2 * (1 - u) * u * p_ctrl[0] + u ** 2 * p_exit[0]
            y = (1 - u) ** 2 * p_entry[1] + 2 * (1 - u) * u * p_ctrl[1] + u ** 2 * p_exit[1]
            pts.append((x, y))
        pts.append(p_exit)
        pts.append(p_end)
        return Path2D(pts)

    @staticmethod
    def lane_change(
        x_start: float,
        x_lc_start: float,
        x_lc_end: float,
        x_end: float,
        y_from: float,
        y_to: float,
        num_curve_pts: int = 40,
    ) -> "Path2D":
        """Builds a smooth cubic S-curve lane change between y_from and y_to."""
        pts: List[Tuple[float, float]] = [(x_start, y_from), (x_lc_start, y_from)]
        for k in range(1, num_curve_pts):
            u = k / float(num_curve_pts)
            blend = 3 * u ** 2 - 2 * u ** 3
            x = x_lc_start + u * (x_lc_end - x_lc_start)
            y = y_from + blend * (y_to - y_from)
            pts.append((x, y))
        pts.append((x_lc_end, y_to))
        pts.append((x_end, y_to))
        return Path2D(pts)

    @staticmethod
    def overtake_swerve(
        x_start: float,
        x_pull_start: float,
        x_pull_end: float,
        x_return_start: float,
        x_return_end: float,
        x_end: float,
        y_base: float,
        y_pass: float,
    ) -> "Path2D":
        """Builds a pull-out, pass, and return path around an obstacle."""
        pts: List[Tuple[float, float]] = [(x_start, y_base), (x_pull_start, y_base)]
        for k in range(1, 30):
            u = k / 30.0
            blend = 3 * u ** 2 - 2 * u ** 3
            pts.append((x_pull_start + u * (x_pull_end - x_pull_start), y_base + blend * (y_pass - y_base)))
        pts.append((x_pull_end, y_pass))
        pts.append((x_return_start, y_pass))
        for k in range(1, 30):
            u = k / 30.0
            blend = 3 * u ** 2 - 2 * u ** 3
            pts.append((x_return_start + u * (x_return_end - x_return_start), y_pass + blend * (y_base - y_pass)))
        pts.append((x_return_end, y_base))
        pts.append((x_end, y_base))
        return Path2D(pts)

    def project_s(self, target_xy: Tuple[float, float]) -> float:
        """Finds the arc-length s closest to target_xy along the polyline."""
        line = geometry.LineString(self.pts)
        return float(line.project(geometry.Point(target_xy)))

    def pose_at(self, s: float) -> Tuple[float, float, float]:
        """Returns (x, y, yaw_deg) at arc-length s (extrapolating smoothly at ends)."""
        if s <= 0.0:
            dx = self.pts[1, 0] - self.pts[0, 0]
            dy = self.pts[1, 1] - self.pts[0, 1]
            norm = math.hypot(dx, dy)
            ux, uy = dx / norm, dy / norm
            yaw = math.degrees(math.atan2(uy, ux)) % 360.0
            return float(self.pts[0, 0] + s * ux), float(self.pts[0, 1] + s * uy), yaw

        if s >= self.total_length:
            extra = s - self.total_length
            dx = self.pts[-1, 0] - self.pts[-2, 0]
            dy = self.pts[-1, 1] - self.pts[-2, 1]
            norm = math.hypot(dx, dy)
            ux, uy = dx / norm, dy / norm
            yaw = math.degrees(math.atan2(uy, ux)) % 360.0
            return float(self.pts[-1, 0] + extra * ux), float(self.pts[-1, 1] + extra * uy), yaw

        idx = int(np.searchsorted(self.cum_s, s, side="right")) - 1
        idx = max(0, min(idx, len(self.seg_lens) - 1))
        local_s = s - self.cum_s[idx]
        ratio = local_s / max(1e-9, self.seg_lens[idx])
        x = self.pts[idx, 0] + ratio * (self.pts[idx + 1, 0] - self.pts[idx, 0])
        y = self.pts[idx, 1] + ratio * (self.pts[idx + 1, 1] - self.pts[idx, 1])
        dx = self.pts[idx + 1, 0] - self.pts[idx, 0]
        dy = self.pts[idx + 1, 1] - self.pts[idx, 1]
        yaw = math.degrees(math.atan2(dy, dx)) % 360.0
        return float(x), float(y), yaw


def build_s_schedule_anchored(
    timestamps: np.ndarray,
    speed_fn: Callable[[float], float],
    t_anchor: float,
    s_anchor: float,
) -> Tuple[np.ndarray, np.ndarray]:
    """
    Integrates `speed_fn(t)` over `timestamps` and shifts the curve so `s(t_anchor) == s_anchor`.
    This computes the exact start position backward from the conflict point for any speed profile.
    """
    speeds = np.array([max(0.0, float(speed_fn(float(t)))) for t in timestamps], dtype=float)
    s_raw = np.zeros_like(timestamps, dtype=float)
    for i in range(1, len(timestamps)):
        dt = timestamps[i] - timestamps[i - 1]
        s_raw[i] = s_raw[i - 1] + 0.5 * (speeds[i - 1] + speeds[i]) * dt

    s_at_anchor = float(np.interp(t_anchor, timestamps, s_raw))
    s_vals = s_raw + (s_anchor - s_at_anchor)
    return s_vals, speeds


def build_stop_and_go_schedule(
    timestamps: np.ndarray,
    v_cruise: float,
    s_start: float,
    s_stop: float,
    t_resume: Optional[float] = None,
    v_resume: float = 6.5,
) -> Tuple[np.ndarray, np.ndarray, List[bool]]:
    """
    Smoothly cruises from `s_start`, brakes to a full stop right at `s_stop`,
    waits until `t_resume` (if given), and then smoothly accelerates again.
    Also returns a boolean brake-light schedule per frame.
    """
    s_vals = np.zeros_like(timestamps, dtype=float)
    speeds = np.zeros_like(timestamps, dtype=float)
    brakes: List[bool] = [False] * len(timestamps)

    s_curr = s_start
    v_curr = v_cruise
    stopped = False

    for i, t in enumerate(timestamps):
        if i > 0:
            dt = float(timestamps[i] - timestamps[i - 1])
            if not stopped:
                rem = s_stop - s_curr
                if rem <= 0.04:
                    s_curr = s_stop
                    v_curr = 0.0
                    stopped = True
                    brakes[i] = True
                elif rem < 12.0:
                    # Smooth deceleration v^2 = 2 * a * rem toward s_stop
                    v_target = min(v_cruise, math.sqrt(max(0.0, 2.0 * (v_cruise ** 2 / 24.0) * rem)))
                    if v_target < v_curr - 0.05:
                        brakes[i] = True
                    v_curr = v_target
                    s_curr = min(s_stop, s_curr + v_curr * dt)
                    if s_stop - s_curr <= 0.04:
                        s_curr = s_stop
                        v_curr = 0.0
                        stopped = True
                else:
                    s_curr += v_curr * dt
            else:
                if t_resume is not None and t >= t_resume:
                    v_curr = min(v_resume, v_curr + 4.5 * dt)
                    s_curr += v_curr * dt
                    brakes[i] = False
                else:
                    v_curr = 0.0
                    s_curr = s_stop
                    brakes[i] = True

        s_vals[i] = s_curr
        speeds[i] = v_curr

    return s_vals, speeds, brakes


# =====================================================================
# 3. Actor Specification & Per-Frame Instantiation
# =====================================================================

@dataclass
class ActorTrack:
    """Complete per-frame trajectory and signal schedule for one dynamic participant."""
    name: str
    kind: str  # "car" | "bicycle" | "pedestrian"
    length: float
    width: float
    height: float
    xs: np.ndarray
    ys: np.ndarray
    yaws: np.ndarray
    speeds: np.ndarray
    left_signal: List[bool] = field(default_factory=list)
    right_signal: List[bool] = field(default_factory=list)
    brake_light: List[bool] = field(default_factory=list)
    role: str = "background"  # "violator" | "victim" | "partner" | "background"


def make_track_from_path(
    name: str,
    kind: str,
    path: Path2D,
    s_vals: np.ndarray,
    speeds: np.ndarray,
    role: str = "background",
    left_signal_fn: Optional[Callable[[int, float], bool]] = None,
    right_signal_fn: Optional[Callable[[int, float], bool]] = None,
    brake_fn: Optional[Callable[[int, float], bool]] = None,
    dt: float = 0.1,
) -> ActorTrack:
    """Samples (x, y, yaw) and vehicle light flags at every frame from Path2D + s(t)."""
    dims = {
        "car": (4.4, 1.8, 1.5),
        "bicycle": (1.8, 0.6, 1.7),
        "pedestrian": (0.65, 0.55, 1.75),
    }[kind]

    n = len(s_vals)
    xs = np.zeros(n, dtype=float)
    ys = np.zeros(n, dtype=float)
    yaws = np.zeros(n, dtype=float)
    left_sig: List[bool] = []
    right_sig: List[bool] = []
    brakes: List[bool] = []

    for i in range(n):
        t = round(i * dt, 3)
        x, y, yaw = path.pose_at(float(s_vals[i]))
        xs[i], ys[i], yaws[i] = x, y, yaw
        left_sig.append(bool(left_signal_fn(i, t)) if left_signal_fn else False)
        right_sig.append(bool(right_signal_fn(i, t)) if right_signal_fn else False)
        if brake_fn is not None:
            brakes.append(bool(brake_fn(i, t)))
        else:
            # Auto brake light on cars when decelerating noticeably
            accel = (speeds[i] - speeds[i - 1]) / dt if i > 0 else 0.0
            brakes.append(kind == "car" and accel < -0.8)

    return ActorTrack(
        name=name,
        kind=kind,
        length=dims[0],
        width=dims[1],
        height=dims[2],
        xs=xs,
        ys=ys,
        yaws=yaws,
        speeds=speeds,
        left_signal=left_sig,
        right_signal=right_sig,
        brake_light=brakes,
        role=role,
    )


def _track_polygon_at(track: ActorTrack, idx: int) -> geometry.Polygon:
    """Computes the Shapely footprint of an actor at frame `idx`."""
    x, y, yaw = float(track.xs[idx]), float(track.ys[idx]), float(track.yaws[idx])
    L, W = track.length, track.width
    rect = geometry.Polygon([
        (x - L / 2, y - W / 2),
        (x + L / 2, y - W / 2),
        (x + L / 2, y + W / 2),
        (x - L / 2, y + W / 2),
    ])
    if yaw != 0.0:
        rect = affinity.rotate(rect, yaw, origin="centroid")
    return rect


def apply_post_impact_freeze(
    tracks: List[ActorTrack],
    freeze_frames: int = 5,
) -> Tuple[Optional[int], int]:
    """
    Detects the first collision frame between any pair of dynamic tracks.
    If a collision occurs at `f_acc`, freezes the collided actors (`speed = 0`,
    constant x/y/yaw, brake lights on for cars) for `freeze_frames` frames and
    truncates all tracks at `f_acc + freeze_frames + 1` frames.
    Returns `(accident_frame, final_num_frames)`.
    """
    if not tracks:
        return None, 0

    n_frames = len(tracks[0].xs)
    collided_names: set[str] = set()
    accident_frame: Optional[int] = None

    for f in range(n_frames):
        polys = [(tr, _track_polygon_at(tr, f)) for tr in tracks]
        for i in range(len(polys)):
            for j in range(i + 1, len(polys)):
                if polys[i][1].intersects(polys[j][1]):
                    accident_frame = f
                    collided_names.add(polys[i][0].name)
                    collided_names.add(polys[j][0].name)
        if accident_frame is not None:
            break

    if accident_frame is None:
        return None, n_frames

    end_len = min(n_frames, accident_frame + freeze_frames + 1)
    for tr in tracks:
        if tr.name in collided_names:
            for k in range(accident_frame, end_len):
                tr.xs[k] = tr.xs[accident_frame]
                tr.ys[k] = tr.ys[accident_frame]
                tr.yaws[k] = tr.yaws[accident_frame]
                tr.speeds[k] = 0.0
                if tr.kind == "car" and k < len(tr.brake_light):
                    tr.brake_light[k] = True

        tr.xs = tr.xs[:end_len]
        tr.ys = tr.ys[:end_len]
        tr.yaws = tr.yaws[:end_len]
        tr.speeds = tr.speeds[:end_len]
        tr.left_signal = tr.left_signal[:end_len]
        tr.right_signal = tr.right_signal[:end_len]
        tr.brake_light = tr.brake_light[:end_len]

    return accident_frame, end_len


# =====================================================================
# 4. Scenery Builders (A.U.T.O. Static Road Networks)
# =====================================================================

def build_xcrossing_scenery(light_mode: str = "broken") -> Tuple[Scenery, Dict[str, str]]:
    """
    Builds a 4-way urban X-crossing:
      - Central Crossing `crossing_center` spanning [-3.5, +3.5] x [-3.5, +3.5]
      - 4 approaches (West, East, South, North), each with inbound + outbound Driveable_Lane,
        Walkways, and Wait_Lines at the crossing boundary
      - Either `Broken_Light_Sign` (uncontrolled) or `Vehicle_Traffic_Light` poles on corners
    Returns `(scenery, dynamic_tl_signals)` where `dynamic_tl_signals` maps `tl_name -> "Red_Light" | "Green_Light"`.
    """
    scenery = Scenery()
    l1_core = scenery.ontology(auto.Ontology.L1_Core)
    l1_de = scenery.ontology(auto.Ontology.L1_DE)

    crossing = l1_de.Crossing("crossing_center")
    crossing.set_geometry(0.0, 0.0, 7.0, 7.0)

    road_we = l1_de.Urban_Road("road_west_east")
    road_we.set_geometry(0.0, 0.0, 84.0, 7.0)
    road_sn = l1_de.Urban_Road("road_south_north")
    road_sn.set_geometry(0.0, 0.0, 84.0, 7.0, rotate=90)

    # West arm [-42.0, -3.5]
    lane_w_in = l1_core.Driveable_Lane("lane_w_in")
    lane_w_in.set_geometry(-22.75, -1.75, 38.5, 3.5)
    lane_w_out = l1_core.Driveable_Lane("lane_w_out")
    lane_w_out.set_geometry(-22.75, 1.75, 38.5, 3.5)
    lane_w_out.is_lane_left_of = [lane_w_in]

    # East arm [+3.5, +42.0]
    lane_e_out = l1_core.Driveable_Lane("lane_e_out")
    lane_e_out.set_geometry(22.75, -1.75, 38.5, 3.5)
    lane_e_in = l1_core.Driveable_Lane("lane_e_in")
    lane_e_in.set_geometry(22.75, 1.75, 38.5, 3.5)

    # South arm [-42.0, -3.5]
    lane_s_in = l1_core.Driveable_Lane("lane_s_in")
    lane_s_in.set_geometry(1.75, -22.75, 38.5, 3.5, rotate=90)
    lane_s_out = l1_core.Driveable_Lane("lane_s_out")
    lane_s_out.set_geometry(-1.75, -22.75, 38.5, 3.5, rotate=90)

    # North arm [+3.5, +42.0]
    lane_n_out = l1_core.Driveable_Lane("lane_n_out")
    lane_n_out.set_geometry(1.75, 22.75, 38.5, 3.5, rotate=90)
    lane_n_in = l1_core.Driveable_Lane("lane_n_in")
    lane_n_in.set_geometry(-1.75, 22.75, 38.5, 3.5, rotate=90)

    # Outer walkways on all 4 corners
    for wk_name, wx, wy, wl, ww, wrot in [
        ("walkway_ws", -23.75, -4.5, 36.5, 2.0, 0),
        ("walkway_wn", -23.75, 4.5, 36.5, 2.0, 0),
        ("walkway_es", 23.75, -4.5, 36.5, 2.0, 0),
        ("walkway_en", 23.75, 4.5, 36.5, 2.0, 0),
        ("walkway_se", 4.5, -23.75, 36.5, 2.0, 90),
        ("walkway_sw", -4.5, -23.75, 36.5, 2.0, 90),
        ("walkway_ne", 4.5, 23.75, 36.5, 2.0, 90),
        ("walkway_nw", -4.5, 23.75, 36.5, 2.0, 90),
    ]:
        wk = l1_de.Walkway(wk_name)
        wk.set_geometry(wx, wy, wl, ww, rotate=wrot)

    # Wait lines at crossing entrances
    wl_west = l1_de.Wait_Line("wl_west")
    wl_west.set_geometry(-4.0, -1.75, 3.2, 0.45, rotate=90)
    wl_east = l1_de.Wait_Line("wl_east")
    wl_east.set_geometry(4.0, 1.75, 3.2, 0.45, rotate=90)
    wl_south = l1_de.Wait_Line("wl_south")
    wl_south.set_geometry(1.75, -4.0, 3.2, 0.45, rotate=0)
    wl_north = l1_de.Wait_Line("wl_north")
    wl_north.set_geometry(-1.75, 4.0, 3.2, 0.45, rotate=0)

    dynamic_tl_signals: Dict[str, str] = {}
    if light_mode == "broken":
        bls_w = l1_de.Vehicle_Traffic_Light("broken_light_west")
        bls_w.is_a.append(l1_de.Broken_Light_Sign)
        bls_w.set_geometry(-4.7, -4.7, 0.9, 0.9)
        bls_s = l1_de.Vehicle_Traffic_Light("broken_light_south")
        bls_s.is_a.append(l1_de.Broken_Light_Sign)
        bls_s.set_geometry(4.7, -4.7, 0.9, 0.9)
        lane_w_in.is_signed_by = [bls_w]
        lane_s_in.is_signed_by = [bls_s]
    else:
        tl_w = l1_de.Vehicle_Traffic_Light("tl_west")
        tl_w.set_geometry(-4.7, -4.7, 0.9, 0.9)
        tl_e = l1_de.Vehicle_Traffic_Light("tl_east")
        tl_e.set_geometry(4.7, 4.7, 0.9, 0.9)
        tl_s = l1_de.Vehicle_Traffic_Light("tl_south")
        tl_s.set_geometry(4.7, -4.7, 0.9, 0.9)
        tl_n = l1_de.Vehicle_Traffic_Light("tl_north")
        tl_n.set_geometry(-4.7, 4.7, 0.9, 0.9)

        lane_w_in.is_signed_by = [tl_w]
        lane_e_in.is_signed_by = [tl_e]
        lane_s_in.is_signed_by = [tl_s]
        lane_n_in.is_signed_by = [tl_n]

        if light_mode == "we_red_ns_green":
            dynamic_tl_signals = {
                "tl_west": "Red_Light",
                "tl_east": "Red_Light",
                "tl_south": "Green_Light",
                "tl_north": "Green_Light",
            }
        elif light_mode == "we_green_ns_red":
            dynamic_tl_signals = {
                "tl_west": "Green_Light",
                "tl_east": "Green_Light",
                "tl_south": "Red_Light",
                "tl_north": "Red_Light",
            }

    return scenery, dynamic_tl_signals


def build_crosswalk_road_scenery() -> Tuple[Scenery, Dict[str, str]]:
    """Builds a straight 2-lane urban road with a central zebra Pedestrian_Crossing."""
    scenery = Scenery()
    l1_core = scenery.ontology(auto.Ontology.L1_Core)
    l1_de = scenery.ontology(auto.Ontology.L1_DE)

    road = l1_de.Urban_Road("urban_road_main")
    road.set_geometry(0.0, 0.0, 88.0, 7.0)

    lane_eb = l1_core.Driveable_Lane("lane_eb")
    lane_eb.set_geometry(0.0, -1.75, 88.0, 3.5)
    lane_wb = l1_core.Driveable_Lane("lane_wb")
    lane_wb.set_geometry(0.0, 1.75, 88.0, 3.5)
    lane_wb.is_lane_left_of = [lane_eb]

    wk_s = l1_de.Walkway("walkway_south")
    wk_s.set_geometry(0.0, -4.6, 88.0, 2.2)
    wk_n = l1_de.Walkway("walkway_north")
    wk_n.set_geometry(0.0, 4.6, 88.0, 2.2)

    cw = l1_de.Pedestrian_Crossing("crosswalk_main")
    cw.set_geometry(0.0, 0.0, 7.0, 4.0, rotate=90)

    wl = l1_de.Wait_Line("wl_crosswalk_eb")
    wl.set_geometry(-2.8, -1.75, 3.2, 0.4, rotate=90)

    return scenery, {}


def build_tcrossing_bike_scenery() -> Tuple[Scenery, Dict[str, str]]:
    """
    Builds an urban 3-way T-crossing with an Eastbound `Bikeway_Lane` (`y in [-5.3, -3.5]`)
    and a zebra `Pedestrian_Crossing` (`x in [+6.0, +9.6], y in [-5.3, +3.5]`).
    """
    scenery = Scenery()
    l1_core = scenery.ontology(auto.Ontology.L1_Core)
    l1_de = scenery.ontology(auto.Ontology.L1_DE)

    road_main = l1_de.Urban_Road("road_main_ew")
    road_main.set_geometry(0.0, -0.9, 84.0, 8.8)

    lane_wb = l1_core.Driveable_Lane("lane_wb")
    lane_wb.set_geometry(0.0, 1.75, 84.0, 3.5)
    lane_eb = l1_core.Driveable_Lane("lane_eb")
    lane_eb.set_geometry(0.0, -1.75, 84.0, 3.5)
    lane_wb.is_lane_left_of = [lane_eb]

    bikeway = l1_de.Bikeway_Lane("bikeway_eb")
    bikeway.set_geometry(0.0, -4.4, 84.0, 1.8)
    bikeway.is_lane_right_of = [lane_eb]

    crossing = l1_de.Crossing("t_crossing_center")
    crossing.set_geometry(0.0, -0.9, 8.8, 7.0, rotate=90)

    road_stem = l1_de.Urban_Road("road_stem_south")
    road_stem.set_geometry(0.0, -21.65, 32.7, 7.0, rotate=90)
    lane_s_out = l1_core.Driveable_Lane("lane_s_out")
    lane_s_out.set_geometry(-1.75, -21.65, 32.7, 3.5, rotate=90)
    lane_s_in = l1_core.Driveable_Lane("lane_s_in")
    lane_s_in.set_geometry(1.75, -21.65, 32.7, 3.5, rotate=90)

    wk_n = l1_de.Walkway("walkway_north")
    wk_n.set_geometry(0.0, 4.6, 84.0, 2.2)
    wk_sw = l1_de.Walkway("walkway_sw")
    wk_sw.set_geometry(-22.75, -6.4, 38.5, 2.2)
    wk_se = l1_de.Walkway("walkway_se")
    wk_se.set_geometry(22.75, -6.4, 38.5, 2.2)

    cw = l1_de.Pedestrian_Crossing("crosswalk_t_east")
    cw.set_geometry(7.8, -0.9, 8.8, 3.6, rotate=90)

    return scenery, {}


def build_twolane_road_scenery(
    same_direction: bool = False,
    with_parked_car: bool = False,
) -> Tuple[Scenery, Dict[str, str]]:
    """
    Builds a straight 2-lane road (`x in [-50, +50]`):
      - `same_direction=True`: `lane_right` (y=-1.75) and `lane_left` (y=+1.75) both Eastbound
      - `same_direction=False`: `lane_eb` (y=-1.75) and oncoming `lane_wb` (y=+1.75)
      - `with_parked_car=True`: places static `Parking_Vehicle` `parked_car_1` at `(-2.0, -2.05)`
    """
    scenery = Scenery()
    l1_core = scenery.ontology(auto.Ontology.L1_Core)
    l1_de = scenery.ontology(auto.Ontology.L1_DE)
    l4_de = scenery.ontology(auto.Ontology.L4_DE)

    road = l1_de.Urban_Road("road_two_lane")
    road.set_geometry(0.0, 0.0, 100.0, 7.0)

    if same_direction:
        lane_r = l1_core.Driveable_Lane("lane_right")
        lane_r.set_geometry(0.0, -1.75, 100.0, 3.5)
        lane_l = l1_core.Driveable_Lane("lane_left")
        lane_l.set_geometry(0.0, 1.75, 100.0, 3.5)
        lane_l.is_lane_left_of = [lane_r]
        lane_r.is_lane_right_of = [lane_l]
    else:
        lane_eb = l1_core.Driveable_Lane("lane_eb")
        lane_eb.set_geometry(0.0, -1.75, 100.0, 3.5)
        lane_wb = l1_core.Driveable_Lane("lane_wb")
        lane_wb.set_geometry(0.0, 1.75, 100.0, 3.5)
        lane_wb.is_lane_left_of = [lane_eb]

    wk_s = l1_de.Walkway("walkway_south")
    wk_s.set_geometry(0.0, -4.6, 100.0, 2.2)
    wk_n = l1_de.Walkway("walkway_north")
    wk_n.set_geometry(0.0, 4.6, 100.0, 2.2)

    if with_parked_car:
        parked = l4_de.Parking_Vehicle("parked_car_1")
        parked.set_geometry(-2.0, -2.05, 4.4, 1.8, rotate=0)
        parked.has_height = 1.5
        parked.has_yaw = 0.0
        parked.has_speed = 0.0

    return scenery, {}


# =====================================================================
# 5. Non-Interfering Background Traffic Builder
# =====================================================================

def add_background_tracks(
    archetype: str,
    bg_traffic: str,
    timestamps: np.ndarray,
    dt: float,
) -> List[ActorTrack]:
    """
    Creates safe, non-interfering background pedestrians/cars on outer walkways
    or far-away outbound lanes so they never collide or trigger violation rules.
    """
    if bg_traffic == "none":
        return []

    bg: List[ActorTrack] = []
    is_tcross = archetype in ("cyclist_turning", "cyclist_crosswalk")
    is_xcross = archetype in ("priority_right", "ltap", "red_light")

    # Low & Medium: 1 outer walkway pedestrian far from crosswalks
    if is_xcross:
        p_path = Path2D.straight((-28.0, 4.5), (-14.0, 4.5))
    elif is_tcross:
        p_path = Path2D.straight((-28.0, 4.6), (-14.0, 4.6))
    else:
        p_path = Path2D.straight((18.0, 4.6), (30.0, 4.6))

    s_ped, v_ped = build_s_schedule_anchored(timestamps, lambda _: 1.3, 0.0, 0.0)
    bg.append(make_track_from_path("bg_ped_1", "pedestrian", p_path, s_ped, v_ped, role="background", dt=dt))

    if bg_traffic == "medium":
        if is_xcross:
            p2_path = Path2D.straight((26.0, -4.5), (14.0, -4.5))
            c_path = Path2D.straight((-14.0, 1.75), (-38.0, 1.75))
        elif is_tcross:
            p2_path = Path2D.straight((-18.0, -6.4), (-30.0, -6.4))
            c_path = Path2D.straight((34.0, 1.75), (6.0, 1.75))
        else:
            p2_path = Path2D.straight((-30.0, -4.6), (-18.0, -4.6))
            c_path = Path2D.straight((-38.0, -4.6), (-28.0, -4.6))

        s_ped2, v_ped2 = build_s_schedule_anchored(timestamps, lambda _: 1.2, 0.0, 0.0)
        bg.append(make_track_from_path("bg_ped_2", "pedestrian", p2_path, s_ped2, v_ped2, role="background", dt=dt))

        if is_xcross or is_tcross:
            s_car, v_car = build_s_schedule_anchored(timestamps, lambda _: 5.5, 0.0, 0.0)
            bg.append(make_track_from_path("bg_car_1", "car", c_path, s_car, v_car, role="background", dt=dt))

    return bg


# =====================================================================
# 6. The 9 Archetype Track Builders (Each Supporting All 3 Modes)
# =====================================================================

def _tracks_priority_right(
    mode: str, timestamps: np.ndarray, dt: float, speed1: Optional[float], speed2: Optional[float]
) -> Tuple[Scenery, Dict[str, str], List[ActorTrack], List[str], List[str], List[int]]:
    scenery, tl_map = build_xcrossing_scenery(light_mode="broken")
    v1 = speed1 if speed1 is not None else 9.0
    v2 = speed2 if speed2 is not None else 9.0

    path_ego = Path2D.straight((-40.0, -1.75), (40.0, -1.75))
    path_right = Path2D.straight((1.75, -40.0), (1.75, 40.0))
    s_conf_ego = path_ego.project_s((1.75, -1.75))
    s_conf_right = path_right.project_s((1.75, -1.75))

    if mode == "violation_crash":
        s1, sp1 = build_s_schedule_anchored(timestamps, lambda _: v1, 2.5, s_conf_ego)
        s2, sp2 = build_s_schedule_anchored(timestamps, lambda _: v2, 2.5, s_conf_right)
        ego = make_track_from_path("ego_car", "car", path_ego, s1, sp1, role="violator", dt=dt)
        vic = make_track_from_path("right_car", "car", path_right, s2, sp2, role="victim", dt=dt)
        viol_frames = list(range(19, len(timestamps)))
        return scenery, tl_map, [ego, vic], ["ego_car"], ["right_car"], viol_frames

    if mode == "violation_no_crash":
        # Ego rushes across at t=2.2s; right_car enters crossing edge right behind ego (gap ~1.1m, no contact)
        s1, sp1 = build_s_schedule_anchored(timestamps, lambda _: v1, 2.2, path_ego.project_s((4.6, -1.75)))
        s2, sp2 = build_s_schedule_anchored(
            timestamps,
            lambda t: v2 if t < 1.5 else max(5.0, v2 - 3.2 * (t - 1.5)),
            2.2,
            path_right.project_s((1.75, -5.6)),
        )
        ego = make_track_from_path("ego_car", "car", path_ego, s1, sp1, role="violator", dt=dt)
        vic = make_track_from_path(
            "right_car", "car", path_right, s2, sp2, role="victim",
            brake_fn=lambda _, t: 1.5 <= t <= 2.6, dt=dt,
        )
        viol_frames = list(range(19, 28))
        return scenery, tl_map, [ego, vic], ["ego_car"], ["right_car"], viol_frames

    # Safe: ego yields behind wait line until right_car clears crossing, then proceeds
    s_stop = path_ego.project_s((-7.2, -1.75))
    s1, sp1, br1 = build_stop_and_go_schedule(timestamps, v1, s_stop - 16.0, s_stop, t_resume=2.9)
    s2, sp2 = build_s_schedule_anchored(timestamps, lambda _: v2, 1.9, s_conf_right)
    ego = make_track_from_path(
        "ego_car", "car", path_ego, s1, sp1, role="partner",
        brake_fn=lambda i, _: br1[i], dt=dt,
    )
    vic = make_track_from_path("right_car", "car", path_right, s2, sp2, role="partner", dt=dt)
    return scenery, tl_map, [ego, vic], [], [], []


def _tracks_ltap(
    mode: str, timestamps: np.ndarray, dt: float, speed1: Optional[float], speed2: Optional[float]
) -> Tuple[Scenery, Dict[str, str], List[ActorTrack], List[str], List[str], List[int]]:
    scenery, tl_map = build_xcrossing_scenery(light_mode="we_green_ns_red")
    v1 = speed1 if speed1 is not None else 8.0
    v2 = speed2 if speed2 is not None else 9.5

    path_ego = Path2D.quadratic_turn((-38.0, -1.75), (-3.5, -1.75), (1.75, -1.75), (1.75, 3.5), (1.75, 38.0))
    path_onc = Path2D.straight((40.0, 1.75), (-40.0, 1.75))
    s_conf_ego = path_ego.project_s((1.35, 1.75))
    s_conf_onc = path_onc.project_s((1.35, 1.75))

    if mode == "violation_crash":
        s1, sp1 = build_s_schedule_anchored(timestamps, lambda _: v1, 2.5, s_conf_ego)
        s2, sp2 = build_s_schedule_anchored(timestamps, lambda _: v2, 2.5, s_conf_onc)
        ego = make_track_from_path(
            "ego_car", "car", path_ego, s1, sp1, role="violator",
            left_signal_fn=lambda _, t: t <= 2.7, dt=dt,
        )
        onc = make_track_from_path("oncoming_car", "car", path_onc, s2, sp2, role="victim", dt=dt)
        return scenery, tl_map, [ego, onc], ["ego_car"], ["oncoming_car"], list(range(19, len(timestamps)))

    if mode == "violation_no_crash":
        # Ego cuts left across path early (reaching y=+4.9 at t=2.4s while oncoming enters crossing at x=+5.4)
        s1, sp1 = build_s_schedule_anchored(timestamps, lambda _: v1 + 0.5, 2.4, path_ego.project_s((1.75, 5.0)))
        s2, sp2 = build_s_schedule_anchored(
            timestamps,
            lambda t: v2 if t < 1.6 else max(5.5, v2 - 3.5 * (t - 1.6)),
            2.4,
            path_onc.project_s((5.4, 1.75)),
        )
        ego = make_track_from_path(
            "ego_car", "car", path_ego, s1, sp1, role="violator",
            left_signal_fn=lambda _, t: t <= 2.6, dt=dt,
        )
        onc = make_track_from_path(
            "oncoming_car", "car", path_onc, s2, sp2, role="victim",
            brake_fn=lambda _, t: 1.6 <= t <= 2.7, dt=dt,
        )
        return scenery, tl_map, [ego, onc], ["ego_car"], ["oncoming_car"], list(range(18, 28))

    # Safe: ego signals left and waits behind crossing until oncoming car passes through
    s_stop = path_ego.project_s((-6.8, -1.75))
    s1, sp1, br1 = build_stop_and_go_schedule(timestamps, v1, s_stop - 14.0, s_stop, t_resume=2.6, v_resume=6.5)
    s2, sp2 = build_s_schedule_anchored(timestamps, lambda _: v2, 1.7, s_conf_onc)
    ego = make_track_from_path(
        "ego_car", "car", path_ego, s1, sp1, role="partner",
        left_signal_fn=lambda _, t: t <= 3.8,
        brake_fn=lambda i, _: br1[i], dt=dt,
    )
    onc = make_track_from_path("oncoming_car", "car", path_onc, s2, sp2, role="partner", dt=dt)
    return scenery, tl_map, [ego, onc], [], [], []


def _tracks_pedestrian_crosswalk(
    mode: str, timestamps: np.ndarray, dt: float, speed1: Optional[float], speed2: Optional[float]
) -> Tuple[Scenery, Dict[str, str], List[ActorTrack], List[str], List[str], List[int]]:
    scenery, tl_map = build_crosswalk_road_scenery()
    v_car = speed1 if speed1 is not None else 9.5
    v_ped = speed2 if speed2 is not None else 1.5

    path_car = Path2D.straight((-42.0, -1.75), (42.0, -1.75))
    path_ped_southbound = Path2D.straight((0.0, 4.3), (0.0, -4.6))

    if mode == "violation_crash":
        s_car, sp_car = build_s_schedule_anchored(timestamps, lambda _: v_car, 2.5, path_car.project_s((0.0, -1.75)))
        s_ped, sp_ped = build_s_schedule_anchored(
            timestamps, lambda _: v_ped, 2.5, path_ped_southbound.project_s((0.0, -1.6))
        )
        car = make_track_from_path("ego_car", "car", path_car, s_car, sp_car, role="violator", dt=dt)
        ped = make_track_from_path("ped_1", "pedestrian", path_ped_southbound, s_ped, sp_ped, role="victim", dt=dt)
        return scenery, tl_map, [car, ped], ["ego_car"], ["ped_1"], list(range(20, len(timestamps)))

    if mode == "violation_no_crash":
        # Pedestrian is walking across the middle of the zebra crosswalk (y=+0.4 at t=2.4s)
        # while ego_car drives right over the crosswalk at y=-1.75 (~1.1m gap, no yield!)
        s_car, sp_car = build_s_schedule_anchored(timestamps, lambda _: v_car, 2.4, path_car.project_s((0.0, -1.75)))
        s_ped, sp_ped = build_s_schedule_anchored(
            timestamps, lambda _: 1.25, 2.4, path_ped_southbound.project_s((0.0, 0.45))
        )
        car = make_track_from_path("ego_car", "car", path_car, s_car, sp_car, role="violator", dt=dt)
        ped = make_track_from_path("ped_1", "pedestrian", path_ped_southbound, s_ped, sp_ped, role="victim", dt=dt)
        return scenery, tl_map, [car, ped], ["ego_car"], ["ped_1"], list(range(20, 28))

    # Safe: car brakes and stops behind wait line while pedestrian crosses completely
    s_stop = path_car.project_s((-6.2, -1.75))
    s_car, sp_car, br_car = build_stop_and_go_schedule(timestamps, v_car, s_stop - 16.0, s_stop, t_resume=3.4)
    s_ped, sp_ped = build_s_schedule_anchored(
        timestamps, lambda _: 2.2, 1.6, path_ped_southbound.project_s((0.0, 0.0))
    )
    car = make_track_from_path(
        "ego_car", "car", path_car, s_car, sp_car, role="partner",
        brake_fn=lambda i, _: br_car[i], dt=dt,
    )
    ped = make_track_from_path("ped_1", "pedestrian", path_ped_southbound, s_ped, sp_ped, role="partner", dt=dt)
    return scenery, tl_map, [car, ped], [], [], []


def _tracks_cyclist_turning(
    mode: str, timestamps: np.ndarray, dt: float, speed1: Optional[float], speed2: Optional[float]
) -> Tuple[Scenery, Dict[str, str], List[ActorTrack], List[str], List[str], List[int]]:
    scenery, tl_map = build_tcrossing_bike_scenery()
    v_car = speed1 if speed1 is not None else 7.5
    v_bike = speed2 if speed2 is not None else 5.5

    path_car = Path2D.quadratic_turn((-36.0, -1.75), (-5.0, -1.75), (-1.75, -1.75), (-1.75, -6.5), (-1.75, -34.0))
    path_bike = Path2D.straight((-36.0, -4.4), (36.0, -4.4))
    s_conf_car = path_car.project_s((-1.85, -4.4))
    s_conf_bike = path_bike.project_s((-1.85, -4.4))

    if mode == "violation_crash":
        s_car, sp_car = build_s_schedule_anchored(timestamps, lambda _: v_car, 2.5, s_conf_car)
        s_bike, sp_bike = build_s_schedule_anchored(timestamps, lambda _: v_bike, 2.5, s_conf_bike)
        car = make_track_from_path(
            "ego_car", "car", path_car, s_car, sp_car, role="violator",
            right_signal_fn=lambda _, t: t <= 2.7, dt=dt,
        )
        bike = make_track_from_path("bike_1", "bicycle", path_bike, s_bike, sp_bike, role="victim", dt=dt)
        return scenery, tl_map, [car, bike], ["ego_car"], ["bike_1"], list(range(20, len(timestamps)))

    if mode == "violation_no_crash":
        # Car cuts right across bike lane just ahead of cyclist (~1.1m gap while both on bikeway_eb)
        s_car, sp_car = build_s_schedule_anchored(timestamps, lambda _: v_car + 0.5, 2.4, path_car.project_s((-1.75, -6.1)))
        s_bike, sp_bike = build_s_schedule_anchored(
            timestamps,
            lambda t: v_bike if t < 1.8 else max(3.2, v_bike - 2.5 * (t - 1.8)),
            2.4,
            path_bike.project_s((-4.6, -4.4)),
        )
        car = make_track_from_path(
            "ego_car", "car", path_car, s_car, sp_car, role="violator",
            right_signal_fn=lambda _, t: t <= 2.6, dt=dt,
        )
        bike = make_track_from_path("bike_1", "bicycle", path_bike, s_bike, sp_bike, role="victim", dt=dt)
        return scenery, tl_map, [car, bike], ["ego_car"], ["bike_1"], list(range(20, 27))

    # Safe: car signals right, stops in lane_eb before entering bikeway_eb until bike passes safely
    s_stop = path_car.project_s((-5.8, -1.75))
    s_car, sp_car, br_car = build_stop_and_go_schedule(timestamps, v_car, s_stop - 13.0, s_stop, t_resume=2.8, v_resume=5.5)
    s_bike, sp_bike = build_s_schedule_anchored(timestamps, lambda _: v_bike + 0.8, 1.7, s_conf_bike)
    car = make_track_from_path(
        "ego_car", "car", path_car, s_car, sp_car, role="partner",
        right_signal_fn=lambda _, t: t <= 3.8,
        brake_fn=lambda i, _: br_car[i], dt=dt,
    )
    bike = make_track_from_path("bike_1", "bicycle", path_bike, s_bike, sp_bike, role="partner", dt=dt)
    return scenery, tl_map, [car, bike], [], [], []


def _tracks_cyclist_crosswalk(
    mode: str, timestamps: np.ndarray, dt: float, speed1: Optional[float], speed2: Optional[float]
) -> Tuple[Scenery, Dict[str, str], List[ActorTrack], List[str], List[str], List[int]]:
    scenery, tl_map = build_tcrossing_bike_scenery()
    v_bike = speed1 if speed1 is not None else 6.0
    v_ped = speed2 if speed2 is not None else 1.4

    path_bike = Path2D.straight((-28.0, -4.4), (32.0, -4.4))
    path_ped_south = Path2D.straight((7.8, 2.0), (7.8, -6.6))

    if mode == "violation_crash":
        s_bike, sp_bike = build_s_schedule_anchored(timestamps, lambda _: v_bike, 2.5, path_bike.project_s((7.8, -4.4)))
        s_ped, sp_ped = build_s_schedule_anchored(
            timestamps, lambda _: v_ped, 2.5, path_ped_south.project_s((7.8, -4.4))
        )
        bike = make_track_from_path("bike_1", "bicycle", path_bike, s_bike, sp_bike, role="violator", dt=dt)
        ped = make_track_from_path("ped_1", "pedestrian", path_ped_south, s_ped, sp_ped, role="victim", dt=dt)
        return scenery, tl_map, [bike, ped], ["bike_1"], ["ped_1"], list(range(21, len(timestamps)))

    if mode == "violation_no_crash":
        # Pedestrian is crossing on crosswalk_t_east (y=-2.8 at t=2.4s) while bike rides through crosswalk at y=-4.4
        s_bike, sp_bike = build_s_schedule_anchored(timestamps, lambda _: v_bike, 2.4, path_bike.project_s((7.8, -4.4)))
        s_ped, sp_ped = build_s_schedule_anchored(
            timestamps, lambda _: 1.2, 2.4, path_ped_south.project_s((7.8, -2.7))
        )
        bike = make_track_from_path("bike_1", "bicycle", path_bike, s_bike, sp_bike, role="violator", dt=dt)
        ped = make_track_from_path("ped_1", "pedestrian", path_ped_south, s_ped, sp_ped, role="victim", dt=dt)
        return scenery, tl_map, [bike, ped], ["bike_1"], ["ped_1"], list(range(21, 28))

    # Safe: cyclist stops before crosswalk_t_east (x=4.2) while pedestrian exits crosswalk southward, then resumes
    s_stop = path_bike.project_s((4.2, -4.4))
    s_bike, sp_bike, _ = build_stop_and_go_schedule(timestamps, v_bike, s_stop - 11.0, s_stop, t_resume=3.0, v_resume=5.0)
    path_ped_fast = Path2D.straight((7.8, -1.2), (7.8, -7.2))
    s_ped, sp_ped = build_s_schedule_anchored(
        timestamps, lambda _: 1.9, 2.4, path_ped_fast.project_s((7.8, -5.8))
    )
    bike = make_track_from_path("bike_1", "bicycle", path_bike, s_bike, sp_bike, role="partner", dt=dt)
    ped = make_track_from_path("ped_1", "pedestrian", path_ped_fast, s_ped, sp_ped, role="partner", dt=dt)
    return scenery, tl_map, [bike, ped], [], [], []


def _tracks_red_light(
    mode: str, timestamps: np.ndarray, dt: float, speed1: Optional[float], speed2: Optional[float]
) -> Tuple[Scenery, Dict[str, str], List[ActorTrack], List[str], List[str], List[int]]:
    scenery, tl_map = build_xcrossing_scenery(light_mode="we_red_ns_green")
    v1 = speed1 if speed1 is not None else 10.0
    v2 = speed2 if speed2 is not None else 9.0

    path_ego = Path2D.straight((-42.0, -1.75), (42.0, -1.75))
    path_cross = Path2D.straight((1.75, -40.0), (1.75, 40.0))
    s_conf_ego = path_ego.project_s((1.75, -1.75))
    s_conf_cross = path_cross.project_s((1.75, -1.75))

    if mode == "violation_crash":
        s1, sp1 = build_s_schedule_anchored(timestamps, lambda _: v1, 2.5, s_conf_ego)
        s2, sp2 = build_s_schedule_anchored(timestamps, lambda _: v2, 2.5, s_conf_cross)
        ego = make_track_from_path("ego_car", "car", path_ego, s1, sp1, role="violator", dt=dt)
        cross = make_track_from_path("cross_car", "car", path_cross, s2, sp2, role="victim", dt=dt)
        return scenery, tl_map, [ego, cross], ["ego_car"], ["cross_car"], list(range(19, len(timestamps)))

    if mode == "violation_no_crash":
        # Ego runs red light across wait line into crossing; green-light cross_car passes ~1.7m ahead without contact
        s1, sp1 = build_s_schedule_anchored(timestamps, lambda _: v1, 2.5, s_conf_ego)
        s2, sp2 = build_s_schedule_anchored(
            timestamps, lambda _: v2, 2.5, path_cross.project_s((1.75, 5.8))
        )
        ego = make_track_from_path("ego_car", "car", path_ego, s1, sp1, role="violator", dt=dt)
        cross = make_track_from_path("cross_car", "car", path_cross, s2, sp2, role="victim", dt=dt)
        return scenery, tl_map, [ego, cross], ["ego_car"], ["cross_car"], list(range(19, 31))

    # Safe: ego brakes and stops behind wait line (-7.0, -1.75) on red; cross_car proceeds on green
    s_stop = path_ego.project_s((-7.0, -1.75))
    s1, sp1, br1 = build_stop_and_go_schedule(timestamps, v1, s_stop - 17.0, s_stop, t_resume=None)
    s2, sp2 = build_s_schedule_anchored(timestamps, lambda _: v2, 2.2, s_conf_cross)
    ego = make_track_from_path(
        "ego_car", "car", path_ego, s1, sp1, role="partner",
        brake_fn=lambda i, _: br1[i], dt=dt,
    )
    cross = make_track_from_path("cross_car", "car", path_cross, s2, sp2, role="partner", dt=dt)
    return scenery, tl_map, [ego, cross], [], [], []


def _tracks_no_turn_signal(
    mode: str, timestamps: np.ndarray, dt: float, speed1: Optional[float], speed2: Optional[float]
) -> Tuple[Scenery, Dict[str, str], List[ActorTrack], List[str], List[str], List[int]]:
    scenery, tl_map = build_twolane_road_scenery(same_direction=True, with_parked_car=False)
    v_ego = speed1 if speed1 is not None else 11.0
    v_adj = speed2 if speed2 is not None else 12.5

    path_ego = Path2D.lane_change(-46.0, -10.0, 6.0, 46.0, y_from=-1.75, y_to=1.75)
    path_adj = Path2D.straight((-48.0, 1.75), (48.0, 1.75))

    if mode == "violation_crash":
        # Ego cuts into left lane without turn signal and sideswipes adj_car around x=+2.0, t=2.5s
        s1, sp1 = build_s_schedule_anchored(timestamps, lambda _: v_ego, 2.5, path_ego.project_s((2.0, 1.3)))
        s2, sp2 = build_s_schedule_anchored(timestamps, lambda _: v_adj, 2.5, path_adj.project_s((2.0, 1.75)))
        ego = make_track_from_path(
            "ego_car", "car", path_ego, s1, sp1, role="violator",
            left_signal_fn=lambda _, __: False,
            brake_fn=lambda _, __: False,
            dt=dt,
        )
        adj = make_track_from_path(
            "adj_car", "car", path_adj, s2, sp2, role="victim",
            brake_fn=lambda _, __: False,
            dt=dt,
        )
        return scenery, tl_map, [ego, adj], ["ego_car"], ["adj_car"], list(range(16, len(timestamps)))

    if mode == "violation_no_crash":
        # Ego changes lanes without turn signal; adj_car stays ~9m behind in left lane (no collision)
        s1, sp1 = build_s_schedule_anchored(timestamps, lambda _: v_ego, 2.4, path_ego.project_s((2.0, 1.3)))
        s2, sp2 = build_s_schedule_anchored(timestamps, lambda _: v_ego - 0.5, 2.4, path_adj.project_s((-9.0, 1.75)))
        ego = make_track_from_path(
            "ego_car", "car", path_ego, s1, sp1, role="violator",
            left_signal_fn=lambda _, __: False,
            brake_fn=lambda _, __: False,
            dt=dt,
        )
        adj = make_track_from_path(
            "adj_car", "car", path_adj, s2, sp2, role="victim",
            brake_fn=lambda _, __: False,
            dt=dt,
        )
        return scenery, tl_map, [ego, adj], ["ego_car"], ["adj_car"], list(range(15, 29))

    # Safe: ego activates left turn signal well before leaving lane_right and merges cleanly ahead
    s1, sp1 = build_s_schedule_anchored(timestamps, lambda _: v_ego, 2.4, path_ego.project_s((2.0, 1.3)))
    s2, sp2 = build_s_schedule_anchored(timestamps, lambda _: v_ego - 1.0, 2.4, path_adj.project_s((-11.0, 1.75)))
    ego = make_track_from_path(
        "ego_car", "car", path_ego, s1, sp1, role="partner",
        left_signal_fn=lambda _, t: 0.4 <= t <= 3.3,
        brake_fn=lambda _, __: False,
        dt=dt,
    )
    adj = make_track_from_path(
        "adj_car", "car", path_adj, s2, sp2, role="partner",
        brake_fn=lambda _, __: False,
        dt=dt,
    )
    return scenery, tl_map, [ego, adj], [], [], []


def _tracks_overtaking_oncoming(
    mode: str, timestamps: np.ndarray, dt: float, speed1: Optional[float], speed2: Optional[float]
) -> Tuple[Scenery, Dict[str, str], List[ActorTrack], List[str], List[str], List[int]]:
    scenery, tl_map = build_twolane_road_scenery(same_direction=False, with_parked_car=True)
    v_ego = speed1 if speed1 is not None else 10.5
    v_onc = speed2 if speed2 is not None else 9.5

    path_onc = Path2D.straight((45.0, 1.75), (-45.0, 1.75))

    if mode == "violation_crash":
        # Ego pulls into oncoming lane_wb around parked_car_1 (-2.0, -2.05) and hits oncoming_car head-on
        path_ego = Path2D.lane_change(-45.0, -15.0, -6.0, 35.0, y_from=-1.75, y_to=1.65)
        s1, sp1 = build_s_schedule_anchored(timestamps, lambda _: v_ego, 2.5, path_ego.project_s((1.5, 1.65)))
        s2, sp2 = build_s_schedule_anchored(timestamps, lambda _: v_onc, 2.5, path_onc.project_s((1.5, 1.75)))
        ego = make_track_from_path(
            "ego_car", "car", path_ego, s1, sp1, role="violator",
            left_signal_fn=lambda _, t: t <= 2.6,
            dt=dt,
        )
        onc = make_track_from_path("oncoming_car", "car", path_onc, s2, sp2, role="victim", dt=dt)
        return scenery, tl_map, [ego, onc], ["ego_car"], ["oncoming_car"], list(range(15, len(timestamps)))

    if mode == "violation_no_crash":
        # Ego overtakes parked_car_1 into oncoming lane_wb and swerves back into lane_eb just ahead of oncoming_car (~1.4m gap)
        path_ego = Path2D.overtake_swerve(-45.0, -15.0, -6.5, 1.5, 10.5, 45.0, y_base=-1.75, y_pass=1.25)
        s1, sp1 = build_s_schedule_anchored(timestamps, lambda _: v_ego + 1.0, 2.3, path_ego.project_s((6.5, -0.4)))
        s2, sp2 = build_s_schedule_anchored(
            timestamps,
            lambda t: v_onc if t < 1.6 else max(5.5, v_onc - 3.0 * (t - 1.6)),
            2.3,
            path_onc.project_s((11.8, 1.75)),
        )
        ego = make_track_from_path(
            "ego_car", "car", path_ego, s1, sp1, role="violator",
            left_signal_fn=lambda _, t: t <= 1.9,
            right_signal_fn=lambda _, t: 2.0 <= t <= 3.0,
            dt=dt,
        )
        onc = make_track_from_path(
            "oncoming_car", "car", path_onc, s2, sp2, role="victim",
            brake_fn=lambda _, t: 1.6 <= t <= 2.7,
            dt=dt,
        )
        return scenery, tl_map, [ego, onc], ["ego_car"], ["oncoming_car"], list(range(15, 27))

    # Safe: ego waits in lane_eb behind parked_car_1 (-9.0, -1.75) until oncoming_car passes, then overtakes safely
    path_ego = Path2D.overtake_swerve(-45.0, -8.5, -4.5, 2.0, 9.0, 35.0, y_base=-1.75, y_pass=1.15)
    s_stop = path_ego.project_s((-9.0, -1.75))
    s1, sp1, br1 = build_stop_and_go_schedule(timestamps, v_ego, s_stop - 14.0, s_stop, t_resume=2.6, v_resume=7.0)
    s2, sp2 = build_s_schedule_anchored(timestamps, lambda _: v_onc + 1.5, 1.8, path_onc.project_s((-9.0, 1.75)))
    ego = make_track_from_path(
        "ego_car", "car", path_ego, s1, sp1, role="partner",
        left_signal_fn=lambda _, t: 2.2 <= t <= 4.0,
        brake_fn=lambda i, _: br1[i],
        dt=dt,
    )
    onc = make_track_from_path("oncoming_car", "car", path_onc, s2, sp2, role="partner", dt=dt)
    return scenery, tl_map, [ego, onc], [], [], []


def _tracks_rear_end_braking(
    mode: str, timestamps: np.ndarray, dt: float, speed1: Optional[float], speed2: Optional[float]
) -> Tuple[Scenery, Dict[str, str], List[ActorTrack], List[str], List[str], List[int]]:
    scenery, tl_map = build_twolane_road_scenery(same_direction=False, with_parked_car=False)
    v_lead_init = speed1 if speed1 is not None else 9.0
    v_rear_init = speed2 if speed2 is not None else 12.0

    path_eb = Path2D.straight((-48.0, -1.75), (48.0, -1.75))

    def lead_speed_fn(t: float) -> float:
        if t < 0.9:
            return v_lead_init
        return max(1.2, v_lead_init - 5.2 * (t - 0.9))

    s_lead, sp_lead = build_s_schedule_anchored(timestamps, lead_speed_fn, 0.0, path_eb.project_s((-12.0, -1.75)))
    lead = make_track_from_path(
        "lead_car", "car", path_eb, s_lead, sp_lead, role="victim" if mode != "safe" else "partner",
        brake_fn=lambda _, t: t >= 0.9,
        dt=dt,
    )

    if mode == "violation_crash":
        # Rear car tailgates and reacts too late, hitting braking lead_car around t=2.5s
        s_lead_at_25 = float(np.interp(2.5, timestamps, s_lead))
        s_rear, sp_rear = build_s_schedule_anchored(
            timestamps,
            lambda t: v_rear_init if t < 2.1 else max(6.0, v_rear_init - 4.0 * (t - 2.1)),
            2.5,
            s_lead_at_25 - 4.1,  # 4.1m center-to-center < 4.4m car length -> rear-end contact!
        )
        ego = make_track_from_path(
            "ego_car", "car", path_eb, s_rear, sp_rear, role="violator",
            brake_fn=lambda _, t: t >= 2.1,
            dt=dt,
        )
        return scenery, tl_map, [ego, lead], ["ego_car"], ["lead_car"], list(range(18, len(timestamps)))

    if mode == "violation_no_crash":
        # Rear car tailgates closely and brakes hard late, reaching ~1.4m bumper gap (center gap ~5.8m) without contact
        def rear_late_brake(t: float) -> float:
            if t < 1.5:
                return v_rear_init
            return max(1.0, v_rear_init - 6.8 * (t - 1.5))

        s_lead_at_27 = float(np.interp(2.7, timestamps, s_lead))
        s_rear, sp_rear = build_s_schedule_anchored(timestamps, rear_late_brake, 2.7, s_lead_at_27 - 5.8)
        ego = make_track_from_path(
            "ego_car", "car", path_eb, s_rear, sp_rear, role="violator",
            brake_fn=lambda _, t: t >= 1.5,
            dt=dt,
        )
        return scenery, tl_map, [ego, lead], ["ego_car"], ["lead_car"], list(range(19, 34))

    # Safe: rear car starts at safe headway and brakes smoothly, maintaining >= 7.0m bumper gap (> 4m is_near threshold)
    def rear_safe_brake(t: float) -> float:
        if t < 1.0:
            return v_lead_init
        return max(1.2, v_lead_init - 5.2 * (t - 1.0))

    s_rear, sp_rear = build_s_schedule_anchored(
        timestamps, rear_safe_brake, 0.0, path_eb.project_s((-25.5, -1.75))
    )
    ego = make_track_from_path(
        "ego_car", "car", path_eb, s_rear, sp_rear, role="partner",
        brake_fn=lambda _, t: t >= 1.0,
        dt=dt,
    )
    return scenery, tl_map, [ego, lead], [], [], []


_ARCHETYPE_BUILDERS = {
    "priority_right": _tracks_priority_right,
    "ltap": _tracks_ltap,
    "pedestrian_crosswalk": _tracks_pedestrian_crosswalk,
    "cyclist_turning": _tracks_cyclist_turning,
    "cyclist_crosswalk": _tracks_cyclist_crosswalk,
    "red_light": _tracks_red_light,
    "no_turn_signal": _tracks_no_turn_signal,
    "overtaking_oncoming": _tracks_overtaking_oncoming,
    "rear_end_braking": _tracks_rear_end_braking,
}


# =====================================================================
# 7. Populate pyauto Scenario, Augment, Save ABox & Ground-Truth Metadata
# =====================================================================

def _populate_scene_at_frame(
    scene: Scene,
    frame_idx: int,
    tracks: List[ActorTrack],
    dynamic_tl_signals: Dict[str, str],
) -> None:
    """Instantiates dynamic traffic actors, vehicle lights, and traffic light signals in `scene`."""
    l4_core = scene.ontology(auto.Ontology.L4_Core)
    l4_de = scene.ontology(auto.Ontology.L4_DE)
    l6_de = scene.ontology(auto.Ontology.L6_DE)
    phy = scene.ontology(auto.Ontology.Physics)

    # 1. Dynamic signals on static Vehicle_Traffic_Light poles
    for tl_name, sig_cls_name in dynamic_tl_signals.items():
        tl_ind = scene.search_one(iri=f"*{tl_name}")
        if tl_ind is not None:
            sig_cls = getattr(l6_de, sig_cls_name)
            sig_ind = sig_cls(f"sig_{tl_name}")
            tl_ind.delivers_signal = [sig_ind]

    # 2. Dynamic traffic participants + turn signals + brake lights
    for tr in tracks:
        x = float(tr.xs[frame_idx])
        y = float(tr.ys[frame_idx])
        yaw = float(tr.yaws[frame_idx])
        spd = float(tr.speeds[frame_idx])
        vx = spd * math.cos(math.radians(yaw))
        vy = spd * math.sin(math.radians(yaw))

        if tr.kind == "car":
            ent = l4_de.Passenger_Car(tr.name)
        elif tr.kind == "bicycle":
            ent = l4_de.Bicycle(tr.name)
            rider = l4_de.Bicyclist(f"rider_{tr.name}")
            rider.drives = [ent]
        elif tr.kind == "pedestrian":
            ent = l4_core.Pedestrian(tr.name)
        else:
            raise ValueError(f"Unsupported actor kind: {tr.kind}")

        ent.set_geometry(x, y, tr.length, tr.width, rotate=yaw)
        ent.has_height = tr.height
        ent.has_yaw = yaw
        ent.has_speed = spd
        ent.set_velocity(vx, vy)

        if spd > 0.05:
            if phy.Moving_Dynamical_Object not in ent.is_a:
                ent.is_a.append(phy.Moving_Dynamical_Object)
        else:
            if phy.Non_Moving_Dynamical_Object not in ent.is_a:
                ent.is_a.append(phy.Non_Moving_Dynamical_Object)

        signals = []
        if frame_idx < len(tr.left_signal) and tr.left_signal[frame_idx]:
            signals.append(l6_de.Left_Turn_Signal(f"left_sig_{tr.name}"))
        if frame_idx < len(tr.right_signal) and tr.right_signal[frame_idx]:
            signals.append(l6_de.Right_Turn_Signal(f"right_sig_{tr.name}"))
        if signals:
            ent.delivers_signal = signals

        if frame_idx < len(tr.brake_light) and tr.brake_light[frame_idx]:
            bl = l4_de.Brake_Light(f"brake_{tr.name}")
            ent.has_part = [bl]


def _compute_min_primary_distance(tracks: List[ActorTrack]) -> Tuple[float, int]:
    """Returns `(min_distance_m, min_distance_frame)` between the two primary conflict actors."""
    primary = [tr for tr in tracks if tr.role in ("violator", "victim", "partner")]
    if len(primary) < 2:
        return 99.9, 0

    a, b = primary[0], primary[1]
    min_d = float("inf")
    best_f = 0
    for f in range(len(a.xs)):
        d = float(_track_polygon_at(a, f).distance(_track_polygon_at(b, f)))
        if d < min_d:
            min_d = d
            best_f = f
    return round(min_d, 3), best_f


def generate_parametric_scenario(
    archetype: str,
    mode: str = "violation_crash",
    name: Optional[str] = None,
    output_scenario_dir: Optional[Path] = None,
    duration: float = 4.0,
    hertz: int = 10,
    bg_traffic: str = "low",
    speed1: Optional[float] = None,
    speed2: Optional[float] = None,
    freeze_frames: int = 5,
) -> Dict[str, object]:
    """
    Generates one parametric scenario (`archetype` x `mode`), augments all frames,
    writes `.kbs` + `.owl` ABoxes + `metadata.json`, and returns the metadata dictionary.
    """
    if archetype not in ARCHETYPE_SPECS:
        raise ValueError(f"Unknown archetype '{archetype}'. Valid choices: {list(ARCHETYPE_SPECS)}")
    if mode not in OUTCOME_MODES:
        raise ValueError(f"Unknown mode '{mode}'. Valid choices: {list(OUTCOME_MODES)}")
    if bg_traffic not in BG_TRAFFIC_LEVELS:
        raise ValueError(f"Unknown bg_traffic '{bg_traffic}'. Valid choices: {list(BG_TRAFFIC_LEVELS)}")

    spec = ARCHETYPE_SPECS[archetype]
    scenario_name = name or f"{archetype}_{mode}"
    if output_scenario_dir is None:
        output_scenario_dir = PROJECT_ROOT / "SimGenPipePreparation" / "scenes" / scenario_name
    output_scenario_dir = Path(output_scenario_dir).resolve()
    output_scenario_dir.mkdir(parents=True, exist_ok=True)

    dt = round(1.0 / hertz, 3)
    num_steps = int(round(duration * hertz)) + 1
    timestamps = np.round(np.arange(num_steps, dtype=float) * dt, 3)

    # 1. Build scenery + primary conflict tracks
    builder = _ARCHETYPE_BUILDERS[archetype]
    scenery_obj, tl_map, primary_tracks, violating_actors, victim_actors, viol_frames = builder(
        mode, timestamps, dt, speed1, speed2
    )

    # 2. Add optional non-interfering background traffic
    bg_tracks = add_background_tracks(archetype, bg_traffic, timestamps, dt)
    all_tracks = primary_tracks + bg_tracks

    # 3. Apply post-impact freeze if collision occurs
    accident_frame, final_frames = apply_post_impact_freeze(all_tracks, freeze_frames=freeze_frames)
    viol_frames = [f for f in viol_frames if f < final_frames]
    min_dist_m, min_dist_frame = _compute_min_primary_distance(all_tracks)

    # 4. Save scenery once and instantiate Scene objects per frame
    scenery_file = str(output_scenario_dir / f"{scenario_name}_scenery.owl")
    scenery_obj.save_abox(scenery_file)

    sc = Scenario(name=scenario_name, scenery=scenery_obj, scenery_file=scenery_file)
    for f_idx in range(final_frames):
        t_val = float(timestamps[f_idx])
        sc.new_scene(timestamp=t_val, scenery=scenery_obj, scenery_file=scenery_file)
        _populate_scene_at_frame(sc[-1], f_idx, all_tracks, tl_map)

    # Confirm pyauto's own geometry-based accident check agrees
    pyauto_acc_frame: Optional[int] = None
    for idx, scene_obj in enumerate(sc):
        if scene_obj.has_accident():
            pyauto_acc_frame = idx
            break
    has_accident = pyauto_acc_frame is not None

    # 5. Augment spatial & physics relations across scenery and all frames
    sc.augment()

    # 6. Save OWL ABoxes + .kbs manifest
    save_file = str(output_scenario_dir / f"{scenario_name}.owl")
    kbs_file = str(output_scenario_dir / f"{scenario_name}.kbs")
    sc.save_abox(save_file, kbs_file_name=kbs_file, scenery_file_name=scenery_file)

    # 7. Count participants by class
    num_vehicles = sum(1 for tr in all_tracks if tr.kind == "car") + (
        1 if archetype == "overtaking_oncoming" else 0
    )
    num_pedestrians = sum(1 for tr in all_tracks if tr.kind == "pedestrian")
    num_bicycles = sum(1 for tr in all_tracks if tr.kind == "bicycle")

    has_violation = mode in ("violation_no_crash", "violation_crash")
    violated_rules = list(spec["violated_rules"]) if has_violation else []
    violation_range = [viol_frames[0], viol_frames[-1]] if viol_frames else []

    if has_accident and pyauto_acc_frame is not None:
        critical_frame = pyauto_acc_frame
    elif has_violation:
        critical_frame = min_dist_frame
    else:
        critical_frame = min(final_frames - 1, max(0, int(round(2.0 * hertz))))

    try:
        rel_kbs = str(Path(kbs_file).relative_to(PROJECT_ROOT))
    except ValueError:
        rel_kbs = kbs_file

    metadata: Dict[str, object] = {
        "scenario_name": scenario_name,
        "archetype": archetype,
        "group": spec["group"],
        "standard_designation": spec["standard_designation"],
        "description": spec["description"],
        "outcome_mode": mode,
        "intersection_type": spec["intersection_type"],
        "num_roads": spec["num_roads"],
        "num_vehicles": num_vehicles,
        "num_pedestrians": num_pedestrians,
        "num_bicycles": num_bicycles,
        "bg_traffic": bg_traffic,
        "has_violation": has_violation,
        "violation_frames": violation_range,
        "violation_frame_list": viol_frames,
        "violated_rules": violated_rules,
        "violating_actors": violating_actors,
        "victim_actors": victim_actors,
        "has_accident": has_accident,
        "accident_frame": pyauto_acc_frame,
        "critical_frame": critical_frame,
        "min_distance_m": min_dist_m,
        "collision_type": spec["collision_type"] if has_accident else "none",
        "traffic_light_state": spec["traffic_light_state"],
        "duration_sec": round((final_frames - 1) * dt, 3),
        "frequency_hz": hertz,
        "total_frames": final_frames,
        "lean_status": "skipped",
        "lean_satisfied_rules": [],
        "kbs_path": rel_kbs,
        "created_at": datetime.now().isoformat(),
    }

    meta_path = output_scenario_dir / "metadata.json"
    with open(meta_path, "w", encoding="utf-8") as f:
        json.dump(metadata, f, indent=2, ensure_ascii=False)

    return metadata


# =====================================================================
# 8. Optional Lean 4 Verification & CSV Conversion Helpers
# =====================================================================

VIOLATION_RULE_IDS = [
    "04_lane_change_no_signal",
    "05_priority_to_right",
    "06_left_turn_across_path",
    "07_crosswalk_no_yield",
    "08_turning_across_bike_lane",
    "09_red_light_violation",
    "10_wrong_way_overtaking",
    "11_unsafe_following_rear_end",
]


def verify_scenario_with_lean(
    scenario_dir: Path,
    metadata: Dict[str, object],
    verbose: bool = False,
) -> Dict[str, object]:
    """
    Runs Lean_reasoner against all 8 formal traffic-violation rules (`04`..`11`),
    updates `metadata.json` with `lean_status` (`verified` / `mismatch` / `error`)
    and `lean_satisfied_rules`, and writes `lean_report.json` inside `scenario_dir`.
    """
    from Lean_reasoner.reasoner import LeanReasoner

    scenario_dir = Path(scenario_dir).resolve()
    kbs_candidates = list(scenario_dir.glob("*.kbs"))
    if not kbs_candidates:
        metadata["lean_status"] = "error"
        metadata["lean_satisfied_rules"] = []
        return metadata

    kbs_path = str(kbs_candidates[0])
    queries_dir = PROJECT_ROOT / "queries"
    query_files = [
        str(queries_dir / f"{rid}.tcq")
        for rid in VIOLATION_RULE_IDS
        if (queries_dir / f"{rid}.tcq").exists()
    ]

    try:
        reasoner = LeanReasoner(verbose=verbose)
        report = reasoner.run_reasoning(
            kbs_path=kbs_path,
            query_files=query_files,
            output_json=str(scenario_dir / "lean_report.json"),
        )
        satisfied = sorted(report.satisfied_queries)
        expected = sorted(str(r) for r in metadata.get("violated_rules", []))

        if report.errors:
            status = "error"
        elif satisfied == expected:
            status = "verified"
        else:
            status = "mismatch"

        metadata["lean_status"] = status
        metadata["lean_satisfied_rules"] = satisfied
    except Exception as exc:
        metadata["lean_status"] = "error"
        metadata["lean_error"] = str(exc)
        metadata["lean_satisfied_rules"] = []

    meta_path = scenario_dir / "metadata.json"
    with open(meta_path, "w", encoding="utf-8") as f:
        json.dump(metadata, f, indent=2, ensure_ascii=False)

    return metadata


def metadata_to_csv_record(metadata: Dict[str, object]) -> Dict[str, object]:
    """Converts a scenario metadata dictionary into a flat CSV row dictionary."""
    vframes = metadata.get("violation_frames", [])
    if isinstance(vframes, list) and len(vframes) == 2:
        vf_str = f"{vframes[0]}-{vframes[1]}"
    else:
        vf_str = ""

    def _join_list(key: str) -> str:
        val = metadata.get(key, [])
        if isinstance(val, list):
            return ";".join(str(x) for x in val)
        return str(val or "")

    return {
        "scenario_name": metadata.get("scenario_name", ""),
        "archetype": metadata.get("archetype", ""),
        "outcome_mode": metadata.get("outcome_mode", ""),
        "standard_designation": metadata.get("standard_designation", ""),
        "intersection_type": metadata.get("intersection_type", ""),
        "num_roads": metadata.get("num_roads", 0),
        "num_vehicles": metadata.get("num_vehicles", 0),
        "num_pedestrians": metadata.get("num_pedestrians", 0),
        "num_bicycles": metadata.get("num_bicycles", 0),
        "bg_traffic": metadata.get("bg_traffic", "none"),
        "has_violation": bool(metadata.get("has_violation", False)),
        "violation_frames": vf_str,
        "violated_rules": _join_list("violated_rules"),
        "violating_actors": _join_list("violating_actors"),
        "victim_actors": _join_list("victim_actors"),
        "has_accident": bool(metadata.get("has_accident", False)),
        "accident_frame": metadata.get("accident_frame"),
        "min_distance_m": metadata.get("min_distance_m", ""),
        "collision_type": metadata.get("collision_type", "none"),
        "traffic_light_state": metadata.get("traffic_light_state", "none"),
        "duration_sec": metadata.get("duration_sec", 0.0),
        "frequency_hz": metadata.get("frequency_hz", 10),
        "total_frames": metadata.get("total_frames", 0),
        "lean_status": metadata.get("lean_status", "skipped"),
        "lean_satisfied_rules": _join_list("lean_satisfied_rules"),
        "kbs_path": metadata.get("kbs_path", ""),
        "created_at": metadata.get("created_at", ""),
    }
