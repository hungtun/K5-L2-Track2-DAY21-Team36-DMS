"""Bonus Option A — Read-only Geometric Consistency Checker for 50-point facial landmarks.

Design principles (STUDENT_LAB.md §8, protocol.py T06–T08):
1. Purely read-only: never mutates input CSVs or ExtensionContext; emits review/error flags only.
2. Strictly scale-, translation-, and rotation-invariant tolerances normalized by face scale ``S``
   (never hard-coded pixel thresholds):
   - Primary scale ``S``: inter-ocular outer-corner distance ``||p14 - p26||`` (same scale used by §4.4).
   - Fallback 1: face bounding-box diagonal from ``faces.csv``.
   - Fallback 2: bounding-box diagonal of evaluable landmarks on that face.
3. Proper segment intersection via signed 2D orientation (de Berg et al., 2008):
   - Coincident endpoints and collinear overlaps (closed eye, tightly closed lips — T06) produce
     zero cross-product and are NEVER flagged as crossings.
   - Swapped point IDs creating bow-tie / self-intersecting non-adjacent edges (T07) ARE flagged.
4. Inner-lip containment (T08): ray-casting point-in-polygon + exact point-to-segment distance
   with normalized boundary margin ``inner_margin_ratio * S`` (default 0.015 * S), so touching
   boundary points on thin/closed lips do not false-trigger.
5. Monotonic ordering & left/right mirror swap check along the local head frame ``(u, v)`` derived
   from ``p14 -> p26``, catching ID reversals on open chains (brows, nose) and flat closed lips.

Run via official CLI:
    python -m dms_lab.student_extensions.run \\
        --module submission.bonus.geometry_checker \\
        --input work/after \\
        --out reports/bonus_a
"""
from __future__ import annotations

import math
from collections import defaultdict
from dataclasses import dataclass

from dms_lab.report import Issue, dedupe
from dms_lab.student_extensions.protocol import ExtensionContext

Point = tuple[float, float]


@dataclass(frozen=True)
class LmPoint:
    pid: int
    x: float
    y: float
    visibility: str
    skeleton: str

    @property
    def xy(self) -> Point:
        return (self.x, self.y)


# --------------------------------------------------------------------------- 2D geometry primitives
def _parse_float(raw: str | float | None) -> float | None:
    if raw is None or raw == "":
        return None
    try:
        val = float(raw)
    except (TypeError, ValueError):
        return None
    return val if math.isfinite(val) else None


def _dist(a: Point, b: Point) -> float:
    return math.hypot(b[0] - a[0], b[1] - a[1])


def cross2d(a: Point, b: Point, c: Point) -> float:
    """Signed area * 2 of triangle (a, b, c): (b - a) x (c - a)."""
    return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])


def segments_properly_intersect(
    p1: Point, p2: Point, p3: Point, p4: Point, *, eps_area: float
) -> bool:
    """Return True iff closed segments [p1, p2] and [p3, p4] cross STRICTLY in their interiors.

    Endpoint touches, coincident vertices, and collinear overlaps (closed eye / closed lips)
    yield |orientation| <= eps_area and therefore return False.
    Because cross2d scales as k^2 and eps_area scales as S^2, the predicate is strictly invariant
    to uniform scaling, translation, and rotation.
    """
    # Fast axis-aligned bounding-box rejection
    if max(p1[0], p2[0]) < min(p3[0], p4[0]) or max(p3[0], p4[0]) < min(p1[0], p2[0]):
        return False
    if max(p1[1], p2[1]) < min(p3[1], p4[1]) or max(p3[1], p4[1]) < min(p1[1], p2[1]):
        return False

    o1 = cross2d(p1, p2, p3)
    o2 = cross2d(p1, p2, p4)
    o3 = cross2d(p3, p4, p1)
    o4 = cross2d(p3, p4, p2)

    straddle_12 = (o1 > eps_area and o2 < -eps_area) or (o1 < -eps_area and o2 > eps_area)
    if not straddle_12:
        return False
    straddle_34 = (o3 > eps_area and o4 < -eps_area) or (o3 < -eps_area and o4 > eps_area)
    return straddle_34


def point_to_segment_distance(p: Point, a: Point, b: Point) -> float:
    """Euclidean distance from point p to finite segment [a, b]."""
    vx, vy = b[0] - a[0], b[1] - a[1]
    denom = vx * vx + vy * vy
    if denom <= 0.0:
        return _dist(p, a)
    t = ((p[0] - a[0]) * vx + (p[1] - a[1]) * vy) / denom
    t = max(0.0, min(1.0, t))
    proj = (a[0] + t * vx, a[1] + t * vy)
    return _dist(p, proj)


