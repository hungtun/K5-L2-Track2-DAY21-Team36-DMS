"""Unit & integration tests for Team 36 Bonus extensions (Option A: Geometry, Option C: Eye signal).

Covers:
- Protocol compliance & read-only immutability (no mutation of ExtensionContext inputs).
- Official CLI runner: ``python -m dms_lab.student_extensions.run --module ...``
- T06: closed eye (horizontal + curved arch + rounding jitter) & closed lips -> 0 false crossings.
- T07: swapped point IDs creating proper crossings (open eye, adjacent lid swap, outer/inner lips).
- T08: inner lip point strictly outside outer lip (including tiny 0.35x & large 2.8x faces).
- Similarity invariance: uniform scaling (0.25x..4.0x), translation, and head roll (+-20 deg).
- T18: EAR mapping matches ``config/skeleton50.yaml``; non-visible/missing/zero-denom -> None.
- T19: PERCLOS proxy coverage gate (< 80% -> status="insufficient", perclos_proxy=None);
       exact 80% boundary -> ok_proxy; 16 s clip marked short-window proxy (not 60 s PERCLOS).

Run from repo root:
    python -m pytest submission/bonus/test_bonus.py -v
"""
from __future__ import annotations

import copy
import json
import math
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from dms_lab.config import load_config
from dms_lab.student_extensions.protocol import Extension, ExtensionContext
from submission.bonus import eye_signal_checker as esc
from submission.bonus import geometry_checker as gc

CFG = load_config(REPO_ROOT / "config" / "lab.yaml")
FACE_TRUTHS = json.loads((REPO_ROOT / "tests" / "data" / "face_truths.json").read_text(encoding="utf-8"))["faces"]


# --------------------------------------------------------------------------- helpers
def _base_face(key: str = "") -> tuple[dict[int, list], list[float], dict]:
    f = copy.deepcopy(FACE_TRUTHS[key])
    pts = {int(k): list(v) for k, v in f["landmarks"].items()}
    return pts, list(f["box"]), dict(f["states"])


def _transform_face(
    pts: dict[int, list],
    box: list[float],
    *,
    scale: float = 1.0,
    angle_deg: float = 0.0,
    tx: float = 0.0,
    ty: float = 0.0,
) -> tuple[dict[int, list], list[float]]:
    cx = 0.5 * (box[0] + box[2])
    cy = 0.5 * (box[1] + box[3])
    rad = math.radians(angle_deg)
    ca, sa = math.cos(rad), math.sin(rad)

    def xform(x: float, y: float) -> tuple[float, float]:
        dx, dy = (x - cx) * scale, (y - cy) * scale
        return cx + tx + dx * ca - dy * sa, cy + ty + dx * sa + dy * ca

    out_pts = {}
    for pid, (x, y, vis, reason) in pts.items():
        nx, ny = xform(x, y)
        out_pts[pid] = [nx, ny, vis, reason]

    corners = [xform(box[0], box[1]), xform(box[2], box[1]), xform(box[2], box[3]), xform(box[0], box[3])]
    xs = [c[0] for c in corners]
    ys = [c[1] for c in corners]
    return out_pts, [min(xs), min(ys), max(xs), max(ys)]


