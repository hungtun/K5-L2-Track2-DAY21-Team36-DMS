#!/usr/bin/env python3
"""Reproducible experiment & ablation runner for Team 36 Bonus extensions (Option A & Option C).

Evaluates:
1. Bonus A (GeometryChecker) vs Naive Fixed-Pixel / Non-Strict Intersection baseline across 28 cases
   (14 valid including T06 closed eye/lips, multi-scale 0.35x/1.0x/2.8x, +-20 deg roll, masked face,
   and 1 hard negative sparse-polygon pout; 14 seeded defects including T07 crossings, T08 inner-lip
   outside outer-lip, open-chain swaps, mirror swap, and 1 hard positive sub-margin 0.010*S overshoot).
2. Bonus C (EyeSignalChecker) vs Naive Ungated EAR/PERCLOS baseline across 24 cases
   (12 valid + 12 defect, including T18 occluded/outside/zero-denom EAR, T19 coverage < 80% vs 80%,
   short-blink high-PERCLOS hard negative, narrow-eye hard negative, and guard-band hard positive),
   plus EAR threshold sensitivity sweep.
3. Official CLI execution (``python -m dms_lab.student_extensions.run``) on public repo fixtures
   (``fixtures/public/clean``, ``fixtures/public/corrupt``) and offline demo fixtures
   (``demo/offline/exports/before``, ``demo/offline/exports/after``).

Usage (from repo root):
    python submission/bonus/run_experiments.py
"""
from __future__ import annotations

import copy
import json
import math
import subprocess
import sys
import tempfile
import time
from dataclasses import dataclass
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from dms_lab.config import load_config
from dms_lab.student_extensions.protocol import ExtensionContext
from submission.bonus import eye_signal_checker as esc
from submission.bonus import geometry_checker as gc

CFG = load_config(REPO_ROOT / "config" / "lab.yaml")
FACE_TRUTHS = json.loads((REPO_ROOT / "tests" / "data" / "face_truths.json").read_text(encoding="utf-8"))["faces"]
OUT_DIR = Path(__file__).resolve().parent / "results"


# --------------------------------------------------------------------------- helpers
@dataclass
class BenchCase:
    case_id: str
    description: str
    expected_flag: bool
    category: str
    ctx: ExtensionContext


def _base_face(key: str = "") -> tuple[dict[int, list], list[float]]:
    f = copy.deepcopy(FACE_TRUTHS[key])
    return {int(k): list(v) for k, v in f["landmarks"].items()}, list(f["box"])


def _xform(pts: dict[int, list], box: list[float], *, scale: float = 1.0, angle_deg: float = 0.0) -> tuple[dict[int, list], list[float]]:
    cx, cy = 0.5 * (box[0] + box[2]), 0.5 * (box[1] + box[3])
    rad = math.radians(angle_deg)
    ca, sa = math.cos(rad), math.sin(rad)

    def f(x: float, y: float) -> tuple[float, float]:
        dx, dy = (x - cx) * scale, (y - cy) * scale
        return cx + dx * ca - dy * sa, cy + dx * sa + dy * ca

    out = {pid: [*f(x, y), vis, r] for pid, (x, y, vis, r) in pts.items()}
    cs = [f(box[0], box[1]), f(box[2], box[1]), f(box[2], box[3]), f(box[0], box[3])]
    return out, [min(c[0] for c in cs), min(c[1] for c in cs), max(c[0] for c in cs), max(c[1] for c in cs)]


def _set_eye_ear(pts: dict[int, list], side: str, target_ear: float) -> None:
    """Adjust vertical eyelid distances of reference face to hit an exact target EAR."""
    if side == "left":
        c0, c1 = 14, 18
        pairs = ((15, 21), (16, 20), (17, 19))
    else:
        c0, c1 = 22, 26
        pairs = ((23, 29), (24, 28), (25, 27))
    y0 = 0.5 * (pts[c0][1] + pts[c1][1])
    w = abs(pts[c1][0] - pts[c0][0])
    # For target EAR = (h1 + h2) / (2 * w) with h1 == h2 == h -> h = target_ear * w
    half_h = 0.5 * target_ear * w
    for up, lo in pairs:
        boost = 1.12 if up in (16, 24) else 1.0
        pts[up][1] = y0 - half_h * boost
        pts[lo][1] = y0 + half_h * boost


def _open_mouth(pts: dict[int, list], amount_px: float = 14.0) -> None:
    for pid, w in ((31, 0.4), (32, 0.8), (33, 1.0), (34, 0.8), (35, 0.4)):
        pts[pid][1] -= amount_px * 0.4 * w
    for pid, w in ((41, 0.4), (40, 0.8), (39, 1.0), (38, 0.8), (37, 0.4)):
        pts[pid][1] += amount_px * 0.9 * w
    for pid, w in ((43, 0.6), (44, 1.0), (45, 0.6)):
        pts[pid][1] -= amount_px * 0.15 * w
    for pid, w in ((49, 0.6), (48, 1.0), (47, 0.6)):
        pts[pid][1] += amount_px * 0.55 * w


