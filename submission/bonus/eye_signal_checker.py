"""Bonus Option C — Read-only Eye Signal Checker (EAR & PERCLOS Proxy).

References:
- Soukupová & Čech (2016), "Real-Time Eye Blink Detection using Facial Landmarks", CVWW 2016:
    EAR = (||p2 - p6|| + ||p3 - p5||) / (2 * ||p1 - p4||)
  Mapped strictly via ``config/skeleton50.yaml`` -> ``ear``:
    left : corners [14, 18], pairs [[15, 21], [17, 19]]
    right: corners [22, 26], pairs [[23, 29], [25, 27]]
- PERCLOS (P80) Review (2023, PMC10108649): proportion of time eyelid covers >= 80% of the pupil
  (matching guideline §4.1 ``eye == "closed"``) over a standard >= 60 s rolling window.

Design guarantees (STUDENT_LAB.md §8, protocol.py T18–T19):
1. Purely read-only: never modifies labels or writes files during ``run(ctx)``.
2. Invalid EAR denominators (``denom <= abs_eps`` or ``denom < min_denom_ratio * face_scale``) OR
   any non-``visible`` / missing / non-finite point in the 6-point eye set -> ``ear = None`` (T18).
3. PERCLOS proxy uses ONLY valid observable frames (``visible_track == "1"`` and
   ``eye in {"open", "half", "closed"}``). When ``coverage = valid_frames / total_frames < 0.80``,
   returns ``status = "insufficient"`` and ``perclos_proxy = None`` (T19).
4. Clips shorter than 60 s (e.g., lab 16 s clips) are explicitly flagged as a *short-window proxy*,
   never interpreted as standard 60 s PERCLOS or Euro NCAP drowsiness metrics.

Run via official CLI:
    python -m dms_lab.student_extensions.run \\
        --module submission.bonus.eye_signal_checker \\
        --input work/after \\
        --out reports/bonus_c
"""
from __future__ import annotations

import math
from collections import defaultdict
from dataclasses import dataclass

from dms_lab.report import Issue, dedupe
from dms_lab.student_extensions.protocol import ExtensionContext

DEFINITE_EYE_STATES = frozenset({"open", "half", "closed"})


@dataclass(frozen=True)
class EarResult:
    side: str                  # "left" | "right"
    value: float | None        # None whenever invalid
    denom_px: float | None
    reason: str                # "ok" | "missing_point" | "non_visible:<vis>" | "non_finite" | "small_denom"
    all_visible: bool


@dataclass(frozen=True)
class PerclosProxyResult:
    clip_id: str
    total_frames: int
    valid_frames: int
    closed_frames: int
    coverage: float
    perclos_proxy: float | None
    status: str                # "ok_proxy" | "insufficient"
    duration_s: float
    is_short_window: bool      # True when duration_s < 60.0
    note: str


def _parse_float(raw: str | float | None) -> float | None:
    if raw is None or raw == "":
        return None
    try:
        v = float(raw)
    except (TypeError, ValueError):
        return None
    return v if math.isfinite(v) else None


def _dist(a: tuple[float, float], b: tuple[float, float]) -> float:
    return math.hypot(b[0] - a[0], b[1] - a[1])


def compute_ear(
    pts: dict[int, dict],
    spec: dict,
    *,
    side: str = "",
    face_diag_px: float | None = None,
    min_denom_abs: float = 1e-6,
    min_denom_diag_ratio: float = 0.03,
) -> EarResult:
    """Compute 6-point Eye Aspect Ratio strictly following ``config/skeleton50.yaml`` -> ``ear``.

    Returns ``EarResult(value=None, ...)`` if any of the 6 points is missing, non-visible
    (``occluded`` / ``outside``), has non-finite coordinates, or if the corner denominator is
    degenerate / implausibly small relative to face size.
    """
    c0, c1 = int(spec["corners"][0]), int(spec["corners"][1])
    pairs = [(int(a), int(b)) for a, b in spec["pairs"]]
    needed = [c0, c1] + [p for ab in pairs for p in ab]

    coords: dict[int, tuple[float, float]] = {}
    for pid in needed:
        row = pts.get(pid)
        if row is None:
            return EarResult(side=side, value=None, denom_px=None, reason=f"missing_point:p{pid}", all_visible=False)
        vis = (row.get("visibility") or "").strip()
        if vis != "visible":
            return EarResult(side=side, value=None, denom_px=None, reason=f"non_visible:p{pid}={vis}", all_visible=False)
        x = _parse_float(row.get("x"))
        y = _parse_float(row.get("y"))
        if x is None or y is None:
            return EarResult(side=side, value=None, denom_px=None, reason=f"non_finite:p{pid}", all_visible=True)
        coords[pid] = (x, y)

    denom = _dist(coords[c0], coords[c1])
    min_denom = min_denom_abs
    if face_diag_px is not None and face_diag_px > 0:
        min_denom = max(min_denom, min_denom_diag_ratio * face_diag_px)
    if denom <= min_denom or not math.isfinite(denom):
        return EarResult(side=side, value=None, denom_px=denom, reason="small_denom", all_visible=True)

    vert_sum = sum(_dist(coords[a], coords[b]) for a, b in pairs)
    ear = vert_sum / (2.0 * denom) if pairs else None
    if ear is None or not math.isfinite(ear):
        return EarResult(side=side, value=None, denom_px=denom, reason="non_finite", all_visible=True)
    return EarResult(side=side, value=ear, denom_px=denom, reason="ok", all_visible=True)