def _make_ctx(
    pts: dict[int, list] | None = None,
    box: list[float] | None = None,
    *,
    clip_id: str = "t01",
    frame: int = 10,
    states: list[dict] | None = None,
    events: list[dict] | None = None,
    group_id: str = "1",
    role: str = "driver",
) -> ExtensionContext:
    p2s = CFG.point_to_skeleton
    lm_rows: list[dict] = []
    face_rows: list[dict] = []
    if pts is not None:
        for pid in sorted(pts):
            x, y, vis, reason = pts[pid]
            lm_rows.append({
                "clip_id": clip_id,
                "source_frame": str(frame),
                "face_uid": f"{clip_id}-drv",
                "role": role,
                "group_id": group_id,
                "skeleton": p2s[pid],
                "point_id": str(pid),
                "x": "" if vis == "outside" else str(x),
                "y": "" if vis == "outside" else str(y),
                "visibility": vis,
                "visibility_reason": reason,
                "source_object_id": f"0:{pid}",
                "image_name": f"{clip_id}_f{frame:05d}.png",
                "task_id": "1",
                "width": "1920",
                "height": "1080",
            })
    if box is not None:
        face_rows.append({
            "clip_id": clip_id,
            "source_frame": str(frame),
            "image_name": f"{clip_id}_f{frame:05d}.png",
            "face_uid": f"{clip_id}-drv",
            "role": role,
            "group_id": group_id,
            "x1": str(box[0]),
            "y1": str(box[1]),
            "x2": str(box[2]),
            "y2": str(box[3]),
            "width": "1920",
            "height": "1080",
            "n_boxes": "1",
            "task_id": "1",
            "source_object_id": "0:0",
        })
    return ExtensionContext(
        work_dir=REPO_ROOT / "work",
        cfg=CFG,
        states=states or [],
        landmarks=lm_rows,
        faces=face_rows,
        events=events or [],
    )


def _state_row(clip_id: str, frame: int, *, eye_left: str = "open", eye_right: str = "open", eye: str = "open", visible: str = "1") -> dict:
    return {
        "clip_id": clip_id,
        "driver_id": "drv-test",
        "task_frame": str(frame),
        "source_frame": str(frame),
        "pts_ms": f"{frame * 1000 / 30:.3f}",
        "end_pts_ms": f"{(frame + 1) * 1000 / 30:.3f}",
        "visible_track": visible,
        "obs": "observed" if visible == "1" else "outside",
        "explicit": "0",
        "eye_left": eye_left,
        "eye_right": eye_right,
        "eye": eye,
        "mouth": "closed",
        "head": "front",
        "gaze": "road",
        "review_reason": "none",
        "can_review": "false",
        "yawn_event": "false",
        "eyes_closed_event": "false",
        "phone_event": "false",
    }


def _close_eye(pts: dict[int, list], side: str = "left", *, arch_px: float = 0.0, jitter_px: float = 0.0) -> None:
    if side == "left":
        y0 = pts[14][1]
        for up, lo, w in ((15, 21, 0.7), (16, 20, 1.0), (17, 19, 0.7)):
            pts[up][1] = y0 + arch_px * w
            pts[lo][1] = y0 + arch_px * w + jitter_px
    else:
        y0 = pts[22][1]
        for up, lo, w in ((23, 29, 0.7), (24, 28, 1.0), (25, 27, 0.7)):
            pts[up][1] = y0 + arch_px * w
            pts[lo][1] = y0 + arch_px * w + jitter_px


# --------------------------------------------------------------------------- Protocol & Immutability
def test_protocol_and_rule_prefix():
    for ext in (gc.EXTENSION, esc.EXTENSION):
        assert isinstance(ext, Extension)
        assert ext.rule_ids
        assert all(r.startswith("X_") for r in ext.rule_ids)


def test_extensions_are_strictly_read_only():
    pts, box, _ = _base_face()
    states = [_state_row("t01", f) for f in range(30)]
    ctx = _make_ctx(pts, box, frame=10, states=states)
    snap_st = copy.deepcopy(ctx.states)
    snap_lm = copy.deepcopy(ctx.landmarks)
    snap_fc = copy.deepcopy(ctx.faces)
    snap_ev = copy.deepcopy(ctx.events)

    gc.EXTENSION.run(ctx)
    esc.EXTENSION.run(ctx)

    assert ctx.states == snap_st
    assert ctx.landmarks == snap_lm
    assert ctx.faces == snap_fc
    assert ctx.events == snap_ev


# --------------------------------------------------------------------------- Option A: Geometry
def test_geom_clean_face_has_zero_flags():
    pts, box, _ = _base_face()
    issues = gc.EXTENSION.run(_make_ctx(pts, box))
    assert issues == []