def _state_row(clip_id: str, frame: int, *, eye_left: str = "open", eye_right: str = "open", eye: str = "open", visible: str = "1") -> dict:
    return {
        "clip_id": clip_id, "driver_id": "drv-exp",
        "task_frame": str(frame), "source_frame": str(frame),
        "pts_ms": f"{frame * 1000 / 30:.3f}", "end_pts_ms": f"{(frame + 1) * 1000 / 30:.3f}",
        "visible_track": visible, "obs": "observed" if visible == "1" else "outside", "explicit": "0",
        "eye_left": eye_left, "eye_right": eye_right, "eye": eye,
        "mouth": "closed", "head": "front", "gaze": "road",
        "review_reason": "none", "can_review": "false",
        "yawn_event": "false", "eyes_closed_event": "false", "phone_event": "false",
    }


def _ctx(
    cid: str,
    pts: dict[int, list] | None = None,
    box: list[float] | None = None,
    frame: int = 10,
    states: list[dict] | None = None,
    events: list[dict] | None = None,
) -> ExtensionContext:
    p2s = CFG.point_to_skeleton
    lms = []
    if pts is not None:
        for pid in sorted(pts):
            x, y, vis, r = pts[pid]
            lms.append({
                "clip_id": cid, "source_frame": str(frame), "face_uid": f"{cid}-drv",
                "role": "driver", "group_id": "1", "skeleton": p2s[pid], "point_id": str(pid),
                "x": "" if vis == "outside" else str(x), "y": "" if vis == "outside" else str(y),
                "visibility": vis, "visibility_reason": r, "source_object_id": f"0:{pid}",
                "image_name": f"{cid}_f{frame:05d}.png", "task_id": "1", "width": "2560", "height": "1440",
            })
    fcs = []
    if box is not None:
        fcs.append({
            "clip_id": cid, "source_frame": str(frame), "image_name": f"{cid}_f{frame:05d}.png",
            "face_uid": f"{cid}-drv", "role": "driver", "group_id": "1",
            "x1": str(box[0]), "y1": str(box[1]), "x2": str(box[2]), "y2": str(box[3]),
            "width": "2560", "height": "1440", "n_boxes": "1", "task_id": "1", "source_object_id": "0:0",
        })
    return ExtensionContext(REPO_ROOT / "work", CFG, states or [], lms, fcs, events or [])


def _score(cases: list[BenchCase], predict_fn) -> dict:
    tp = fp = fn = tn = 0
    fp_cases, fn_cases = [], []
    t0 = time.perf_counter()
    for c in cases:
        flagged, rules = predict_fn(c.ctx)
        if c.expected_flag and flagged:
            tp += 1
        elif not c.expected_flag and flagged:
            fp += 1
            fp_cases.append({"case_id": c.case_id, "category": c.category, "description": c.description, "rules": rules})
        elif c.expected_flag and not flagged:
            fn += 1
            fn_cases.append({"case_id": c.case_id, "category": c.category, "description": c.description})
        else:
            tn += 1
    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    prec = tp / (tp + fp) if (tp + fp) else 0.0
    rec = tp / (tp + fn) if (tp + fn) else 0.0
    f1 = 2 * prec * rec / (prec + rec) if (prec + rec) else 0.0
    return {
        "n_cases": len(cases),
        "n_positive": tp + fn,
        "n_negative": tn + fp,
        "tp": tp, "fp": fp, "fn": fn, "tn": tn,
        "precision": round(prec, 4),
        "recall": round(rec, 4),
        "f1": round(f1, 4),
        "runtime_ms": round(elapsed_ms, 3),
        "fp_cases": fp_cases,
        "fn_cases": fn_cases,
    }