def compute_perclos_proxy(
    clip_id: str,
    state_rows: list[dict],
    *,
    fps: float = 30.0,
    min_coverage: float = 0.80,
    standard_window_s: float = 60.0,
) -> PerclosProxyResult:
    """Compute P80 PERCLOS proxy over a clip's state frames with strict coverage gating.

    - Valid frames: ``visible_track == "1"`` and ``eye in {"open", "half", "closed"}``.
    - If ``coverage < min_coverage`` (default 0.80) or ``valid_frames == 0``, returns
      ``status = "insufficient"`` and ``perclos_proxy = None``.
    - Never labels a sub-60 s clip as standard 60 s PERCLOS.
    """
    total = len(state_rows)
    duration_s = total / fps if fps > 0 else 0.0
    is_short = duration_s < standard_window_s
    if total == 0:
        return PerclosProxyResult(
            clip_id=clip_id,
            total_frames=0,
            valid_frames=0,
            closed_frames=0,
            coverage=0.0,
            perclos_proxy=None,
            status="insufficient",
            duration_s=0.0,
            is_short_window=True,
            note="No frames in clip; PERCLOS proxy cannot be computed.",
        )

    valid = 0
    closed = 0
    for r in state_rows:
        if str(r.get("visible_track", "")).strip() != "1":
            continue
        eye = (r.get("eye") or "").strip()
        if eye in DEFINITE_EYE_STATES:
            valid += 1
            if eye == "closed":
                closed += 1

    coverage = valid / total
    if valid == 0 or coverage < min_coverage:
        return PerclosProxyResult(
            clip_id=clip_id,
            total_frames=total,
            valid_frames=valid,
            closed_frames=closed,
            coverage=coverage,
            perclos_proxy=None,
            status="insufficient",
            duration_s=duration_s,
            is_short_window=is_short,
            note=(
                f"coverage {coverage:.1%} < {min_coverage:.0%} minimum "
                f"({valid}/{total} observable eye frames); proxy marked insufficient."
            ),
        )

    proxy = closed / valid
    caveat = (
        f"Short-window proxy ({duration_s:.1f}s < {standard_window_s:.0f}s): "
        "do NOT interpret as standard 60 s PERCLOS / Euro NCAP drowsiness metric."
        if is_short
        else "Window meets >= 60 s duration."
    )
    return PerclosProxyResult(
        clip_id=clip_id,
        total_frames=total,
        valid_frames=valid,
        closed_frames=closed,
        coverage=coverage,
        perclos_proxy=proxy,
        status="ok_proxy",
        duration_s=duration_s,
        is_short_window=is_short,
        note=caveat,
    )