def test_geom_t06_closed_eye_and_closed_lips_no_false_positive():
    # Horizontal collapse + curved arch + tiny rounding jitter + collinear closed lips
    for arch, jitter in ((0.0, 0.0), (2.5, 0.0), (2.0, 1e-4)):
        pts, box, _ = _base_face()
        _close_eye(pts, "left", arch_px=arch, jitter_px=jitter)
        _close_eye(pts, "right", arch_px=arch, jitter_px=jitter)
        issues = gc.EXTENSION.run(_make_ctx(pts, box))
        assert [i for i in issues if i.rule_id == "X_GEOM_EDGE_CROSSING"] == []
        assert issues == []


def test_geom_t06_mask_occluded_no_false_positive():
    pts, box, _ = _base_face("mask=True")
    issues = gc.EXTENSION.run(_make_ctx(pts, box))
    assert issues == []


@pytest.mark.parametrize("a,b,cluster", [
    (15, 21, "mattrai"),
    (15, 16, "mattrai"),
    (23, 27, "matphai"),
    (32, 39, "moingoai"),
])
def test_geom_t07_swapped_ids_trigger_crossing(a: int, b: int, cluster: str):
    pts, box, _ = _base_face()
    pts[a][:2], pts[b][:2] = pts[b][:2], pts[a][:2]
    issues = gc.EXTENSION.run(_make_ctx(pts, box))
    crossings = [i for i in issues if i.rule_id == "X_GEOM_EDGE_CROSSING" and i.field == cluster]
    assert len(crossings) == 1


@pytest.mark.parametrize("scale", [0.25, 0.35, 1.0, 2.8, 4.0])
def test_geom_scale_invariance_valid_and_invalid(scale: float):
    # Valid closed-lip face stays 0 flags across 16x scale range
    pts, box, _ = _base_face()
    pts_s, box_s = _transform_face(pts, box, scale=scale, tx=100.0, ty=50.0)
    assert gc.EXTENSION.run(_make_ctx(pts_s, box_s)) == []

    # Invalid crossing stays caught across 16x scale range
    pts_bad = copy.deepcopy(pts)
    pts_bad[15][:2], pts_bad[21][:2] = pts_bad[21][:2], pts_bad[15][:2]
    pts_bad_s, box_bad_s = _transform_face(pts_bad, box, scale=scale, tx=100.0, ty=50.0)
    rules = {i.rule_id for i in gc.EXTENSION.run(_make_ctx(pts_bad_s, box_bad_s))}
    assert "X_GEOM_EDGE_CROSSING" in rules


@pytest.mark.parametrize("angle", [-25.0, -12.0, 12.0, 25.0])
def test_geom_rotation_invariance(angle: float):
    pts, box, _ = _base_face()
    pts_r, box_r = _transform_face(pts, box, angle_deg=angle)
    assert gc.EXTENSION.run(_make_ctx(pts_r, box_r)) == []


def test_geom_t08_inner_lip_outside_outer_lip_scaled():
    # Move p44 outside upper outer lip by 0.05 * IOD (~2.2 px at 0.35x scale — would fool a fixed 5px check!)
    pts, box, _ = _base_face()
    pts[44][1] = pts[33][1] - 6.5  # ~0.052 * 126 px above upper outer lip
    for scale in (0.35, 1.0, 2.8):
        ps, bs = _transform_face(pts, box, scale=scale)
        issues = gc.EXTENSION.run(_make_ctx(ps, bs))
        hits = [i for i in issues if i.rule_id == "X_GEOM_INNER_OUTSIDE_OUTER" and str(i.point_id) == "44"]
        assert len(hits) == 1


def test_geom_open_chain_and_mirror_swap():
    pts, box, _ = _base_face()
    pts[1][:2], pts[2][:2] = pts[2][:2], pts[1][:2]
    issues = gc.EXTENSION.run(_make_ctx(pts, box))
    assert any(i.rule_id == "X_GEOM_ORDER_REVERSAL" and i.field == "longmaytrai" for i in issues)

    # Full left/right eye mirror swap
    pts2, box2, _ = _base_face()
    for l_id, r_id in zip(range(14, 22), range(22, 30)):
        pts2[l_id][:2], pts2[r_id][:2] = pts2[r_id][:2], pts2[l_id][:2]
    issues2 = gc.EXTENSION.run(_make_ctx(pts2, box2))
    assert any(i.rule_id == "X_GEOM_ORDER_REVERSAL" and i.field == "mattrai/matphai" for i in issues2)