# --------------------------------------------------------------------------- Naive baselines (for ablation)
def _naive_geom_predict(ctx: ExtensionContext) -> tuple[bool, list[str]]:
    """Naive baseline: non-strict intersection (flags touching/collinear closed eyes!) + fixed 5px inner-lip margin."""
    pts = {}
    for r in ctx.landmarks:
        if r["visibility"] == "outside" or r["x"] == "":
            continue
        pts[int(r["point_id"])] = (float(r["x"]), float(r["y"]))
    rules = []
    # Non-strict segment intersection (o1*o2 <= 0 and o3*o4 <= 0)
    for sk_name, sk in ctx.cfg.skeletons.items():
        if not sk.closed:
            continue
        ids = list(sk.ids)
        edges = [(ids[i], ids[(i + 1) % len(ids)]) for i in range(len(ids)) if ids[i] in pts and ids[(i + 1) % len(ids)] in pts]
        hit = False
        for i in range(len(edges)):
            a, b = edges[i]
            for j in range(i + 1, len(edges)):
                c, d = edges[j]
                if a in (c, d) or b in (c, d):
                    continue
                p1, p2, p3, p4 = pts[a], pts[b], pts[c], pts[d]
                if max(p1[0], p2[0]) < min(p3[0], p4[0]) or max(p3[0], p4[0]) < min(p1[0], p2[0]):
                    continue
                if max(p1[1], p2[1]) < min(p3[1], p4[1]) or max(p3[1], p4[1]) < min(p1[1], p2[1]):
                    continue
                o1, o2 = gc.cross2d(p1, p2, p3), gc.cross2d(p1, p2, p4)
                o3, o4 = gc.cross2d(p3, p4, p1), gc.cross2d(p3, p4, p2)
                if o1 * o2 <= 0 and o3 * o4 <= 0:
                    hit = True
                    break
            if hit:
                break
        if hit:
            rules.append(f"NAIVE_CROSS:{sk_name}")
    # Fixed 5.0 px margin for inner-outside-outer
    outer_ids = list(ctx.cfg.skeletons["moingoai"].ids)
    if all(i in pts for i in outer_ids):
        poly = [pts[i] for i in outer_ids]
        for pid in ctx.cfg.skeletons["moitrong"].ids:
            if pid in pts and not gc.point_in_polygon(pts[pid], poly):
                if gc.point_to_polygon_distance(pts[pid], poly) > 5.0:
                    rules.append(f"NAIVE_OUTSIDE:p{pid}")
                    break
    return bool(rules), rules


def _naive_eye_predict(ctx: ExtensionContext) -> tuple[bool, list[str]]:
    """Naive baseline: ignores occluded visibility, ignores small-denom diag ratio, ignores PERCLOS 80% coverage gate."""
    rules = []
    ear_cfg = ctx.cfg.skeleton_raw["ear"]
    st_idx = {(r["clip_id"], r["source_frame"]): r for r in ctx.states}
    pts = {int(r["point_id"]): (float(r["x"]), float(r["y"])) for r in ctx.landmarks if r["x"] != "" and r["y"] != ""}
    if ctx.landmarks:
        cid, sf = ctx.landmarks[0]["clip_id"], ctx.landmarks[0]["source_frame"]
        st = st_idx.get((cid, sf))
        if st:
            for side in ("left", "right"):
                sp = ear_cfg[side]
                c0, c1 = sp["corners"]
                p_list = sp["pairs"]
                ids = [c0, c1, p_list[0][0], p_list[0][1], p_list[1][0], p_list[1][1]]
                if all(i in pts for i in ids):
                    denom = math.hypot(pts[c1][0] - pts[c0][0], pts[c1][1] - pts[c0][1])
                    if denom > 1e-9:
                        ear = (math.hypot(pts[p_list[0][1]][0] - pts[p_list[0][0]][0], pts[p_list[0][1]][1] - pts[p_list[0][0]][1])
                               + math.hypot(pts[p_list[1][1]][0] - pts[p_list[1][0]][0], pts[p_list[1][1]][1] - pts[p_list[1][0]][1])) / (2 * denom)
                        lab = st[f"eye_{side}"]
                        if (lab == "open" and ear <= 0.14) or (lab == "closed" and ear >= 0.20):
                            rules.append(f"NAIVE_EAR:{side}")
    if ctx.states:
        valid = [r for r in ctx.states if r["visible_track"] == "1" and r["eye"] in ("open", "half", "closed")]
        if valid:
            p = sum(1 for r in valid if r["eye"] == "closed") / len(valid)
            has_ev = any(e.get("event") == "eyes_closed" and e.get("status") == "confirmed" for e in ctx.events)
            if p >= 0.15 and not has_ev:
                rules.append("NAIVE_PERCLOS_MISMATCH")
    return bool(rules), rules