def point_to_polygon_distance(p: Point, poly: list[Point]) -> float:
    """Minimum Euclidean distance from point p to the closed polyline edges of poly."""
    n = len(poly)
    if n == 0:
        return math.inf
    if n == 1:
        return _dist(p, poly[0])
    return min(point_to_segment_distance(p, poly[i], poly[(i + 1) % n]) for i in range(n))


def point_in_polygon(p: Point, poly: list[Point]) -> bool:
    """Standard even-odd ray-casting test for strict interior inclusion."""
    n = len(poly)
    if n < 3:
        return False
    px, py = p
    inside = False
    j = n - 1
    for i in range(n):
        xi, yi = poly[i]
        xj, yj = poly[j]
        if (yi > py) != (yj > py):
            x_int = xi + (py - yi) * (xj - xi) / (yj - yi)
            if px < x_int:
                inside = not inside
        j = i
    return inside


def estimate_face_scale(pts: dict[int, LmPoint], face_row: dict | None) -> tuple[float | None, str]:
    """Return (scale_px, source_tag) for scale-invariant normalization."""
    if 14 in pts and 26 in pts:
        iod = _dist(pts[14].xy, pts[26].xy)
        if iod > 1e-6:
            return iod, "iod_14_26"
    if face_row is not None:
        x1 = _parse_float(face_row.get("x1"))
        y1 = _parse_float(face_row.get("y1"))
        x2 = _parse_float(face_row.get("x2"))
        y2 = _parse_float(face_row.get("y2"))
        if None not in (x1, y1, x2, y2):
            diag = math.hypot(x2 - x1, y2 - y1)  # type: ignore[operator]
            if diag > 1e-6:
                return diag * 0.35, "face_box_diag_scaled"
    if len(pts) >= 2:
        xs = [p.x for p in pts.values()]
        ys = [p.y for p in pts.values()]
        diag = math.hypot(max(xs) - min(xs), max(ys) - min(ys))
        if diag > 1e-6:
            return diag * 0.65, "lm_bbox_diag_scaled"
    return None, "unavailable"


def _local_head_axes(pts: dict[int, LmPoint]) -> tuple[Point, Point]:
    """Unit vectors (u=image-right along eye line, v=downward) for rotation-invariant ordering.

    Falls back to image axes if eye corners are absent or mirrored (so a full left/right swap
    does not invert the frame and mask itself).
    """
    if 14 in pts and 26 in pts:
        dx = pts[26].x - pts[14].x
        dy = pts[26].y - pts[14].y
        norm = math.hypot(dx, dy)
        if norm > 1e-6 and dx > 0.0:
            ux, uy = dx / norm, dy / norm
            return (ux, uy), (-uy, ux)
    return (1.0, 0.0), (0.0, 1.0)


# Monotonic chains along local head axis: (cluster_name, ordered_ids, axis_name, sign)
_ORDER_CHAINS: tuple[tuple[str, tuple[int, ...], str, float], ...] = (
    ("longmaytrai", (0, 1, 2, 3, 4), "u", 1.0),
    ("longmayphai", (5, 6, 7, 8, 9), "u", 1.0),
    ("songmui", (10, 11, 12, 13), "v", 1.0),
    ("mattrai", (14, 15, 16, 17, 18), "u", 1.0),
    ("mattrai", (18, 19, 20, 21, 14), "u", -1.0),
    ("matphai", (22, 23, 24, 25, 26), "u", 1.0),
    ("matphai", (26, 27, 28, 29, 22), "u", -1.0),
    ("moingoai", (30, 31, 32, 33, 34, 35, 36), "u", 1.0),
    ("moingoai", (36, 37, 38, 39, 40, 41, 30), "u", -1.0),
    ("moitrong", (42, 43, 44, 45, 46), "u", 1.0),
    ("moitrong", (46, 47, 48, 49, 42), "u", -1.0),
)


