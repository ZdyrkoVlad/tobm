#!/usr/bin/env python3
"""
SimGenPipePreparation/export_visuals.py

Headless visualization adapter for A.U.T.O. traffic scenarios (.kbs files).
Extracts and renders geometric entities using matplotlib without starting a web server.

Outputs:
1. Individual high-resolution frames (`frame_00.png`, `frame_01.png`, ...)
2. Animated GIF (`scenario.gif`)
3. Overview composite image (`overview.png`) featuring initial and critical frames with metadata.
"""

import os
import sys
import json
import math
import argparse
import logging
from pathlib import Path
from typing import List, Tuple, Optional, Set, Dict, Any

# Headless matplotlib configuration (must precede pyplot import)
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from shapely import wkt, geometry
import numpy as np
from PIL import Image

# Self-healing Python environment bootstrap:
# If current interpreter cannot import pyauto, automatically switch to Anaconda Python where packages are installed.
try:
    import pyauto
    from pyauto import auto
except ImportError:
    conda_py = "/opt/anaconda3/bin/python3"
    if os.path.exists(conda_py) and sys.executable != conda_py:
        os.execv(conda_py, [conda_py] + sys.argv)
    else:
        sys.stderr.write(
            "\n[ERROR] Failed to import 'pyauto'.\n"
            "This usually happens because the Conda environment is not activated in your terminal.\n"
            f"Current Python interpreter: {sys.executable}\n\n"
            "Please activate the Conda environment:\n"
            "    conda activate base\n"
            "    python3 " + " ".join(sys.argv) + "\n\n"
            "Or run directly with Anaconda Python:\n"
            "    /opt/anaconda3/bin/python3 " + " ".join(sys.argv) + "\n\n"
        )
        sys.exit(1)

# Ensure project root is in sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

# Safe import order to prevent pyauto circular dependency
from pyauto.models.scenario import Scenario
from pyauto.models.scene import Scene

logger = logging.getLogger("export_visuals")

# ---------------------------------------------------------------------------
# Rendering rules mirrored 1:1 from pyauto/visualizer/visualizer.py
# (static matplotlib part only: no mpld3, no HTML, no web server)
# ---------------------------------------------------------------------------

# pyauto `_NO_PRINTING_CLASSES`: individuals of these classes are not listed when they have no geometry.
_NO_PRINTING_CLASSES = {"physics.Has_Distance_To", "perception.Is_Full_Occlusion", "perception.Is_Occlusion",
                        "geosparql.Geometry"}

# pyauto (visualizer.py, l. 449): only individuals of these classes get a name label.
_LABEL_CLASSES = {"l4_core.L4_Entity", "l4_core.Traffic_Object", "l4_core.Traffic_Subject"}

# pyauto default plot width in inches (used when no screen is detected). We draw on a figure of this width so that
# line widths, arrow heads and font sizes keep exactly the pyauto proportions, then scale the DPI so that the output
# PNG keeps the same pixel width as before (REFERENCE_OUTPUT_WIDTH_IN * --dpi).
PYAUTO_FIG_WIDTH_IN = 24.5
REFERENCE_OUTPUT_WIDTH_IN = 12.0

# HUD colours (our own overlay outside the plotting logic of pyauto)
HUD_COLORS = {
    "title": "#2D3748",
    "normal": "#38A169",
    "violation": "#DD6B20",
    "accident": "#E53E3E",
}


def compute_scenario_bounds(scenario: Scenario, margin: float = 5.0) -> Tuple[float, float, float, float]:
    """
    Computes global bounding box coordinates across all frames for camera consistency.
    """
    min_x, min_y = float("inf"), float("inf")
    max_x, max_y = float("-inf"), float("-inf")

    for scene in scenario:
        for ind in scene.individuals():
            if hasattr(ind, "hasGeometry") and ind.hasGeometry:
                for geo in ind.hasGeometry:
                    if hasattr(geo, "asWKT") and geo.asWKT:
                        try:
                            shape = wkt.loads(geo.asWKT[0])
                            b = shape.bounds
                            min_x = min(min_x, b[0])
                            min_y = min(min_y, b[1])
                            max_x = max(max_x, b[2])
                            max_y = max(max_y, b[3])
                        except Exception:
                            continue

    if min_x == float("inf"):
        return -50.0, 50.0, -25.0, 25.0

    return min_x - margin, max_x + margin, min_y - margin, max_y + margin