# --------------------------------------------------------------------------- Benchmark builders
def build_geom_benchmark() -> list[BenchCase]:
    cases: list[BenchCase] = []

    def add(cid: str, desc: str, exp: bool, cat: str, pts: dict[int, list], box: list[float]) -> None:
        cases.append(BenchCase(cid, desc, exp, cat, _ctx(cid, pts, box)))

    # --- 14 VALID cases ---
    p, b = _base_face()
    add("GA-V01", "Reference frontal open face (1.0x)", False, "valid_frontal", p, b)

    p, b = _base_face()
    _set_eye_ear(p, "left", 0.0); _set_eye_ear(p, "right", 0.0)
    add("GA-V02", "T06: closed eyes (exact horizontal collinear collapse)", False, "valid_closed_eye", p, b)

    p, b = _base_face()
    for up, lo, dy in ((15, 21, 1.8), (16, 20, 2.6), (17, 19, 1.8), (23, 29, 1.8), (24, 28, 2.6), (25, 27, 1.8)):
        y0 = p[14][1]
        p[up][1] = p[lo][1] = y0 + dy
    add("GA-V03", "T06: closed eyes (curved arch, coincident vertices)", False, "valid_closed_eye", p, b)

    p, b = _base_face()
    _set_eye_ear(p, "left", 0.0); p[20][1] += 1e-4; p[21][1] -= 1e-4
    add("GA-V04", "T06: closed eye with tiny 1e-4 px XML rounding noise", False, "valid_closed_eye", p, b)

    p, b = _base_face()
    for pid in range(30, 42):
        p[pid][1] = 320.9
    add("GA-V05", "T06: tightly flat closed outer & inner lips (all collinear)", False, "valid_closed_lip", p, b)

    p, b = _base_face()
    _open_mouth(p, 18.0)
    add("GA-V06", "Wide-open yawn mouth (inner well inside outer)", False, "valid_yawn", p, b)

    for tag, sc in (("GA-V07", 0.35), ("GA-V08", 1.0), ("GA-V09", 2.8)):
        p, b = _base_face()
        p[44][1] = p[33][1] - 1.2  # 0.0095*S thin-lip boundary touch/micro-jitter
        ps, bs = _xform(p, b, scale=sc)
        add(tag, f"Thin lip touching outer boundary ({sc}x scale, 0.0095*S)", False, "valid_scale", ps, bs)

    p, b = _base_face(); ps, bs = _xform(p, b, scale=0.35)
    add("GA-V10", "Tiny distant face (0.35x, IOD=44.1px)", False, "valid_scale", ps, bs)

    p, b = _base_face(); ps, bs = _xform(p, b, scale=2.8)
    add("GA-V11", "Large 4K close-up face (2.8x, IOD=352.8px)", False, "valid_scale", ps, bs)

    p, b = _base_face(); ps, bs = _xform(p, b, angle_deg=20.0)
    add("GA-V12", "Head roll +20 deg (rotation invariance)", False, "valid_rotation", ps, bs)

    p, b = _base_face("mask=True")
    add("GA-V13", "Mask occlusion (mouth all outside, lower nose occluded)", False, "valid_occluded", p, b)

    # Hard negative (realistic FP): strong curved lip pout / sparse 12-pt discretization overshoot of 0.020*S
    p, b = _base_face()
    p[44][1] = p[33][1] - 2.6  # 0.0206*S (barely above 0.015*S margin)
    add("GA-V14", "Hard negative: thin curved pout (0.0206*S chord discretization)", False, "hard_negative", p, b)

    # --- 14 DEFECT cases ---
    p, b = _base_face(); p[15][:2], p[21][:2] = p[21][:2], p[15][:2]
    add("GA-D01", "T07: swap p15<->p21 in mattrai (bow-tie crossing)", True, "crossing", p, b)

    p, b = _base_face(); p[23][:2], p[27][:2] = p[27][:2], p[23][:2]
    add("GA-D02", "T07: swap p23<->p27 in matphai (diagonal crossing)", True, "crossing", p, b)

    p, b = _base_face(); p[15][:2], p[16][:2] = p[16][:2], p[15][:2]
    add("GA-D03", "T07: adjacent swap p15<->p16 in mattrai upper lid", True, "crossing", p, b)

    p, b = _base_face(); p[32][:2], p[39][:2] = p[39][:2], p[32][:2]
    add("GA-D04", "T07: swap p32<->p39 in moingoai (hourglass mouth)", True, "crossing", p, b)

    p, b = _base_face(); _open_mouth(p, 16.0); p[43][:2], p[49][:2] = p[49][:2], p[43][:2]
    add("GA-D05", "T07: swap p43<->p49 in open moitrong", True, "crossing", p, b)

    p, b = _base_face(); p[15][:2], p[21][:2] = p[21][:2], p[15][:2]; ps, bs = _xform(p, b, scale=0.35)
    add("GA-D06", "T07: tiny face (0.35x) eye crossing", True, "crossing_scaled", ps, bs)

    p, b = _base_face(); p[32][:2], p[39][:2] = p[39][:2], p[32][:2]; ps, bs = _xform(p, b, scale=2.8)
    add("GA-D07", "T07: large 4K face (2.8x) outer-lip crossing", True, "crossing_scaled", ps, bs)

    p, b = _base_face(); p[15][:2], p[21][:2] = p[21][:2], p[15][:2]; ps, bs = _xform(p, b, angle_deg=-20.0)
    add("GA-D08", "T07: rotated -20 deg eye crossing", True, "crossing_rotated", ps, bs)

    p, b = _base_face(); p[44][1] = p[33][1] - 8.0
    add("GA-D09", "T08: p44 outside upper moingoai (1.0x, 0.063*S)", True, "inner_outside", p, b)

    p, b = _base_face(); p[48][1] = p[39][1] + 6.5; ps, bs = _xform(p, b, scale=0.35)
    add("GA-D10", "T08: tiny face (0.35x) p48 outside by 2.3px (0.052*S; fools 5px fixed!)", True, "inner_outside_scaled", ps, bs)

    p, b = _base_face(); p[1][:2], p[2][:2] = p[2][:2], p[1][:2]
    add("GA-D11", "Open-chain eyebrow swap p1<->p2 (longmaytrai)", True, "order_reversal", p, b)

    p, b = _base_face(); p[11][:2], p[12][:2] = p[12][:2], p[11][:2]
    add("GA-D12", "Open-chain nose bridge swap p11<->p12 (songmui)", True, "order_reversal", p, b)

    p, b = _base_face()
    for l_id, r_id in zip(range(14, 22), range(22, 30)):
        p[l_id][:2], p[r_id][:2] = p[r_id][:2], p[l_id][:2]
    add("GA-D13", "Anatomical vs image left/right eye mirror swap", True, "mirror_swap", p, b)

    # Hard positive (realistic FN): tiny 0.011*S (1.4px at 1x) overshoot below 0.015*S margin
    p, b = _base_face(); p[44][1] = p[33][1] - 1.4
    add("GA-D14", "Hard positive: subtle 0.011*S (1.4px) inner-lip overshoot inside tolerance", True, "hard_positive", p, b)

    return cases