def summarize_clip_signals(ctx: ExtensionContext, *, checker: "EyeSignalChecker | None" = None) -> dict:
    """Compute read-only EAR & PERCLOS diagnostic summary dict (for offline reports/experiments)."""
    chk = checker or EXTENSION
    fps = ctx.cfg.fps_num / ctx.cfg.fps_den if ctx.cfg.fps_den else 30.0
    ear_cfg = ctx.cfg.skeleton_raw["ear"]

    states_by_clip: dict[str, list[dict]] = defaultdict(list)
    for r in ctx.states:
        states_by_clip[r.get("clip_id", "")].append(r)

    perclos_out = {}
    for cid in sorted(states_by_clip):
        pr = compute_perclos_proxy(cid, states_by_clip[cid], fps=fps, min_coverage=chk.min_coverage)
        perclos_out[cid] = {
            "total_frames": pr.total_frames,
            "valid_frames": pr.valid_frames,
            "closed_frames": pr.closed_frames,
            "coverage": round(pr.coverage, 4),
            "perclos_proxy": None if pr.perclos_proxy is None else round(pr.perclos_proxy, 4),
            "status": pr.status,
            "duration_s": round(pr.duration_s, 3),
            "is_short_window": pr.is_short_window,
            "note": pr.note,
        }

    faces_diag = _index_face_diags(ctx.faces)
    lm_grouped, _ = _group_landmarks(ctx.landmarks)
    ears_out = []
    for key in sorted(lm_grouped):
        clip_id, sf_str, img_name, gid = key
        pts = lm_grouped[key]
        diag = faces_diag.get(key)
        el = compute_ear(pts, ear_cfg["left"], side="left", face_diag_px=diag,
                         min_denom_abs=chk.min_denom_abs, min_denom_diag_ratio=chk.min_denom_diag_ratio)
        er = compute_ear(pts, ear_cfg["right"], side="right", face_diag_px=diag,
                         min_denom_abs=chk.min_denom_abs, min_denom_diag_ratio=chk.min_denom_diag_ratio)
        ears_out.append({
            "clip_id": clip_id,
            "source_frame": int(sf_str) if sf_str.isdigit() else sf_str,
            "image_name": img_name,
            "group_id": gid,
            "ear_left": None if el.value is None else round(el.value, 4),
            "ear_left_reason": el.reason,
            "ear_right": None if er.value is None else round(er.value, 4),
            "ear_right_reason": er.reason,
        })
    return {"perclos_proxy_by_clip": perclos_out, "ear_by_face": ears_out}


def _index_face_diags(faces: list[dict]) -> dict[tuple[str, str, str, str], float]:
    out: dict[tuple[str, str, str, str], float] = {}
    for f in faces:
        x1, y1 = _parse_float(f.get("x1")), _parse_float(f.get("y1"))
        x2, y2 = _parse_float(f.get("x2")), _parse_float(f.get("y2"))
        if None not in (x1, y1, x2, y2):
            d = math.hypot(x2 - x1, y2 - y1)  # type: ignore[operator]
            if d > 0:
                key = (f.get("clip_id", ""), str(f.get("source_frame", "")), f.get("image_name", ""), str(f.get("group_id", "")))
                out.setdefault(key, d)
    return out


def _group_landmarks(
    landmarks: list[dict],
) -> tuple[dict[tuple[str, str, str, str], dict[int, dict]], dict[tuple[str, str, str, str], tuple[str, str]]]:
    grouped: dict[tuple[str, str, str, str], dict[int, dict]] = defaultdict(dict)
    meta: dict[tuple[str, str, str, str], tuple[str, str]] = {}
    for r in landmarks:
        pid_s = str(r.get("point_id", "")).strip()
        if not pid_s.isdigit():
            continue
        key = (r.get("clip_id", ""), str(r.get("source_frame", "")), r.get("image_name", ""), str(r.get("group_id", "")))
        grouped[key].setdefault(int(pid_s), r)
        meta.setdefault(key, (r.get("face_uid", ""), r.get("role", "")))
    return grouped, meta