def _has_class(entity, needle: str) -> bool:
    """
    pyauto class test: `len([x for x in entity.INDIRECT_is_a if needle in str(x)])`.
    Substring match on the string form of every (inferred) class, e.g. "l1_de.Pedestrian_Crossing".
    """
    return any(needle in str(x) for x in entity.INDIRECT_is_a)


def pyauto_entity_color(entity) -> Optional[str]:
    """
    pyauto colour chain (visualizer.py, l. 375-385). The first match wins.
    None means: use the next colour of the matplotlib colour cycle (as pyauto does).
    """
    if any("l1" in str(x) or "l2" in str(x) for x in entity.INDIRECT_is_a):
        return "black"
    if _has_class(entity, "Bicycle"):
        return "darkblue"
    if _has_class(entity, "Passenger_Car"):
        return "cornflowerblue"
    if _has_class(entity, "Pedestrian"):
        return "firebrick"
    if _has_class(entity, "Parking_Vehicle"):
        return "darkgoldenrod"
    return None


def draw_crosswalk(ax, shape):
    """
    Draws pedestrian crosswalk zebra stripes exactly like pyauto (visualizer.py, l. 389-433):
    black stripes (alpha .4, width 0.4 m) along the long side of the minimum rotated rectangle.
    """
    bbox_x, bbox_y = shape.minimum_rotated_rectangle.exterior.coords.xy
    bbox_x = bbox_x[:-1]
    bbox_y = bbox_y[:-1]
    min_bbox_y_ind = min(range(len(bbox_y)), key=bbox_y.__getitem__)
    start_1 = (bbox_x[min_bbox_y_ind], bbox_y[min_bbox_y_ind])

    len_side_1 = geometry.Point(bbox_x[min_bbox_y_ind], bbox_y[min_bbox_y_ind]).distance(
        geometry.Point(bbox_x[(min_bbox_y_ind + 1) % len(bbox_y)],
                       bbox_y[(min_bbox_y_ind + 1) % len(bbox_y)]))
    len_side_2 = geometry.Point(bbox_x[min_bbox_y_ind], bbox_y[min_bbox_y_ind]).distance(
        geometry.Point(bbox_x[(min_bbox_y_ind - 1) % len(bbox_y)],
                       bbox_y[(min_bbox_y_ind - 1) % len(bbox_y)]))
    if len_side_1 < len_side_2:
        ped_length = len_side_2
        next_p_index = (min_bbox_y_ind + 1) % len(bbox_y)
    else:
        ped_length = len_side_1
        next_p_index = (min_bbox_y_ind - 1) % len(bbox_y)
    start_2 = (bbox_x[next_p_index], bbox_y[next_p_index])
    if bbox_x[next_p_index] - bbox_x[min_bbox_y_ind] != 0:
        m = ((bbox_y[next_p_index] - bbox_y[min_bbox_y_ind]) /
             (bbox_x[next_p_index] - bbox_x[min_bbox_y_ind]))
    else:
        m = 0
    if m != 0:
        c = math.copysign(1, m) / math.sqrt(1 + m ** 2)
        s = -m / math.sqrt(1 + m ** 2)
    else:
        c = 1
        s = 0
    strip_width = 0.4
    strip_x_offset = strip_width * s
    strip_y_offset = strip_width * c
    strip_number = 0
    for _ in range(math.floor(ped_length / strip_width)):
        if strip_number % 2 == 0:
            strip_xs = [start_1[0] + strip_x_offset * strip_number,
                        start_1[0] + strip_x_offset * (strip_number + 1),
                        start_2[0] + strip_x_offset * (strip_number + 1),
                        start_2[0] + strip_x_offset * strip_number]
            strip_ys = [start_1[1] + strip_y_offset * strip_number,
                        start_1[1] + strip_y_offset * (strip_number + 1),
                        start_2[1] + strip_y_offset * (strip_number + 1),
                        start_2[1] + strip_y_offset * strip_number]
            ax.fill(strip_xs, strip_ys, color="black", alpha=.4)
        strip_number += 1