def build_eye_benchmark() -> list[BenchCase]:
    cases: list[BenchCase] = []
    base_states = lambda cid, **kw: [_state_row(cid, f, **kw) if f == 10 else _state_row(cid, f) for f in range(30)]

    # --- 8 VALID EAR cases ---
    p, b = _base_face()
    cases.append(BenchCase("EC-V01", "Open eyes (EAR=0.321) labeled open", False, "ear_valid", _ctx("EC-V01", p, b, 10, base_states("EC-V01"))))

    p, b = _base_face(); _set_eye_ear(p, "left", 0.0); _set_eye_ear(p, "right", 0.0)
    cases.append(BenchCase("EC-V02", "Closed eyes (EAR=0.0) labeled closed", False, "ear_valid",
                           _ctx("EC-V02", p, b, 10, base_states("EC-V02", eye_left="closed", eye_right="closed", eye="closed"))))

    p, b = _base_face(); _set_eye_ear(p, "left", 0.16); _set_eye_ear(p, "right", 0.16)
    cases.append(BenchCase("EC-V03", "Half-closed eyes (EAR=0.16) labeled half", False, "ear_valid",
                           _ctx("EC-V03", p, b, 10, base_states("EC-V03", eye_left="half", eye_right="half", eye="half"))))

    p, b = _base_face(); _set_eye_ear(p, "left", 0.0)
    cases.append(BenchCase("EC-V04", "Valid wink labeled closed/open (eye=unknown)", False, "ear_valid",
                           _ctx("EC-V04", p, b, 10, base_states("EC-V04", eye_left="closed", eye_right="open", eye="unknown"))))

    p, b = _base_face(); _set_eye_ear(p, "left", 0.0); p[15][2] = "occluded"; p[15][3] = "hand"
    cases.append(BenchCase("EC-V05", "T18: occluded left eye (estimated wrong coord, ear=None -> skip)", False, "ear_occluded",
                           _ctx("EC-V05", p, b, 10, base_states("EC-V05", eye_left="open", eye_right="open", eye="open"))))

    p, b = _base_face()
    for pid in range(14, 22):
        p[pid][2] = "outside"; p[pid][3] = "sunglasses"
    cases.append(BenchCase("EC-V06", "T18: sunglasses outside left eye (ear=None -> skip)", False, "ear_outside",
                           _ctx("EC-V06", p, b, 10, base_states("EC-V06", eye_left="occluded", eye_right="open", eye="occluded"))))

    p, b = _base_face(); ps, bs = _xform(p, b, scale=0.4, angle_deg=20.0)
    cases.append(BenchCase("EC-V07", "Scaled 0.4x & rotated +20 deg open face", False, "ear_invariant",
                           _ctx("EC-V07", ps, bs, 10, base_states("EC-V07"))))

    # Hard negative (realistic FP): naturally narrow / squinting open eye (EAR=0.13 <= 0.14)
    p, b = _base_face(); _set_eye_ear(p, "left", 0.13); _set_eye_ear(p, "right", 0.13)
    cases.append(BenchCase("EC-V08", "Hard negative: naturally narrow open eye / squint (EAR=0.13)", False, "hard_negative",
                           _ctx("EC-V08", p, b, 10, base_states("EC-V08"))))

    # --- 4 VALID PERCLOS cases (480f = 16s @ 30fps) ---
    rows = [_state_row("EC-V09", f, eye="closed") if (100 <= f < 105 or 300 <= f < 305) else _state_row("EC-V09", f) for f in range(480)]
    cases.append(BenchCase("EC-V09", "Alert 16s clip (2 short 5f blinks, cov=100%, proxy=2.1%)", False, "perclos_valid", _ctx("EC-V09", states=rows)))

    rows = [_state_row("EC-V10", f, eye="closed") if (50 <= f < 110 or 200 <= f < 260) else _state_row("EC-V10", f) for f in range(480)]
    evs = [{"clip_id": "EC-V10", "event": "eyes_closed", "status": "confirmed", "start": "50", "end": "109"}]
    cases.append(BenchCase("EC-V10", "Fatigue 16s clip (proxy=25%, confirmed event present)", False, "perclos_valid", _ctx("EC-V10", states=rows, events=evs)))

    rows = [_state_row("EC-V11", f) if f < 384 else _state_row("EC-V11", f, eye="occluded") for f in range(480)]
    cases.append(BenchCase("EC-V11", "T19 boundary: exact 80.0% coverage (384/480 valid)", False, "perclos_valid", _ctx("EC-V11", states=rows)))

    # Hard negative (review FP): 12 rapid 7-frame blinks (84/480 = 17.5% closed, all < 16f so 0 valid events!)
    closed_set = {k * 38 + d for k in range(12) for d in range(7)}
    rows = [_state_row("EC-V12", f, eye="closed") if f in closed_set else _state_row("EC-V12", f) for f in range(480)]
    cases.append(BenchCase("EC-V12", "Hard negative: 12 rapid 7f blinks (17.5% proxy, 0 >=16f events)", False, "hard_negative", _ctx("EC-V12", states=rows)))

    # --- 8 DEFECT EAR cases ---
    p, b = _base_face()
    cases.append(BenchCase("EC-D01", "Wide open eye (EAR=0.321) mislabeled closed", True, "ear_conflict",
                           _ctx("EC-D01", p, b, 10, base_states("EC-D01", eye_left="closed", eye_right="closed", eye="closed"))))

    p, b = _base_face(); _set_eye_ear(p, "right", 0.0)
    cases.append(BenchCase("EC-D02", "Shut right eye (EAR=0.0) mislabeled open", True, "ear_conflict",
                           _ctx("EC-D02", p, b, 10, base_states("EC-D02"))))

    p, b = _base_face(); _set_eye_ear(p, "left", 0.03); _set_eye_ear(p, "right", 0.03)
    cases.append(BenchCase("EC-D03", "Both eyes closed (EAR=0.03) mislabeled open", True, "ear_conflict",
                           _ctx("EC-D03", p, b, 10, base_states("EC-D03"))))

    p, b = _base_face(); _set_eye_ear(p, "left", 0.42)
    cases.append(BenchCase("EC-D04", "Very wide open eye (EAR=0.42) mislabeled half", True, "ear_conflict",
                           _ctx("EC-D04", p, b, 10, base_states("EC-D04", eye_left="half", eye_right="open", eye="half"))))

    p, b = _base_face(); _set_eye_ear(p, "right", 0.01)
    cases.append(BenchCase("EC-D05", "Fully closed eye (EAR=0.01) mislabeled half", True, "ear_conflict",
                           _ctx("EC-D05", p, b, 10, base_states("EC-D05", eye_left="open", eye_right="half", eye="half"))))

    p, b = _base_face(); _set_eye_ear(p, "right", 0.15)  # above 0.14 open_min, but rel diff 53% & abs 0.17 vs 0.321!
    cases.append(BenchCase("EC-D06", "Strong asymmetry (EAR_L=0.321 vs EAR_R=0.15) both labeled open", True, "ear_asymmetry",
                           _ctx("EC-D06", p, b, 10, base_states("EC-D06"))))

    p, b = _base_face(); p[18][:2] = p[14][:2]
    cases.append(BenchCase("EC-D07", "T18: degenerate zero eye corner span (all 6 visible)", True, "ear_invalid_denom",
                           _ctx("EC-D07", p, b, 10, base_states("EC-D07"))))

    # Hard positive (realistic FN): closed label with slightly open eye EAR=0.18 inside guard band (0.14, 0.20)
    p, b = _base_face(); _set_eye_ear(p, "left", 0.18); _set_eye_ear(p, "right", 0.18)
    cases.append(BenchCase("EC-D08", "Hard positive: borderline EAR=0.18 mislabeled closed (in guard band)", True, "hard_positive",
                           _ctx("EC-D08", p, b, 10, base_states("EC-D08", eye_left="closed", eye_right="closed", eye="closed"))))

    # --- 4 DEFECT PERCLOS cases ---
    rows = [_state_row("EC-D09", f) if f < 383 else _state_row("EC-D09", f, eye="occluded") for f in range(480)]
    cases.append(BenchCase("EC-D09", "T19: low coverage 79.8% (383/480 < 80% -> insufficient)", True, "perclos_low_cov", _ctx("EC-D09", states=rows)))

    rows = [_state_row("EC-D10", f) if f < 192 else _state_row("EC-D10", f, eye="unknown") for f in range(480)]
    cases.append(BenchCase("EC-D10", "T19: heavy sunglasses/unknown 40% coverage -> insufficient", True, "perclos_low_cov", _ctx("EC-D10", states=rows)))

    rows = [_state_row("EC-D11", f, visible="0") for f in range(480)]
    cases.append(BenchCase("EC-D11", "T19: driver completely outside (0% coverage -> insufficient)", True, "perclos_low_cov", _ctx("EC-D11", states=rows)))

    rows = [_state_row("EC-D12", f, eye="closed") if (100 <= f < 206) else _state_row("EC-D12", f) for f in range(480)]
    cases.append(BenchCase("EC-D12", "High PERCLOS proxy 22.1% (106f closed) with 0 confirmed events", True, "perclos_mismatch", _ctx("EC-D12", states=rows)))

    return cases