# --------------------------------------------------------------------------- Extension
class GeometryChecker:
    """Read-only geometric landmark checker (Bonus Option A)."""

    name = "team36_geometry_checker"
    rule_ids = (
        "X_GEOM_EDGE_CROSSING",
        "X_GEOM_INNER_OUTSIDE_OUTER",
        "X_GEOM_ORDER_REVERSAL",
    )

    def __init__(
        self,
        *,
        area_eps_ratio: float = 1e-6,
        inner_margin_ratio: float = 0.015,
        order_tol_visible: float = 0.03,
        order_tol_occluded: float = 0.06,
        mirror_tol_ratio: float = 0.02,
    ) -> None:
        self.area_eps_ratio = area_eps_ratio
        self.inner_margin_ratio = inner_margin_ratio
        self.order_tol_visible = order_tol_visible
        self.order_tol_occluded = order_tol_occluded
        self.mirror_tol_ratio = mirror_tol_ratio

    def run(self, ctx: ExtensionContext) -> list[Issue]:
        faces_by_key: dict[tuple[str, str, str, str], dict] = {}
        for f in ctx.faces:
            key = (f.get("clip_id", ""), str(f.get("source_frame", "")), f.get("image_name", ""), str(f.get("group_id", "")))
            faces_by_key.setdefault(key, f)

        grouped: dict[tuple[str, str, str, str], dict[int, LmPoint]] = defaultdict(dict)
        face_uids: dict[tuple[str, str, str, str], str] = {}
        for r in ctx.landmarks:
            vis = (r.get("visibility") or "").strip()
            if vis == "outside":
                continue
            pid_s = str(r.get("point_id", "")).strip()
            if not pid_s.isdigit():
                continue
            x = _parse_float(r.get("x"))
            y = _parse_float(r.get("y"))
            if x is None or y is None:
                continue
            key = (r.get("clip_id", ""), str(r.get("source_frame", "")), r.get("image_name", ""), str(r.get("group_id", "")))
            pid = int(pid_s)
            grouped[key].setdefault(pid, LmPoint(pid=pid, x=x, y=y, visibility=vis, skeleton=r.get("skeleton", "")))
            if r.get("face_uid"):
                face_uids.setdefault(key, r["face_uid"])

        issues: list[Issue] = []
        for key in sorted(grouped):
            clip_id, sf_str, img_name, gid = key
            if gid == "0":
                continue  # ungrouped skeletons already flagged by baseline BAD_GROUP
            sf: int | str = int(sf_str) if sf_str.isdigit() else sf_str
            pts = grouped[key]
            face_row = faces_by_key.get(key)
            face_uid = face_uids.get(key) or (face_row.get("face_uid", "") if face_row else "")
            ev_ref = f"{img_name or clip_id} group {gid}"

            scale, scale_src = estimate_face_scale(pts, face_row)
            if scale is None or scale <= 1e-6:
                continue

            eps_area = max(1e-12, self.area_eps_ratio * scale * scale)

            # 1. Proper edge crossings inside every closed skeleton cluster
            for sk_name, sk in ctx.cfg.skeletons.items():
                if not sk.closed:
                    continue
                ids = list(sk.ids)
                n = len(ids)
                edges: list[tuple[int, int]] = []
                for i in range(n):
                    a, b = ids[i], ids[(i + 1) % n]
                    if a in pts and b in pts:
                        edges.append((a, b))
                found_pairs: list[tuple[tuple[int, int], tuple[int, int]]] = []
                for i in range(len(edges)):
                    a, b = edges[i]
                    for j in range(i + 1, len(edges)):
                        c, d = edges[j]
                        if a in (c, d) or b in (c, d):
                            continue  # adjacent edges share a vertex
                        if segments_properly_intersect(pts[a].xy, pts[b].xy, pts[c].xy, pts[d].xy, eps_area=eps_area):
                            found_pairs.append(((a, b), (c, d)))
                if found_pairs:
                    sample = ", ".join(f"({a}-{b})x({c}-{d})" for (a, b), (c, d) in found_pairs[:3])
                    extra = f" (+{len(found_pairs) - 3} more)" if len(found_pairs) > 3 else ""
                    issues.append(
                        Issue(
                            rule_id="X_GEOM_EDGE_CROSSING",
                            severity="error",
                            clip_id=clip_id,
                            source_frame_start=sf,
                            source_frame_end=sf,
                            face_uid=face_uid,
                            point_id=found_pairs[0][0][0],
                            field=sk_name,
                            observed=f"{len(found_pairs)} proper crossing(s): {sample}{extra} (scale={scale:.1f}px via {scale_src})",
                            expected=f"non-self-intersecting closed loop for {sk_name} (coincident closed eye/lip allowed)",
                            evidence_ref=ev_ref,
                        )
                    )

            # 2. Inner lip (moitrong 42..49) strictly outside outer lip (moingoai 30..41)
            outer_sk = ctx.cfg.skeletons.get("moingoai")
            inner_sk = ctx.cfg.skeletons.get("moitrong")
            if outer_sk and inner_sk and all(pid in pts for pid in outer_sk.ids):
                outer_poly = [pts[pid].xy for pid in outer_sk.ids]
                margin_px = self.inner_margin_ratio * scale
                for pid in inner_sk.ids:
                    if pid not in pts:
                        continue
                    pt = pts[pid].xy
                    d = point_to_polygon_distance(pt, outer_poly)
                    if d <= margin_px:
                        continue  # touching or within normalized boundary tolerance
                    if not point_in_polygon(pt, outer_poly):
                        issues.append(
                            Issue(
                                rule_id="X_GEOM_INNER_OUTSIDE_OUTER",
                                severity="error",
                                clip_id=clip_id,
                                source_frame_start=sf,
                                source_frame_end=sf,
                                face_uid=face_uid,
                                point_id=pid,
                                field="moitrong",
                                observed=(
                                    f"p{pid} ({pts[pid].visibility}) outside moingoai by "
                                    f"{d / scale:.3f}*S ({d:.1f}px > tol {margin_px:.1f}px)"
                                ),
                                expected=f"moitrong point inside or within {self.inner_margin_ratio:.3f}*S of moingoai boundary",
                                evidence_ref=ev_ref,
                            )
                        )

            # 3. Mirror left/right swap (image coordinates) + monotonic chain reversal (head-aligned)
            for left_name, right_name in (("mattrai", "matphai"), ("longmaytrai", "longmayphai")):
                l_sk = ctx.cfg.skeletons.get(left_name)
                r_sk = ctx.cfg.skeletons.get(right_name)
                if not l_sk or not r_sk:
                    continue
                l_xs = [pts[i].x for i in l_sk.ids if i in pts]
                r_xs = [pts[i].x for i in r_sk.ids if i in pts]
                if l_xs and r_xs:
                    lx_mean = sum(l_xs) / len(l_xs)
                    rx_mean = sum(r_xs) / len(r_xs)
                    if lx_mean > rx_mean + self.mirror_tol_ratio * scale:
                        issues.append(
                            Issue(
                                rule_id="X_GEOM_ORDER_REVERSAL",
                                severity="review",
                                clip_id=clip_id,
                                source_frame_start=sf,
                                source_frame_end=sf,
                                face_uid=face_uid,
                                point_id="",
                                field=f"{left_name}/{right_name}",
                                observed=(
                                    f"centroid x({left_name})={lx_mean:.1f} > x({right_name})={rx_mean:.1f} "
                                    f"(diff={(lx_mean - rx_mean) / scale:.2f}*S)"
                                ),
                                expected="image-left cluster must lie to the left of image-right cluster (guideline §4.3)",
                                evidence_ref=ev_ref,
                            )
                        )

            u_axis, v_axis = _local_head_axes(pts)
            reported_clusters: set[str] = set()
            for sk_name, chain, axis_name, sign in _ORDER_CHAINS:
                if sk_name in reported_clusters:
                    continue
                axis = u_axis if axis_name == "u" else v_axis
                present = [pts[pid] for pid in chain if pid in pts]
                for a_pt, b_pt in zip(present, present[1:]):
                    pa = sign * (a_pt.x * axis[0] + a_pt.y * axis[1])
                    pb = sign * (b_pt.x * axis[0] + b_pt.y * axis[1])
                    tol_ratio = (
                        self.order_tol_visible
                        if (a_pt.visibility == "visible" and b_pt.visibility == "visible")
                        else self.order_tol_occluded
                    )
                    backtrack = pa - pb
                    if backtrack > tol_ratio * scale:
                        reported_clusters.add(sk_name)
                        issues.append(
                            Issue(
                                rule_id="X_GEOM_ORDER_REVERSAL",
                                severity="review",
                                clip_id=clip_id,
                                source_frame_start=sf,
                                source_frame_end=sf,
                                face_uid=face_uid,
                                point_id=f"{a_pt.pid}->{b_pt.pid}",
                                field=sk_name,
                                observed=(
                                    f"p{a_pt.pid}->p{b_pt.pid} backtracks by {backtrack / scale:.3f}*S "
                                    f"(tol {tol_ratio:.3f}*S, vis={a_pt.visibility}/{b_pt.visibility})"
                                ),
                                expected=f"monotonic point order along local head axis '{axis_name}' for {sk_name}",
                                evidence_ref=ev_ref,
                            )
                        )
                        break

        return dedupe(issues)


EXTENSION = GeometryChecker()