def _draw_traffic_light(ax, entity, shape, points):
    """
    Draws traffic light state clearly:
      - Broken_Light_Sign: gray box with a bold '×'
      - Red_Light: bright red light head
      - Green_Light: bright green light head
      - Red_Amber_Light: amber light head
    """
    cx, cy = shape.centroid.x, shape.centroid.y
    if _has_class(entity, "Broken_Light_Sign"):
        ax.fill(*points, facecolor="#718096", edgecolor="#1A202C", linewidth=2.0, alpha=0.92, zorder=8)
        ax.text(cx, cy, "×", color="white", fontsize=14, fontweight="bold", ha="center", va="center", zorder=9)
        return

    signals = getattr(entity, "delivers_signal", []) or []
    fill_color = "#A0AEC0"
    for sig in signals:
        if _has_class(sig, "Red_Light"):
            fill_color = "#E53E3E"
            break
        if _has_class(sig, "Green_Light"):
            fill_color = "#2ECC71"
            break
        if _has_class(sig, "Red_Amber_Light"):
            fill_color = "#ED8936"
            break

    ax.fill(*points, facecolor=fill_color, edgecolor="#1A202C", linewidth=2.2, alpha=0.95, zorder=8)
    ax.plot(cx, cy, "o", color=fill_color, mec="white", markersize=11, mew=1.2, alpha=0.95, zorder=9)