# --------------------------------------------------------------------------- Run on public & demo fixtures via CLI
def run_on_public_datasets() -> dict:
    summary = {}
    targets = [
        ("fixtures_clean", REPO_ROOT / "fixtures/public/clean", REPO_ROOT / "fixtures/public/manifest", None),
        ("fixtures_corrupt", REPO_ROOT / "fixtures/public/corrupt", REPO_ROOT / "fixtures/public/manifest", None),
        ("demo_offline_before", REPO_ROOT / "demo/offline/exports/before", REPO_ROOT / "demo/manifests", REPO_ROOT / "demo/config/demo.yaml"),
        ("demo_offline_after", REPO_ROOT / "demo/offline/exports/after", REPO_ROOT / "demo/manifests", REPO_ROOT / "demo/config/demo.yaml"),
    ]
    with tempfile.TemporaryDirectory() as td:
        td_path = Path(td)
        for name, inp, man, cfgp in targets:
            if not inp.exists():
                continue
            w = td_path / f"work_{name}"
            cmd_norm = [sys.executable, "-m", "dms_lab", "normalize", "--input", str(inp), "--manifest", str(man), "--out", str(w)]
            if cfgp:
                cmd_norm += ["--config", str(cfgp)]
            rn = subprocess.run(cmd_norm, cwd=REPO_ROOT, capture_output=True, text=True)
            assert rn.returncode in (0, 2), f"normalize {name} failed: {rn.stderr}"

            entry: dict = {}
            for key, mod in (("option_a_geometry", "submission.bonus.geometry_checker"),
                             ("option_c_eye_signal", "submission.bonus.eye_signal_checker")):
                out_d = OUT_DIR / f"{name}_{key}"
                cmd_ext = [sys.executable, "-m", "dms_lab.student_extensions.run", "--module", mod, "--input", str(w), "--out", str(out_d)]
                if cfgp:
                    cmd_ext += ["--config", str(cfgp)]
                rext = subprocess.run(cmd_ext, cwd=REPO_ROOT, capture_output=True, text=True)
                assert rext.returncode == 0, f"{mod} on {name} failed: {rext.stderr}"
                sj = json.loads((out_d / "summary.json").read_text(encoding="utf-8"))
                entry[key] = {"flags_total": sj["flags_total"], "by_rule": sj["by_rule"], "by_severity": sj["by_severity"]}

            # Also record PERCLOS/EAR diagnostics via helper
            import csv
            rd = lambda fn: list(csv.DictReader((w / fn).open(newline="", encoding="utf-8"))) if (w / fn).exists() else []
            cfg_obj = load_config(cfgp) if cfgp else CFG
            ctx = ExtensionContext(w, cfg_obj, rd("states.csv"), rd("landmarks.csv"), rd("faces.csv"), rd("events.csv"))
            entry["eye_signal_diagnostics"] = esc.summarize_clip_signals(ctx)
            summary[name] = entry
    return summary


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    geom_cases = build_geom_benchmark()
    geom_ours = _score(geom_cases, lambda c: (bool(res := gc.EXTENSION.run(c)), sorted({i.rule_id for i in res})))
    geom_base = _score(geom_cases, _naive_geom_predict)

    eye_cases = build_eye_benchmark()
    eye_ours = _score(eye_cases, lambda c: (bool(res := esc.EXTENSION.run(c)), sorted({i.rule_id for i in res})))
    eye_base = _score(eye_cases, _naive_eye_predict)

    # Sensitivity sweep on EAR open/closed thresholds
    ear_sweep = []
    for open_thr, closed_thr in ((0.10, 0.24), (0.12, 0.22), (0.14, 0.20), (0.16, 0.18), (0.17, 0.17)):
        chk = esc.EyeSignalChecker(open_min_ear=open_thr, closed_max_ear=closed_thr)
        sc = _score(eye_cases, lambda c, k=chk: (bool(r := k.run(c)), sorted({i.rule_id for i in r})))
        ear_sweep.append({
            "open_min_ear": open_thr,
            "closed_max_ear": closed_thr,
            "tp": sc["tp"], "fp": sc["fp"], "fn": sc["fn"], "tn": sc["tn"],
            "precision": sc["precision"], "recall": sc["recall"], "f1": sc["f1"],
        })

    # Margin sensitivity sweep on Geometry inner-lip normalized margin
    geom_sweep = []
    for margin in (0.005, 0.010, 0.015, 0.025, 0.040):
        chk = gc.GeometryChecker(inner_margin_ratio=margin)
        sc = _score(geom_cases, lambda c, k=chk: (bool(r := k.run(c)), sorted({i.rule_id for i in r})))
        geom_sweep.append({
            "inner_margin_ratio": margin,
            "tp": sc["tp"], "fp": sc["fp"], "fn": sc["fn"], "tn": sc["tn"],
            "precision": sc["precision"], "recall": sc["recall"], "f1": sc["f1"],
        })

    public_runs = run_on_public_datasets()

    report = {
        "note": (
            "Offline controlled benchmark & public/demo fixture runs only. "
            "No gold from group day21-g01 is used; run on submission/normalized/ once team annotation completes."
        ),
        "option_a_geometry": {
            "proposed_scale_normalized": geom_ours,
            "naive_fixed_pixel_baseline": geom_base,
            "margin_sensitivity_sweep": geom_sweep,
        },
        "option_c_eye_signal": {
            "proposed_gated_checker": eye_ours,
            "naive_ungated_baseline": eye_base,
            "ear_threshold_sweep": ear_sweep,
        },
        "public_and_demo_cli_runs": public_runs,
    }
    out_json = OUT_DIR / "experiment_metrics.json"
    out_json.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print("=== OPTION A: GEOMETRY (28 cases: 14 valid, 14 defect) ===")
    print(f"  Proposed : TP={geom_ours['tp']} FP={geom_ours['fp']} FN={geom_ours['fn']} TN={geom_ours['tn']} "
          f"| P={geom_ours['precision']:.3f} R={geom_ours['recall']:.3f} F1={geom_ours['f1']:.3f} ({geom_ours['runtime_ms']:.2f} ms)")
    print(f"  Baseline : TP={geom_base['tp']} FP={geom_base['fp']} FN={geom_base['fn']} TN={geom_base['tn']} "
          f"| P={geom_base['precision']:.3f} R={geom_base['recall']:.3f} F1={geom_base['f1']:.3f} ({geom_base['runtime_ms']:.2f} ms)")

    print("\n=== OPTION C: EYE SIGNAL (24 cases: 12 valid, 12 defect) ===")
    print(f"  Proposed : TP={eye_ours['tp']} FP={eye_ours['fp']} FN={eye_ours['fn']} TN={eye_ours['tn']} "
          f"| P={eye_ours['precision']:.3f} R={eye_ours['recall']:.3f} F1={eye_ours['f1']:.3f} ({eye_ours['runtime_ms']:.2f} ms)")
    print(f"  Baseline : TP={eye_base['tp']} FP={eye_base['fp']} FN={eye_base['fn']} TN={eye_base['tn']} "
          f"| P={eye_base['precision']:.3f} R={eye_base['recall']:.3f} F1={eye_base['f1']:.3f} ({eye_base['runtime_ms']:.2f} ms)")

    print("\n=== PUBLIC / DEMO CLI RUNS ===")
    for k, v in public_runs.items():
        print(f"  {k}: A={v['option_a_geometry']['by_rule']} | C={v['option_c_eye_signal']['by_rule']}")
    print(f"\nSaved -> {out_json}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