def test_geom_fallback_scale_without_iod():
    pts, box, _ = _base_face()
    pts[14][2] = "outside"
    pts[14][3] = "hand"
    pts[44][1] = pts[33][1] - 8.0
    issues = gc.EXTENSION.run(_make_ctx(pts, box))
    assert any(i.rule_id == "X_GEOM_INNER_OUTSIDE_OUTER" for i in issues)


# --------------------------------------------------------------------------- Option C: Eye signal (EAR & PERCLOS)
def test_ear_t18_matches_schema_and_handles_invalid():
    pts, box, _ = _base_face()
    ear_left_spec = CFG.skeleton_raw["ear"]["left"]
    rows = {pid: {"x": v[0], "y": v[1], "visibility": v[2]} for pid, v in pts.items()}
    diag = math.hypot(box[2] - box[0], box[3] - box[1])

    # Open reference eye: (13.5 + 13.5) / (2 * 42.0) = 27 / 84 = 0.321428...
    r_open = esc.compute_ear(rows, ear_left_spec, side="left", face_diag_px=diag)
    assert r_open.value == pytest.approx(27.0 / 84.0, abs=1e-6)
    assert r_open.reason == "ok"

    # Closed eye -> EAR = 0.0 (still valid!)
    pts_c, _, _ = _base_face()
    _close_eye(pts_c, "left")
    rows_c = {pid: {"x": v[0], "y": v[1], "visibility": v[2]} for pid, v in pts_c.items()}
    r_closed = esc.compute_ear(rows_c, ear_left_spec, side="left", face_diag_px=diag)
    assert r_closed.value == pytest.approx(0.0, abs=1e-9)

    # Non-visible (occluded or outside) -> None
    for bad_vis in ("occluded", "outside"):
        rows_occ = copy.deepcopy(rows)
        rows_occ[15]["visibility"] = bad_vis
        res = esc.compute_ear(rows_occ, ear_left_spec, side="left", face_diag_px=diag)
        assert res.value is None
        assert res.reason.startswith("non_visible:")

    # Missing point -> None
    rows_miss = copy.deepcopy(rows)
    del rows_miss[19]
    assert esc.compute_ear(rows_miss, ear_left_spec, side="left", face_diag_px=diag).value is None

    # Zero / collapsed corner denominator -> None
    rows_zero = copy.deepcopy(rows)
    rows_zero[18]["x"] = rows_zero[14]["x"]
    rows_zero[18]["y"] = rows_zero[14]["y"]
    r_zero = esc.compute_ear(rows_zero, ear_left_spec, side="left", face_diag_px=diag)
    assert r_zero.value is None and r_zero.reason == "small_denom"

    rows_tiny = copy.deepcopy(rows)
    rows_tiny[18]["x"] = rows_tiny[14]["x"] + 2.0  # << 0.03 * 356 = 10.7 px
    r_tiny = esc.compute_ear(rows_tiny, ear_left_spec, side="left", face_diag_px=diag)
    assert r_tiny.value is None and r_tiny.reason == "small_denom"


def test_ear_checker_flags_conflicts_and_asymmetry():
    pts, box, _ = _base_face()
    # Wide open eye landmarks labeled closed -> conflict
    states = [_state_row("t01", f, eye_left="closed", eye_right="open", eye="unknown") if f == 10 else _state_row("t01", f) for f in range(30)]
    issues = esc.EXTENSION.run(_make_ctx(pts, box, frame=10, states=states))
    assert any(i.rule_id == "X_EYE_EAR_STATE_CONFLICT" and i.field == "eye_left" for i in issues)

    # Occluded eye does NOT emit spurious EAR_INVALID or EAR_STATE_CONFLICT
    pts_occ, _, _ = _base_face()
    pts_occ[15][2] = "occluded"
    pts_occ[15][3] = "hand"
    issues_occ = esc.EXTENSION.run(_make_ctx(pts_occ, box, frame=10, states=states))
    assert not any(i.field == "eye_left" for i in issues_occ)

    # Both labeled open while left is open (0.321) and right is closed (0.0) -> conflict + asymmetry
    pts_wink, _, _ = _base_face()
    _close_eye(pts_wink, "right")
    states_open = [_state_row("t01", f) for f in range(30)]
    issues_wink = esc.EXTENSION.run(_make_ctx(pts_wink, box, frame=10, states=states_open))
    rules = {i.rule_id for i in issues_wink}
    assert "X_EYE_EAR_STATE_CONFLICT" in rules
    assert "X_EYE_EAR_ASYMMETRY" in rules

    # Degenerate visible corners -> X_EYE_EAR_INVALID
    pts_deg, _, _ = _base_face()
    pts_deg[18][:2] = pts_deg[14][:2]
    issues_deg = esc.EXTENSION.run(_make_ctx(pts_deg, box, frame=10, states=states_open))
    assert any(i.rule_id == "X_EYE_EAR_INVALID" and i.field == "eye_left" for i in issues_deg)