def _draw_vehicle_lights(ax, entity, shape, frame_idx: int):
    """
    Draws orange turn-signal blinkers and red rear brake lights on vehicles when active.
    """
    yaw = getattr(entity, "has_yaw", None)
    if yaw is None:
        return

    signals = getattr(entity, "delivers_signal", []) or []
    parts = getattr(entity, "has_part", []) or []

    has_left = any(_has_class(s, "Left_Turn_Signal") for s in signals)
    has_right = any(_has_class(s, "Right_Turn_Signal") for s in signals)
    accel = getattr(entity, "has_acceleration", None)
    has_brake = any(_has_class(p, "Brake_Light") for p in parts) or (
        isinstance(accel, (int, float)) and accel < -0.5 and _has_class(entity, "Passenger_Car")
    )

    if not (has_left or has_right or has_brake):
        return

    cx, cy = shape.centroid.x, shape.centroid.y
    length = float(getattr(entity, "has_length", None) or 4.4)
    width = float(getattr(entity, "has_width", None) or 1.8)

    rad = math.radians(float(yaw))
    fx, fy = math.cos(rad), math.sin(rad)
    lx, ly = -math.sin(rad), math.cos(rad)

    def _corner(lon_scale: float, lat_scale: float) -> Tuple[float, float]:
        return (
            cx + lon_scale * length * fx + lat_scale * width * lx,
            cy + lon_scale * length * fy + lat_scale * width * ly,
        )

    # Pulse blinker size/shade across frames so GIFs blink while single PNGs stay visible
    blink_bright = (frame_idx // 2) % 2 == 0
    blink_color = "#FF8C00" if blink_bright else "#F6AD55"
    blink_size = 11 if blink_bright else 8

    if has_left:
        fl = _corner(0.45, 0.43)
        rl = _corner(-0.45, 0.43)
        ax.plot([fl[0], rl[0]], [fl[1], rl[1]], "o", color=blink_color, mec="#7B341E",
                markersize=blink_size, mew=1.2, zorder=10)

    if has_right:
        fr = _corner(0.45, -0.43)
        rr = _corner(-0.45, -0.43)
        ax.plot([fr[0], rr[0]], [fr[1], rr[1]], "o", color=blink_color, mec="#7B341E",
                markersize=blink_size, mew=1.2, zorder=10)

    if has_brake:
        brl = _corner(-0.46, 0.32)
        brr = _corner(-0.46, -0.32)
        ax.plot([brl[0], brr[0]], [brl[1], brr[1]], "s", color="#FF1744", mec="#63171B",
                markersize=9, mew=1.1, zorder=10)


def render_scene(scene: Scene,
                 bounds: Tuple[float, float, float, float],
                 output_file: Path,
                 frame_idx: int,
                 total_frames: int,
                 scenario_name: str,
                 dpi: int = 150,
                 max_time: Optional[float] = None,
                 is_violation: bool = False,
                 force_accident_badge: bool = False,
                 show_hud: bool = True):
    """
    Renders a single scene onto a matplotlib figure and saves it as PNG.

    Extends pyauto's static matplotlib renderer with visual traffic lights
    (red/green/broken), vehicle turn blinkers, rear brake lights, and a
    3-state HUD status badge (`[NORMAL FLOW]`, `[RULE VIOLATION]`, `[COLLISION DETECTED]`).
    """
    min_x, max_x, min_y, max_y = bounds
    aspect_ratio = (max_x - min_x) / max(1.0, (max_y - min_y))

    # Figure in pyauto proportions; the DPI is scaled so the PNG keeps REFERENCE_OUTPUT_WIDTH_IN * dpi pixels width.
    fig_width = PYAUTO_FIG_WIDTH_IN
    fig_height = max(5.0, min(14.0, REFERENCE_OUTPUT_WIDTH_IN / max(0.5, aspect_ratio))) * \
        (PYAUTO_FIG_WIDTH_IN / REFERENCE_OUTPUT_WIDTH_IN)
    effective_dpi = dpi * REFERENCE_OUTPUT_WIDTH_IN / PYAUTO_FIG_WIDTH_IN

    fig, ax = plt.subplots(figsize=(fig_width, fig_height))
    ax.set_aspect("equal")
    ax.set_xlim(min_x, max_x)
    ax.set_ylim(min_y, max_y)

    is_accident = scene.has_accident() or force_accident_badge
    timestamp = getattr(scene, "_timestamp", frame_idx * 0.1)

    centroids_x = []
    centroids_y = []
    no_geo_entities = []

    inds = list(scene.individuals())
    for entity in sorted(inds, key=lambda e: str(e.is_a[0]) if len(e.is_a) > 0 else str(e)):
        geometries = getattr(entity, "hasGeometry", []) or []
        if len(geometries) > 0:
            for geo in [g for g in geometries if len(g.asWKT) > 0]:
                shape = wkt.loads(geo.asWKT[0])
                points = None
                if hasattr(shape, "exterior"):
                    points = shape.exterior.xy
                try:
                    hasattr(shape, "coords")
                    points = shape.coords.xy
                except NotImplementedError:
                    pass
                try:
                    x = shape.centroid.x
                    y = shape.centroid.y
                except IndexError:
                    points = None  # if we can not generate a centroid - do not print the object.
                if points:
                    # Shift the label point of individuals sharing a centroid (e.g. driver and vehicle)
                    if (np.isclose(centroids_x, x) & np.isclose(centroids_y, y)).any():
                        x = shape.centroid.x + 0.0
                        y = shape.centroid.y + 0.8
                        ax.plot((shape.centroid.x, x), (shape.centroid.y, y), "k-")
                    centroids_x.append(x)
                    centroids_y.append(y)

                    # 1. Outline: always drawn, colour from the pyauto colour chain
                    color = pyauto_entity_color(entity)
                    ax.plot(*points, alpha=.6, color=color)

                    # 2. Fill / decoration by class
                    if _has_class(entity, "Vehicle_Traffic_Light") or _has_class(entity, "Broken_Light_Sign"):
                        _draw_traffic_light(ax, entity, shape, points)
                    elif _has_class(entity, "Wait_Line"):
                        ax.fill(*points, alpha=.65, color="#4A5568")
                    elif _has_class(entity, "Bikeway_Lane"):
                        ax.fill(*points, alpha=.25, color="red")
                    elif _has_class(entity, "Pedestrian_Crossing"):
                        draw_crosswalk(ax, shape)
                    elif _has_class(entity, "Dynamical_Object"):
                        ax.fill(*points, alpha=.5, color=color)
                        yaw = getattr(entity, "has_yaw", None)
                        if yaw is not None:
                            x_dir = (0.9 * math.cos(math.radians(yaw)))
                            y_dir = (0.9 * math.sin(math.radians(yaw)))
                            ax.arrow(shape.centroid.x, shape.centroid.y, dx=x_dir, dy=y_dir, shape="full",
                                     length_includes_head=True, color="gray", alpha=0.6, head_width=1)
                        _draw_vehicle_lights(ax, entity, shape, frame_idx)

                    # 3. Label for traffic entities (L4)
                    if len(_LABEL_CLASSES.intersection([str(c) for c in entity.INDIRECT_is_a])) > 0:
                        ax.annotate(entity.name, (x + 0.2, y + 0.2), color="black")
        elif len(set([str(c) for c in entity.INDIRECT_is_a]).intersection(_NO_PRINTING_CLASSES)) == 0:
            no_geo_entities.append(entity.name)

    # 4. Centroid markers (pyauto: hover targets of the tooltip plugin)
    ax.plot(centroids_x, centroids_y, "o", color="b", mec="k", markersize=6, mew=1, alpha=.2)

    if no_geo_entities:
        logger.debug(f"Frame {frame_idx}: {len(no_geo_entities)} individuals without geometry: "
                     f"{', '.join(sorted(no_geo_entities))}")

    # 5. HUD: title and 3-state status badge (visible by default unless --no-hud is passed)
    if show_hud:
        time_str = f"Scene {timestamp:.3f} / {max_time:.3f}" if max_time is not None else f"Scene {timestamp:.3f}"
        title_line = f"{scenario_name} | Frame {frame_idx:03d}/{total_frames - 1:03d} | {time_str}"
        ax.set_title(title_line, fontsize=20, fontweight="bold", pad=16, loc="left", color=HUD_COLORS["title"])

        if is_accident:
            status_text = "[COLLISION DETECTED]"
            status_color = HUD_COLORS["accident"]
        elif is_violation:
            status_text = "[RULE VIOLATION]"
            status_color = HUD_COLORS["violation"]
        else:
            status_text = "[NORMAL FLOW]"
            status_color = HUD_COLORS["normal"]

        ax.text(0.99, 0.98, status_text, transform=ax.transAxes, fontsize=16, fontweight="bold",
                color="white", ha="right", va="top",
                bbox=dict(boxstyle="square,pad=0.4", fc=status_color, ec="none"), zorder=12)

    fig.tight_layout()
    output_file.parent.mkdir(parents=True, exist_ok=True)
    # No bbox_inches="tight": every frame must have the same pixel size for the GIF.
    fig.savefig(output_file, dpi=effective_dpi)
    plt.close(fig)


def compile_animated_gif(frame_files: List[Path], gif_output: Path, fps: int = 10):
    """
    Compiles a sequence of rendered PNG frames into an animated GIF.
    """
    if not frame_files:
        logger.warning("No frame files provided to create GIF.")
        return

    images = [Image.open(f) for f in frame_files]
    duration_ms = int(1000.0 / max(1, fps))

    images[0].save(
        gif_output,
        save_all=True,
        append_images=images[1:],
        duration=duration_ms,
        loop=0
    )
    logger.info(f"Animated GIF saved: {gif_output} ({len(images)} frames, {fps} fps)")


def create_overview_collage(initial_frame: Path,
                            critical_frame: Path,
                            overview_output: Path,
                            scenario_name: str,
                            has_accident: bool,
                            accident_frame: Optional[int],
                            has_violation: bool = False,
                            critical_idx: Optional[int] = None):
    """
    Combines initial frame and critical/collision frame into a single side-by-side overview image.
    """
    if not initial_frame.exists() or not critical_frame.exists():
        return

    img1 = Image.open(initial_frame)
    img2 = Image.open(critical_frame)

    # Standardize heights
    target_height = min(img1.height, img2.height)
    w1 = int(img1.width * (target_height / img1.height))
    w2 = int(img2.width * (target_height / img2.height))

    img1_resized = img1.resize((w1, target_height), Image.Resampling.LANCZOS)
    img2_resized = img2.resize((w2, target_height), Image.Resampling.LANCZOS)

    header_height = 80
    total_width = w1 + w2 + 20
    total_height = target_height + header_height

    collage = Image.new("RGB", (total_width, total_height), color=(240, 242, 245))
    collage.paste(img1_resized, (10, header_height))
    collage.paste(img2_resized, (w1 + 20, header_height))

    # Add header text with Matplotlib
    fig, ax = plt.subplots(figsize=(total_width / 100, header_height / 100), dpi=100)
    fig.patch.set_facecolor("#2D3748")
    ax.axis("off")

    if has_accident:
        status_str = f"CRITICAL COLLISION (FRAME {accident_frame})"
        status_col = "#FC8181"
        right_label = f"Collision Frame ({accident_frame})"
    elif has_violation:
        f_lbl = f"FRAME {critical_idx}" if critical_idx is not None else "NO CRASH"
        status_str = f"TRAFFIC RULE VIOLATION — NO CRASH ({f_lbl})"
        status_col = "#F6AD55"
        right_label = f"Peak Violation Frame ({critical_idx})"
    else:
        status_str = "SAFE / COMPLIANT SCENARIO"
        status_col = "#68D391"
        right_label = f"Key Passing Frame ({critical_idx})" if critical_idx is not None else "Final Frame"

    ax.text(0.02, 0.65, f"Scenario: {scenario_name}", fontsize=14, fontweight="bold", color="white", va="center")
    ax.text(0.02, 0.25, f"Status: {status_str}", fontsize=11, fontweight="bold",
            color=status_col, va="center")
    ax.text(0.32, 0.05, f"Left: Initial Frame (t=0.0s)   |   Right: {right_label}",
            fontsize=9, color="#CBD5E0", va="bottom", ha="center")

    plt.tight_layout()
    header_tmp = overview_output.parent / "_header_tmp.png"
    plt.savefig(header_tmp, bbox_inches="tight", facecolor=fig.get_facecolor(), dpi=100)
    plt.close(fig)

    if header_tmp.exists():
        hdr_img = Image.open(header_tmp).resize((total_width, header_height), Image.Resampling.LANCZOS)
        collage.paste(hdr_img, (0, 0))
        header_tmp.unlink()

    collage.save(overview_output)
    logger.info(f"Overview collage saved: {overview_output}")


def _load_optional_metadata(kbs_path: Path) -> Dict[str, Any]:
    """Reads `metadata.json` beside the `.kbs` file when present."""
    meta_file = kbs_path.parent / "metadata.json"
    if meta_file.exists():
        try:
            with open(meta_file, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {}
    return {}


def export_scenario_visuals(kbs_path: Path,
                            output_dir: Optional[Path] = None,
                            hertz: int = 10,
                            fps: int = 10,
                            dpi: int = 150,
                            create_gif: bool = True,
                            create_overview: bool = True,
                            show_hud: bool = True) -> dict:
    """
    Loads .kbs scenario and exports all frames, animated GIF, and overview collage.
    """
    kbs_path = Path(kbs_path).resolve()
    if not kbs_path.exists():
        raise FileNotFoundError(f"Scenario file not found: {kbs_path}")

    scenario_name = kbs_path.stem
    if output_dir is None:
        visuals_dir = kbs_path.parent / "visuals"
    else:
        visuals_dir = Path(output_dir).resolve()

    frames_dir = visuals_dir / "frames"
    frames_dir.mkdir(parents=True, exist_ok=True)

    meta = _load_optional_metadata(kbs_path)
    violation_frames_set: Set[int] = set()
    if isinstance(meta.get("violation_frame_list"), list):
        violation_frames_set.update(int(x) for x in meta["violation_frame_list"])
    elif isinstance(meta.get("violation_frames"), list) and len(meta["violation_frames"]) == 2:
        v0, v1 = int(meta["violation_frames"][0]), int(meta["violation_frames"][1])
        violation_frames_set.update(range(v0, v1 + 1))

    has_violation_meta = bool(meta.get("has_violation", False))
    meta_acc_frame = meta.get("accident_frame", None)

    print(f"\n" + "=" * 65)
    print(f"[*] EXPORTING VISUALS: {scenario_name}")
    print(f"[*] Source KBS: {kbs_path}")
    print(f"[*] Output Directory: {visuals_dir}")
    print(f"=" * 65)

    print(f"[*] Loading scenario from KBS file...")
    scenario = Scenario(file=str(kbs_path), hertz=hertz)
    total_frames = len(scenario)
    print(f"[+] Loaded {total_frames} scenes.")

    # Compute global bounds
    bounds = compute_scenario_bounds(scenario, margin=6.0)

    accident_frame = None
    frame_files = []

    print(f"[*] Rendering frames to PNG...")
    for idx, scene in enumerate(scenario):
        if scene.has_accident() and accident_frame is None:
            accident_frame = idx
        elif meta_acc_frame is not None and idx >= int(meta_acc_frame) and accident_frame is None:
            accident_frame = int(meta_acc_frame)

        force_acc = accident_frame is not None and idx >= accident_frame
        frame_file = frames_dir / f"frame_{idx:03d}.png"
        render_scene(
            scene=scene,
            bounds=bounds,
            output_file=frame_file,
            frame_idx=idx,
            total_frames=total_frames,
            scenario_name=scenario_name,
            dpi=dpi,
            max_time=getattr(scenario, "_max_time", None),
            is_violation=(idx in violation_frames_set),
            force_accident_badge=force_acc,
            show_hud=show_hud,
        )
        frame_files.append(frame_file)

    print(f"[✓] Rendered {len(frame_files)} frame images in {frames_dir}")

    # Compile animated GIF
    gif_file = visuals_dir / "scenario.gif"
    if create_gif:
        compile_animated_gif(frame_files, gif_file, fps=fps)
        print(f"[✓] Created animated GIF: {gif_file}")

    # Create Overview Collage
    overview_file = visuals_dir / "overview.png"
    if create_overview:
        if accident_frame is not None:
            critical_idx = accident_frame
        elif meta.get("critical_frame") is not None:
            critical_idx = min(total_frames - 1, max(0, int(meta["critical_frame"])))
        else:
            critical_idx = total_frames - 1

        create_overview_collage(
            initial_frame=frame_files[0],
            critical_frame=frame_files[critical_idx],
            overview_output=overview_file,
            scenario_name=scenario_name,
            has_accident=(accident_frame is not None),
            accident_frame=accident_frame,
            has_violation=has_violation_meta,
            critical_idx=critical_idx,
        )
        print(f"[✓] Created overview collage: {overview_file}")

    print("=" * 65 + "\n")

    return {
        "scenario_name": scenario_name,
        "total_frames": total_frames,
        "accident_frame": accident_frame,
        "frames_dir": str(frames_dir),
        "gif_file": str(gif_file) if create_gif else None,
        "overview_file": str(overview_file) if create_overview else None
    }


def main():
    parser = argparse.ArgumentParser(
        prog="export_visuals.py",
        description="Headless visual export tool: renders scenario .kbs files into PNG frames, GIF, and overview."
    )
    parser.add_argument(
        "--kbs", "-k",
        type=str,
        default=None,
        help="Path to .kbs scenario file."
    )
    parser.add_argument(
        "--scenario-dir", "-s",
        type=str,
        default=None,
        help="Path to a scenario directory containing a .kbs file."
    )
    parser.add_argument(
        "--all-scenes", "-a",
        action="store_true",
        help="Batch process all scenario folders found in SimGenPipePreparation/scenes/."
    )
    parser.add_argument(
        "--output-dir", "-o",
        type=str,
        default=None,
        help="Custom output directory for visuals (default: <scenario_dir>/visuals)."
    )
    parser.add_argument(
        "--hertz", "-hz",
        type=int,
        default=10,
        help="Scenario frame sampling rate in Hertz. Default: 10."
    )
    parser.add_argument(
        "--fps",
        type=int,
        default=10,
        help="Frame rate for compiled animated GIF. Default: 10."
    )
    parser.add_argument(
        "--dpi",
        type=int,
        default=150,
        help="Resolution DPI for rendered images. Default: 150."
    )
    parser.add_argument(
        "--no-gif",
        action="store_true",
        help="Disable animated GIF compilation."
    )
    parser.add_argument(
        "--no-overview",
        action="store_true",
        help="Disable overview collage creation."
    )
    parser.add_argument(
        "--no-hud",
        action="store_true",
        help="Hide top title bar and top-right status badge (useful for unannotated VLM frames)."
    )

    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s: %(message)s")

    targets = []
    if args.all_scenes:
        scenes_root = PROJECT_ROOT / "SimGenPipePreparation" / "scenes"
        for p in scenes_root.iterdir():
            if p.is_dir():
                kbs_candidates = list(p.glob("*.kbs"))
                if kbs_candidates:
                    targets.append(kbs_candidates[0])
    elif args.scenario_dir:
        sc_dir = Path(args.scenario_dir).resolve()
        kbs_candidates = list(sc_dir.glob("*.kbs"))
        if not kbs_candidates:
            sys.exit(f"Error: No .kbs file found in directory: {sc_dir}")
        targets.append(kbs_candidates[0])
    elif args.kbs:
        targets.append(Path(args.kbs).resolve())
    else:
        # Default fallback: pick first scenario in scenes/ if present
        scenes_root = PROJECT_ROOT / "SimGenPipePreparation" / "scenes"
        found = list(scenes_root.glob("*/*.kbs"))
        if found:
            print(f"[*] No target specified. Defaulting to first found scenario: {found[0].name}")
            targets.append(found[0])
        else:
            sys.exit("Error: Please specify --kbs <file>, --scenario-dir <dir>, or --all-scenes.")

    for kbs_file in targets:
        export_scenario_visuals(
            kbs_path=kbs_file,
            output_dir=Path(args.output_dir) if args.output_dir else None,
            hertz=args.hertz,
            fps=args.fps,
            dpi=args.dpi,
            create_gif=not args.no_gif,
            create_overview=not args.no_overview,
            show_hud=not args.no_hud
        )


if __name__ == "__main__":
    main()