# --------------------------------------------------------------------------- Extension
class EyeSignalChecker:
    """Read-only EAR + PERCLOS proxy checker (Bonus Option C)."""

    name = "team36_eye_signal_checker"
    rule_ids = (
        "X_EYE_EAR_INVALID",
        "X_EYE_EAR_STATE_CONFLICT",
        "X_EYE_EAR_ASYMMETRY",
        "X_EYE_PERCLOS_LOW_COVERAGE",
        "X_EYE_PERCLOS_EVENT_MISMATCH",
    )

    def __init__(
        self,
        *,
        open_min_ear: float = 0.14,
        closed_max_ear: float = 0.20,
        half_min_ear: float = 0.04,
        half_max_ear: float = 0.36,
        asym_rel_thr: float = 0.50,
        asym_abs_thr: float = 0.12,
        min_denom_abs: float = 1e-6,
        min_denom_diag_ratio: float = 0.03,
        min_coverage: float = 0.80,
        high_perclos_no_event_thr: float = 0.15,
    ) -> None:
        self.open_min_ear = open_min_ear
        self.closed_max_ear = closed_max_ear
        self.half_min_ear = half_min_ear
        self.half_max_ear = half_max_ear
        self.asym_rel_thr = asym_rel_thr
        self.asym_abs_thr = asym_abs_thr
        self.min_denom_abs = min_denom_abs
        self.min_denom_diag_ratio = min_denom_diag_ratio
        self.min_coverage = min_coverage
        self.high_perclos_no_event_thr = high_perclos_no_event_thr

    def run(self, ctx: ExtensionContext) -> list[Issue]:
        ear_cfg = ctx.cfg.skeleton_raw["ear"]
        fps = ctx.cfg.fps_num / ctx.cfg.fps_den if ctx.cfg.fps_den else 30.0
        issues: list[Issue] = []

        # Index video states by (clip_id, source_frame)
        state_idx: dict[tuple[str, str], dict] = {}
        states_by_clip: dict[str, list[dict]] = defaultdict(list)
        for r in ctx.states:
            cid = r.get("clip_id", "")
            states_by_clip[cid].append(r)
            state_idx[(cid, str(r.get("source_frame", "")))] = r

        confirmed_ec_by_clip: dict[str, int] = defaultdict(int)
        for ev in ctx.events:
            if ev.get("event") == "eyes_closed" and ev.get("status") == "confirmed":
                confirmed_ec_by_clip[ev.get("clip_id", "")] += 1

        # 1. Per-face EAR checks
        faces_diag = _index_face_diags(ctx.faces)
        lm_grouped, lm_meta = _group_landmarks(ctx.landmarks)
        for key in sorted(lm_grouped):
            clip_id, sf_str, img_name, gid = key
            if gid == "0":
                continue
            face_uid, role = lm_meta.get(key, ("", ""))
            sf: int | str = int(sf_str) if sf_str.isdigit() else sf_str
            pts = lm_grouped[key]
            diag = faces_diag.get(key)
            ev_ref = f"{img_name or clip_id} group {gid}"

            results: dict[str, EarResult] = {}
            for side in ("left", "right"):
                res = compute_ear(
                    pts,
                    ear_cfg[side],
                    side=side,
                    face_diag_px=diag,
                    min_denom_abs=self.min_denom_abs,
                    min_denom_diag_ratio=self.min_denom_diag_ratio,
                )
                results[side] = res
                # Flag degenerate denominator ONLY when all 6 eye points claim to be visible
                # (valid occluded/outside points cleanly return value=None without noisy flags).
                if res.reason == "small_denom" and res.all_visible:
                    c0, c1 = ear_cfg[side]["corners"]
                    issues.append(
                        Issue(
                            rule_id="X_EYE_EAR_INVALID",
                            severity="review",
                            clip_id=clip_id,
                            source_frame_start=sf,
                            source_frame_end=sf,
                            face_uid=face_uid,
                            point_id=f"{c0},{c1}",
                            field=f"eye_{side}",
                            observed=f"EAR=None (degenerate corner distance ||p{c0}-p{c1}||={res.denom_px:.3f}px, diag={diag})",
                            expected="distinct visible eye corners with non-degenerate horizontal span (or mark occluded/outside)",
                            evidence_ref=ev_ref,
                        )
                    )

            # Join with driver video state at same (clip_id, source_frame)
            if role not in ("driver", ""):
                continue
            st = state_idx.get((clip_id, sf_str))
            if st is None or str(st.get("visible_track", "")).strip() != "1":
                continue

            for side in ("left", "right"):
                res = results[side]
                if res.value is None:
                    continue
                field = f"eye_{side}"
                label = (st.get(field) or "").strip()
                conflict_msg = None
                if label == "open" and res.value <= self.open_min_ear:
                    conflict_msg = f"{field}=open but EAR_{side[0].upper()}={res.value:.3f} <= {self.open_min_ear:.2f}"
                elif label == "closed" and res.value >= self.closed_max_ear:
                    conflict_msg = f"{field}=closed but EAR_{side[0].upper()}={res.value:.3f} >= {self.closed_max_ear:.2f}"
                elif label == "half" and (res.value <= self.half_min_ear or res.value >= self.half_max_ear):
                    conflict_msg = (
                        f"{field}=half but EAR_{side[0].upper()}={res.value:.3f} "
                        f"outside ({self.half_min_ear:.2f}, {self.half_max_ear:.2f})"
                    )
                if conflict_msg:
                    issues.append(
                        Issue(
                            rule_id="X_EYE_EAR_STATE_CONFLICT",
                            severity="review",
                            clip_id=clip_id,
                            source_frame_start=sf,
                            source_frame_end=sf,
                            face_uid=face_uid,
                            point_id="",
                            field=field,
                            observed=conflict_msg,
                            expected="landmark eye opening consistent with frame-level eye state label (review in CVAT)",
                            evidence_ref=f"{ev_ref}; states.csv frame {sf_str}",
                        )
                    )

            # Left vs right EAR asymmetry when both eyes labeled identically open/closed
            el, er = results["left"], results["right"]
            if el.value is not None and er.value is not None:
                ll = (st.get("eye_left") or "").strip()
                lr = (st.get("eye_right") or "").strip()
                if ll in ("open", "closed") and ll == lr:
                    diff = abs(el.value - er.value)
                    rel = diff / max(el.value, er.value, 1e-6)
                    if diff >= self.asym_abs_thr and rel >= self.asym_rel_thr:
                        issues.append(
                            Issue(
                                rule_id="X_EYE_EAR_ASYMMETRY",
                                severity="review",
                                clip_id=clip_id,
                                source_frame_start=sf,
                                source_frame_end=sf,
                                face_uid=face_uid,
                                point_id="",
                                field="eye",
                                observed=(
                                    f"eye_left=eye_right={ll} but EAR_L={el.value:.3f} vs EAR_R={er.value:.3f} "
                                    f"(|diff|={diff:.3f}, rel={rel:.0%})"
                                ),
                                expected="symmetric EAR when both eyes share the same open/closed state (or review for wink/asymmetric)",
                                evidence_ref=f"{ev_ref}; states.csv frame {sf_str}",
                            )
                        )

        # 2. Per-clip PERCLOS proxy checks (coverage gate + event consistency)
        for cid in sorted(states_by_clip):
            rows = sorted(states_by_clip[cid], key=lambda r: int(r.get("source_frame", 0)))
            pr = compute_perclos_proxy(cid, rows, fps=fps, min_coverage=self.min_coverage)
            sf_start = int(rows[0]["source_frame"]) if rows else 0
            sf_end = int(rows[-1]["source_frame"]) if rows else 0
            if pr.status == "insufficient":
                issues.append(
                    Issue(
                        rule_id="X_EYE_PERCLOS_LOW_COVERAGE",
                        severity="review",
                        clip_id=cid,
                        source_frame_start=sf_start,
                        source_frame_end=sf_end,
                        field="eye",
                        observed=(
                            f"PERCLOS_proxy=insufficient (None): valid={pr.valid_frames}/{pr.total_frames} "
                            f"({pr.coverage:.1%} < {self.min_coverage:.0%}, window={pr.duration_s:.1f}s)"
                        ),
                        expected=f"coverage >= {self.min_coverage:.0%} observable frames before reporting PERCLOS proxy",
                        evidence_ref=f"states.csv clip {cid} ({sf_start}..{sf_end})",
                    )
                )
            elif (
                pr.perclos_proxy is not None
                and pr.perclos_proxy >= self.high_perclos_no_event_thr
                and confirmed_ec_by_clip[cid] == 0
            ):
                caveat = " [short-window proxy, NOT 60s PERCLOS]" if pr.is_short_window else ""
                issues.append(
                    Issue(
                        rule_id="X_EYE_PERCLOS_EVENT_MISMATCH",
                        severity="review",
                        clip_id=cid,
                        source_frame_start=sf_start,
                        source_frame_end=sf_end,
                        field="eyes_closed_event",
                        observed=(
                            f"PERCLOS_proxy={pr.perclos_proxy:.1%} ({pr.closed_frames}/{pr.valid_frames} valid frames, "
                            f"cov={pr.coverage:.1%}, window={pr.duration_s:.1f}s){caveat} but 0 confirmed eyes_closed events"
                        ),
                        expected="review whether >=16f eye-closure run was missed/split or all closures were short blinks (<16f)",
                        evidence_ref=f"states.csv & events.csv clip {cid}",
                    )
                )

        return dedupe(issues)


EXTENSION = EyeSignalChecker()