def test_perclos_t19_coverage_gate_and_short_window_note():
    # 383/480 = 79.79% < 80% -> insufficient (None)
    rows_low = [_state_row("c1", f) if f < 383 else _state_row("c1", f, eye="occluded") for f in range(480)]
    r_low = esc.compute_perclos_proxy("c1", rows_low, fps=30.0)
    assert r_low.status == "insufficient"
    assert r_low.perclos_proxy is None
    assert r_low.is_short_window is True

    # 384/480 = exact 80.0% -> ok_proxy, flagged as short-window (< 60 s)
    rows_ok = [_state_row("c1", f, eye="closed") if f < 48 else (_state_row("c1", f) if f < 384 else _state_row("c1", f, visible="0")) for f in range(480)]
    r_ok = esc.compute_perclos_proxy("c1", rows_ok, fps=30.0)
    assert r_ok.status == "ok_proxy"
    assert r_ok.coverage == pytest.approx(0.80)
    assert r_ok.perclos_proxy == pytest.approx(48 / 384)
    assert r_ok.is_short_window is True
    assert "60 s" in r_ok.note

    # High PERCLOS proxy (20%) with 0 confirmed eyes_closed events -> X_EYE_PERCLOS_EVENT_MISMATCH
    rows_hi = [_state_row("c1", f, eye="closed") if f < 96 else _state_row("c1", f) for f in range(480)]
    issues_no_ev = esc.EXTENSION.run(_make_ctx(states=rows_hi, events=[]))
    assert any(i.rule_id == "X_EYE_PERCLOS_EVENT_MISMATCH" for i in issues_no_ev)

    # Same clip WITH a confirmed eyes_closed event -> 0 flags
    ev = [{"clip_id": "c1", "event": "eyes_closed", "status": "confirmed", "start": "0", "end": "95"}]
    assert esc.EXTENSION.run(_make_ctx(states=rows_hi, events=ev)) == []


# --------------------------------------------------------------------------- Official CLI Runner
@pytest.mark.parametrize("module_name", [
    "submission.bonus.geometry_checker",
    "submission.bonus.eye_signal_checker",
])
def test_official_cli_runner_on_public_clean_fixture(tmp_path: Path, module_name: str):
    work_dir = tmp_path / "work_clean"
    out_dir = tmp_path / "report"
    r1 = subprocess.run(
        [sys.executable, "-m", "dms_lab", "normalize",
         "--input", str(REPO_ROOT / "fixtures/public/clean"),
         "--manifest", str(REPO_ROOT / "fixtures/public/manifest"),
         "--out", str(work_dir)],
        cwd=REPO_ROOT, capture_output=True, text=True,
    )
    assert r1.returncode == 0, r1.stderr

    r2 = subprocess.run(
        [sys.executable, "-m", "dms_lab.student_extensions.run",
         "--module", module_name,
         "--input", str(work_dir),
         "--out", str(out_dir)],
        cwd=REPO_ROOT, capture_output=True, text=True,
    )
    assert r2.returncode == 0, r2.stderr
    assert (out_dir / "summary.json").is_file()
    assert (out_dir / "issues.csv").is_file()
    assert (out_dir / "report.html").is_file()
