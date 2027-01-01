#!/usr/bin/env python3
"""drawio_polish.py - Lint, anti-overlap edge routing, and theme switcher for .drawio files.

Subcommands:
  lint        Check XML validity, duplicate ports, parallel edge overlaps, swimlane header
              crossings, edge labels on container borders, sibling overlaps, and bounds.
  fix-edges   Align straight 1-to-1 connectors, spread shared/parallel ports cleanly, enable
              orthogonal rounded jumpStyle=arc, and nudge labels clear of container borders.
  theme       Switch diagram background & semantic palette (adaptive, obsidian-dark, dark,
              light, blueprint, paper, or custom --bg #HEX) with matching edge label backgrounds.
  extract-xml Emit compact single-line <mxGraphModel>...</mxGraphModel> for draw.io MCP.

Uses Python 3 standard library only.
"""
from __future__ import annotations

import argparse
import colorsys
import math
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Dict, List, Optional, Tuple

# Palette definitions: each role maps to (fill, stroke, font)
THEMES: Dict[str, Dict] = {
    "adaptive": {
        "background": None,
        "adaptiveColors": "auto",
        "title_font": "#1B1F24",
        "legend_font": "#5A626E",
        "edge_stroke": "#8A94A6",
        "edge_font": "#5A626E",
        "label_bg": "default",
        "divider_stroke": "#D5DAE1",
        "btn_primary": ("#2563EB", "#1D4ED8", "#FFFFFF"),
        "btn_secondary": ("#1E293B", "#0F172A", "#FFFFFF"),
        "roles": {
            "container": ("#F7F8FA", "#D5DAE1", "#1B1F24"),
            "step": ("#EEF4FF", "#9DB8F2", "#1B1F24"),
            "success": ("#E7F6EC", "#8BCB9F", "#1B1F24"),
            "custom": ("#F3EEFF", "#B9A6F0", "#1B1F24"),
            "warning": ("#FFF0E5", "#F0B48A", "#1B1F24"),
            "decision": ("#FFF6E0", "#E8C36A", "#1B1F24"),
            "error": ("#FDECEC", "#EBA3A3", "#1B1F24"),
            "neutral": ("#F2F4F7", "#B8C0CC", "#1B1F24"),
        },
        "edge_roles": {
            "step": ("#5A7EC7", "#3B5998"),
            "success": ("#4A9A67", "#2B6E44"),
            "custom": ("#7E62C7", "#5A429A"),
            "warning": ("#D97D3E", "#B35C1E"),
            "decision": ("#C99B2E", "#8A6814"),
            "error": ("#C94A4A", "#9B2C2C"),
            "neutral": ("#8A94A6", "#5A626E"),
        },
    },
    "obsidian-dark": {
        "background": "#1E1E2E",
        "adaptiveColors": "none",
        "title_font": "#CDD6F4",
        "legend_font": "#A6ADC8",
        "edge_stroke": "#9399B2",
        "edge_font": "#BAC2DE",
        "label_bg": "#1E1E2E",
        "divider_stroke": "#45475A",
        "btn_primary": ("#2563EB", "#89B4FA", "#FFFFFF"),
        "btn_secondary": ("#313244", "#585B70", "#CDD6F4"),
        "roles": {
            "container": ("#252538", "#45475A", "#CDD6F4"),
            "step": ("#1E3A5F", "#89B4FA", "#EBF3FF"),
            "success": ("#1B3B2F", "#A6E3A1", "#E6F9E8"),
            "custom": ("#32294A", "#CBA6F7", "#F3ECFF"),
            "warning": ("#442E24", "#FAB387", "#FFF1E6"),
            "decision": ("#423822", "#F9E2AF", "#FFF8E6"),
            "error": ("#45242B", "#F38BA8", "#FDECEF"),
            "neutral": ("#2D3042", "#7F849C", "#DCE0F0"),
        },
        "edge_roles": {
            "step": ("#89B4FA", "#B4D0FC"),
            "success": ("#A6E3A1", "#C6F0C2"),
            "custom": ("#CBA6F7", "#E0C7FC"),
            "warning": ("#FAB387", "#FCC9A8"),
            "decision": ("#F9E2AF", "#FCEBC4"),
            "error": ("#F38BA8", "#F7AEC2"),
            "neutral": ("#9399B2", "#BAC2DE"),
        },
    },
    "dark": {
        "background": "#0F172A",
        "adaptiveColors": "none",
        "title_font": "#F8FAFC",
        "legend_font": "#94A3B8",
        "edge_stroke": "#94A3B8",
        "edge_font": "#E2E8F0",
        "label_bg": "#0F172A",
        "divider_stroke": "#334155",
        "btn_primary": ("#2563EB", "#60A5FA", "#FFFFFF"),
        "btn_secondary": ("#1E293B", "#475569", "#F8FAFC"),
        "roles": {
            "container": ("#162032", "#334155", "#E2E8F0"),
            "step": ("#1E293B", "#60A5FA", "#F1F5F9"),
            "success": ("#064E3B", "#34D399", "#ECFDF5"),
            "custom": ("#2E1F4F", "#A78BFA", "#F5F3FF"),
            "warning": ("#432417", "#FB923C", "#FFF7ED"),
            "decision": ("#3B2F12", "#FBBF24", "#FEF9C3"),
            "error": ("#450A0A", "#F87171", "#FEE2E2"),
            "neutral": ("#1E293B", "#64748B", "#E2E8F0"),
        },
        "edge_roles": {
            "step": ("#60A5FA", "#93C5FD"),
            "success": ("#34D399", "#6EE7B7"),
            "custom": ("#A78BFA", "#C4B5FD"),
            "warning": ("#FB923C", "#FDBA74"),
            "decision": ("#FBBF24", "#FDE68A"),
            "error": ("#F87171", "#FCA5A5"),
            "neutral": ("#94A3B8", "#CBD5E1"),
        },
    },
    "light": {
        "background": "#FFFFFF",
        "adaptiveColors": "none",
        "title_font": "#0F172A",
        "legend_font": "#475569",
        "edge_stroke": "#475569",
        "edge_font": "#334155",
        "label_bg": "#FFFFFF",
        "divider_stroke": "#CBD5E1",
        "btn_primary": ("#2563EB", "#1D4ED8", "#FFFFFF"),
        "btn_secondary": ("#1E293B", "#0F172A", "#FFFFFF"),
        "roles": {
            "container": ("#F8FAFC", "#CBD5E1", "#0F172A"),
            "step": ("#EFF6FF", "#2563EB", "#0F172A"),
            "success": ("#ECFDF5", "#16A34A", "#064E3B"),
            "custom": ("#F5F3FF", "#7C3AED", "#2E1065"),
            "warning": ("#FFF7ED", "#EA580C", "#431407"),
            "decision": ("#FFFBEB", "#D97706", "#451A03"),
            "error": ("#FEF2F2", "#DC2626", "#7F1D1D"),
            "neutral": ("#F1F5F9", "#64748B", "#0F172A"),
        },
        "edge_roles": {
            "step": ("#2563EB", "#1D4ED8"),
            "success": ("#16A34A", "#15803D"),
            "custom": ("#7C3AED", "#6D28D9"),
            "warning": ("#EA580C", "#C2410C"),
            "decision": ("#D97706", "#B45309"),
            "error": ("#DC2626", "#B91C1C"),
            "neutral": ("#475569", "#334155"),
        },
    },
    "blueprint": {
        "background": "#1E3A5F",
        "adaptiveColors": "none",
        "title_font": "#E0F2FE",
        "legend_font": "#93C5FD",
        "edge_stroke": "#BFDBFE",
        "edge_font": "#E0F2FE",
        "label_bg": "#1E3A5F",
        "divider_stroke": "#60A5FA",
        "btn_primary": ("#0284C7", "#7DD3FC", "#FFFFFF"),
        "btn_secondary": ("#102A43", "#60A5FA", "#E0F2FE"),
        "roles": {
            "container": ("#172E4C", "#60A5FA", "#E0F2FE"),
            "step": ("#1E3A5F", "#7DD3FC", "#E0F2FE"),
            "success": ("#1B435E", "#6EE7B7", "#ECFDF5"),
            "custom": ("#243B64", "#C4B5FD", "#EDE9FE"),
            "warning": ("#2A3B54", "#FDBA74", "#FFEDD5"),
            "decision": ("#1E3A5F", "#FDE047", "#FEF9C3"),
            "error": ("#3F2233", "#FCA5A5", "#FEE2E2"),
            "neutral": ("#163050", "#93C5FD", "#E0F2FE"),
        },
        "edge_roles": {
            "step": ("#7DD3FC", "#BAE6FD"),
            "success": ("#6EE7B7", "#A7F3D0"),
            "custom": ("#C4B5FD", "#DDD6FE"),
            "warning": ("#FDBA74", "#FED7AA"),
            "decision": ("#FDE047", "#FEF08A"),
            "error": ("#FCA5A5", "#FECACA"),
            "neutral": ("#BFDBFE", "#E0F2FE"),
        },
    },
    "paper": {
        "background": "#FFFFFF",
        "adaptiveColors": "none",
        "title_font": "#111827",
        "legend_font": "#4B5563",
        "edge_stroke": "#111827",
        "edge_font": "#111827",
        "label_bg": "#FFFFFF",
        "divider_stroke": "#9CA3AF",
        "btn_primary": ("#111827", "#111827", "#FFFFFF"),
        "btn_secondary": ("#F3F4F6", "#111827", "#111827"),
        "roles": {
            "container": ("#F9FAFB", "#374151", "#111827"),
            "step": ("#FFFFFF", "#111827", "#111827"),
            "success": ("#F3F4F6", "#111827", "#111827"),
            "custom": ("#FFFFFF", "#374151", "#111827"),
            "warning": ("#F9FAFB", "#111827", "#111827"),
            "decision": ("#F3F4F6", "#111827", "#111827"),
            "error": ("#FFFFFF", "#111827", "#111827"),
            "neutral": ("#FFFFFF", "#4B5563", "#111827"),
        },
        "edge_roles": {k: ("#111827", "#111827") for k in ("step", "success", "custom", "warning", "decision", "error", "neutral")},
    },
}


# ---------- Style & XML helpers ----------

def parse_style(style: str) -> Tuple[List[str], Dict[str, str]]:
    """Parse draw.io style string into bare flags and key=value dict (order preserved)."""
    flags: List[str] = []
    kv: Dict[str, str] = {}
    for token in (style or "").split(";"):
        token = token.strip()
        if not token:
            continue
        if "=" in token:
            k, v = token.split("=", 1)
            kv[k.strip()] = v.strip()
        elif token not in flags:
            flags.append(token)
    return flags, kv


def format_style(flags: List[str], kv: Dict[str, str]) -> str:
    parts = list(flags) + [f"{k}={v}" for k, v in kv.items()]
    return ";".join(parts) + (";" if parts else "")


def load_models(path: Path) -> Tuple[ET.ElementTree, ET.Element, List[Tuple[str, str, ET.Element]]]:
    tree = ET.parse(path)
    root = tree.getroot()
    if root.tag == "mxGraphModel":
        return tree, root, [("default", path.stem, root)]
    models: List[Tuple[str, str, ET.Element]] = []
    for idx, diag in enumerate(root.findall("diagram"), start=1):
        model = diag.find("mxGraphModel")
        if model is not None:
            models.append((diag.get("id") or f"p{idx}", diag.get("name") or f"Page {idx}", model))
    if not models:
        fallback = root.find(".//mxGraphModel")
        if fallback is not None:
            models.append(("default", path.stem, fallback))
    if not models:
        raise SystemExit(f"{path}: No uncompressed <mxGraphModel> found (turn off Compressed in draw.io).")
    return tree, root, models


def load_xml(path: Path) -> Tuple[ET.ElementTree, ET.Element, ET.Element]:
    tree, root, models = load_models(path)
    return tree, root, models[0][2]


def write_xml(tree: ET.ElementTree, out_path: Path) -> None:
    ET.indent(tree, space="  ")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    xml_bytes = ET.tostring(tree.getroot(), encoding="utf-8", xml_declaration=False)
    out_path.write_bytes(xml_bytes + b"\n")


def get_cells_with_wrappers(model: ET.Element) -> Tuple[Dict[str, ET.Element], Dict[str, ET.Element]]:
    root = model.find("root")
    if root is None:
        return {}, {}
    cells: Dict[str, ET.Element] = {}
    wrappers: Dict[str, ET.Element] = {}
    for el in root:
        if el.tag == "mxCell" and el.get("id"):
            cid = el.get("id")
            cells[cid] = el
            wrappers[cid] = el
        elif el.tag in ("UserObject", "object") and el.get("id"):
            cid = el.get("id")
            inner = el.find("mxCell")
            if inner is not None:
                cells[cid] = inner
                wrappers[cid] = el
    return cells, wrappers


def get_cells(model: ET.Element) -> Dict[str, ET.Element]:
    cells, _ = get_cells_with_wrappers(model)
    return cells


def get_cell_text(cid: str, cells: Dict[str, ET.Element], wrappers: Dict[str, ET.Element]) -> str:
    w = wrappers.get(cid)
    c = cells.get(cid)
    if w is not None and c is not None and w is not c:
        return w.get("label", "") or ""
    return c.get("value", "") or "" if c is not None else ""


def set_cell_text(cid: str, text: str, cells: Dict[str, ET.Element], wrappers: Dict[str, ET.Element]) -> None:
    w = wrappers.get(cid)
    c = cells.get(cid)
    if w is not None and c is not None and w is not c:
        w.set("label", text)
    elif c is not None:
        c.set("value", text)


def abs_geom(cid: str, cells: Dict[str, ET.Element]) -> Optional[Tuple[float, float, float, float]]:
    cell = cells.get(cid)
    if cell is None or cell.get("vertex") != "1":
        return None
    g = cell.find("mxGeometry")
    if g is None:
        return None
    x = float(g.get("x", 0) or 0)
    y = float(g.get("y", 0) or 0)
    w = float(g.get("width", 0) or 0)
    h = float(g.get("height", 0) or 0)
    parent = cell.get("parent")
    seen = {cid}
    while parent in cells and parent not in seen:
        seen.add(parent)
        pcell = cells[parent]
        if pcell.get("vertex") != "1":
            break
        pg = pcell.find("mxGeometry")
        if pg is not None:
            x += float(pg.get("x", 0) or 0)
            y += float(pg.get("y", 0) or 0)
        parent = pcell.get("parent")
    return x, y, w, h


def is_divider_line(cell: ET.Element) -> bool:
    flags, _ = parse_style(cell.get("style", ""))
    return "line" in flags


def is_lifeline(cell: ET.Element) -> bool:
    _, kv = parse_style(cell.get("style", ""))
    return kv.get("shape") == "umlLifeline"


def is_sequence_overlay(cell: ET.Element) -> bool:
    _, kv = parse_style(cell.get("style", ""))
    return kv.get("shape") in ("umlLifeline", "umlFrame", "note")


def is_sequence_edge(cell: ET.Element, cells: Dict[str, ET.Element]) -> bool:
    _, kv = parse_style(cell.get("style", ""))
    if kv.get("edgeStyle") == "sequenceEdgeStyle":
        return True
    src = cells.get(cell.get("source") or "")
    dst = cells.get(cell.get("target") or "")
    if (src is not None and is_lifeline(src)) or (dst is not None and is_lifeline(dst)):
        return True
    return False


def is_container(cell: ET.Element) -> bool:
    flags, kv = parse_style(cell.get("style", ""))
    return ("swimlane" in flags or "group" in flags or kv.get("container") == "1") and not is_lifeline(cell)


def is_nav_button(cid: str, cell: ET.Element) -> bool:
    return cid.startswith("btn_")


def is_text_only(cell: ET.Element) -> bool:
    flags, _ = parse_style(cell.get("style", ""))
    return "text" in flags and "swimlane" not in flags


def header_rect(cell: ET.Element, rect: Tuple[float, float, float, float]) -> Optional[Tuple[float, float, float, float]]:
    flags, kv = parse_style(cell.get("style", ""))
    if "swimlane" not in flags:
        return None
    start_size = float(kv.get("startSize", 26) or 26)
    x, y, w, h = rect
    if kv.get("horizontal", "1") == "0":
        return (x, y, start_size, h)
    return (x, y, w, start_size)


def ancestor_chain(cid: str, cells: Dict[str, ET.Element]) -> List[str]:
    chain = []
    cur = cid
    seen = set()
    while cur in cells and cur not in seen:
        seen.add(cur)
        chain.append(cur)
        cur = cells[cur].get("parent", "")
    return chain


def lca_container(a: str, b: str, cells: Dict[str, ET.Element]) -> str:
    anc_a = ancestor_chain(cells[a].get("parent", "1"), cells)
    anc_b = set(ancestor_chain(cells[b].get("parent", "1"), cells))
    for node in anc_a:
        if node in anc_b and (node == "1" or is_container(cells[node])):
            return node
    return "1"


def attach_point(cell: ET.Element, rect: Tuple[float, float, float, float],
                 fx: Optional[float], fy: Optional[float],
                 other_center: Tuple[float, float]) -> Tuple[float, float, str]:
    x, y, w, h = rect
    if fx is None or fy is None:
        cx, cy = x + w / 2, y + h / 2
        dx, dy = other_center[0] - cx, other_center[1] - cy
        if abs(dx) / max(w, 1.0) > abs(dy) / max(h, 1.0):
            fx, fy = (1.0, 0.5) if dx >= 0 else (0.0, 0.5)
        else:
            fx, fy = (0.5, 1.0) if dy >= 0 else (0.5, 0.0)
    side = "other"
    if abs(fy - 0.0) < 0.01:
        side = "top"
    elif abs(fy - 1.0) < 0.01:
        side = "bottom"
    elif abs(fx - 0.0) < 0.01:
        side = "left"
    elif abs(fx - 1.0) < 0.01:
        side = "right"
    return (x + w * fx, y + h * fy, side)


def parse_opt_float(kv: Dict[str, str], key: str) -> Optional[float]:
    if key in kv:
        try:
            return float(kv[key])
        except ValueError:
            return None
    return None


def rects_overlap(a: Tuple[float, float, float, float], b: Tuple[float, float, float, float], pad: float = 0.0) -> bool:
    ax, ay, aw, ah = a
    bx, by, bw, bh = b
    return (ax + pad < bx + bw and ax + aw - pad > bx and ay + pad < by + bh and ay + ah - pad > by)


def seg_intersects_rect(p1: Tuple[float, float], p2: Tuple[float, float],
                        r: Tuple[float, float, float, float]) -> bool:
    rx, ry, rw, rh = r
    x1, y1 = p1
    x2, y2 = p2
    if max(x1, x2) <= rx or min(x1, x2) >= rx + rw or max(y1, y2) <= ry or min(y1, y2) >= ry + rh:
        return False
    # Exact check for axis-aligned or diagonal segment via sampling + Liang-Barsky
    dx, dy = x2 - x1, y2 - y1
    t0, t1 = 0.0, 1.0
    for p, q in ((-dx, x1 - rx), (dx, rx + rw - x1), (-dy, y1 - ry), (dy, ry + rh - y1)):
        if p == 0:
            if q <= 0:
                return False
        else:
            t = q / p
            if p < 0:
                if t > t1:
                    return False
                if t > t0:
                    t0 = t
            else:
                if t < t0:
                    return False
                if t < t1:
                    t1 = t
    return t0 < t1


def strip_html(val: str) -> str:
    txt = re.sub(r"<[^>]+>", " ", val or "")
    return re.sub(r"\s+", " ", txt).strip()


# ---------- Color & theme helpers ----------

def hex_to_rgb(h: str) -> Optional[Tuple[float, float, float]]:
    m = re.fullmatch(r"#?([0-9a-fA-F]{6})", (h or "").strip())
    if not m:
        return None
    s = m.group(1)
    return (int(s[0:2], 16) / 255.0, int(s[2:4], 16) / 255.0, int(s[4:6], 16) / 255.0)


def rel_luminance(hex_color: str) -> float:
    rgb = hex_to_rgb(hex_color)
    if not rgb:
        return 1.0
    def lin(c: float) -> float:
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (lin(c) for c in rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def classify_color_role(hex_color: Optional[str], fallback: str = "neutral") -> str:
    if not hex_color or hex_color in ("none", "default", "inherit"):
        return fallback
    rgb = hex_to_rgb(hex_color)
    if not rgb:
        return fallback
    h, s, v = colorsys.rgb_to_hsv(*rgb)
    hue = h * 360.0
    # Low saturation -> neutral gray
    if s < 0.14:
        return "neutral"
    if 190 <= hue < 245:
        return "step"
    if 95 <= hue < 190:
        return "success"
    if 245 <= hue < 315:
        return "custom"
    if 12 <= hue < 36:
        return "warning"
    if 36 <= hue < 70:
        return "decision"
    if hue < 12 or hue >= 315:
        return "error"
    return fallback


def recolor_neutral_html_colors(text: str, new_hex: str) -> str:
    if not text or "#" not in text:
        return text

    def _repl(m: re.Match) -> str:
        prefix, col = m.group(1), m.group(2)
        rgb = hex_to_rgb(col)
        if not rgb:
            return m.group(0)
        _, s, _ = colorsys.rgb_to_hsv(*rgb)
        if s < 0.45:
            return f"{prefix}{new_hex}"
        return m.group(0)

    out = re.sub(r"(color\s*:\s*)(#[0-9a-fA-F]{6})", _repl, text, flags=re.IGNORECASE)
    out = re.sub(r"(color\s*=\s*['\"]?)(#[0-9a-fA-F]{6})", _repl, out, flags=re.IGNORECASE)
    return out


# ---------- Subcommand: lint ----------

def run_lint(path: Path, strict: bool) -> int:
    _, _, models = load_models(path)
    multi = len(models) > 1
    fails: List[str] = []
    warns: List[str] = []

    for diag_id, _diag_name, model in models:
        prefix = f"[{diag_id}] " if multi else ""
        cells, wrappers = get_cells_with_wrappers(model)

        geom_map: Dict[str, Tuple[float, float, float, float]] = {}
        containers: Dict[str, Tuple[float, float, float, float]] = {}
        for cid, c in cells.items():
            if c.get("vertex") == "1":
                r = abs_geom(cid, cells)
                if r is not None:
                    geom_map[cid] = r
                    if is_container(c):
                        containers[cid] = r

        # 1. Sibling overlap & child out-of-bounds
        by_parent: Dict[str, List[str]] = {}
        for cid, c in cells.items():
            if cid in geom_map and not is_text_only(c) and not is_divider_line(c):
                by_parent.setdefault(c.get("parent", "1"), []).append(cid)

        for pid, kids in by_parent.items():
            for i in range(len(kids)):
                for j in range(i + 1, len(kids)):
                    a, b = kids[i], kids[j]
                    if is_sequence_overlay(cells[a]) or is_sequence_overlay(cells[b]):
                        continue
                    if rects_overlap(geom_map[a], geom_map[b], pad=1.0):
                        fails.append(f"[FAIL] {prefix}SIBLING_OVERLAP: '{a}' overlaps sibling '{b}'")
            if pid in containers:
                px, py, pw, ph = containers[pid]
                hrect = header_rect(cells[pid], containers[pid])
                for k in kids:
                    kx, ky, kw, kh = geom_map[k]
                    if kx < px - 0.5 or ky < py - 0.5 or kx + kw > px + pw + 0.5 or ky + kh > py + ph + 0.5:
                        fails.append(f"[FAIL] {prefix}CHILD_OUT_OF_BOUNDS: '{k}' overflows parent container '{pid}'")
                    if hrect and rects_overlap(geom_map[k], hrect, pad=1.0):
                        fails.append(f"[FAIL] {prefix}CHILD_IN_HEADER: '{k}' overlaps header of swimlane '{pid}'")

        # 2. Edge checks
        ports_used: Dict[Tuple[str, str], List[Tuple[float, float, str]]] = {}
        pair_edges: Dict[Tuple[str, str], List[str]] = {}

        for cid, c in cells.items():
            if c.get("edge") != "1":
                continue
            g = c.find("mxGeometry")
            if g is None or g.get("relative") != "1":
                fails.append(f"[FAIL] {prefix}INVALID_EDGE_GEOMETRY: edge '{cid}' missing <mxGeometry relative=\"1\" as=\"geometry\"/>")
            flags, kv = parse_style(c.get("style", ""))
            if kv.get("html") != "1":
                warns.append(f"[WARN] {prefix}MISSING_HTML_FLAG: edge '{cid}' missing html=1")
            src, dst = c.get("source"), c.get("target")
            if src not in geom_map or dst not in geom_map:
                fails.append(f"[FAIL] {prefix}DANGLING_EDGE: edge '{cid}' references missing source='{src}' or target='{dst}'")
                continue

            if is_sequence_edge(c, cells):
                continue

            sr, dr = geom_map[src], geom_map[dst]
            sc = (sr[0] + sr[2] / 2, sr[1] + sr[3] / 2)
            dc = (dr[0] + dr[2] / 2, dr[1] + dr[3] / 2)
            p1x, p1y, s_side = attach_point(cells[src], sr, parse_opt_float(kv, "exitX"), parse_opt_float(kv, "exitY"), dc)
            p2x, p2y, d_side = attach_point(cells[dst], dr, parse_opt_float(kv, "entryX"), parse_opt_float(kv, "entryY"), sc)

            # Track ports for duplicate check
            ports_used.setdefault((src, s_side), []).append((p1x, p1y, cid))
            ports_used.setdefault((dst, d_side), []).append((p2x, p2y, cid))

            # Track parallel edges
            key = (min(src, dst), max(src, dst))
            pair_edges.setdefault(key, []).append(cid)

            # Check orthogonal segments for swimlane header crossing
            if abs(p1x - p2x) < 2.0 or abs(p1y - p2y) < 2.0:
                segs = [((p1x, p1y), (p2x, p2y))]
            else:
                mid_y = (p1y + p2y) / 2.0
                segs = [((p1x, p1y), (p1x, mid_y)), ((p1x, mid_y), (p2x, mid_y)), ((p2x, mid_y), (p2x, p2y))]

            label = strip_html(get_cell_text(cid, cells, wrappers))
            for ctid, ctr in containers.items():
                hr = header_rect(cells[ctid], ctr)
                if hr is not None:
                    if any(seg_intersects_rect(a, b, hr) for a, b in segs):
                        fails.append(
                            f"[FAIL] {prefix}HEADER_CROSSING: edge '{cid}' ({label or src+'->'+dst}) "
                            f"crosses header of swimlane '{ctid}'"
                        )

            # Check edge label near container borders
            if label:
                rel_x = float(g.get("x", 0) or 0) if g is not None else 0.0
                t = max(0.0, min(1.0, (rel_x + 1.0) / 2.0))
                lx = p1x + (p2x - p1x) * t
                ly = p1y + (p2y - p1y) * t
                for ctid, (cx, cy, cw, ch) in containers.items():
                    if cx - 10 <= lx <= cx + cw + 10:
                        if abs(ly - cy) < 13 or abs(ly - (cy + ch)) < 13:
                            warns.append(
                                f"[WARN] {prefix}LABEL_ON_BORDER: edge '{cid}' label \"{label}\" sits at y={ly:.0f}, "
                                f"too close to horizontal border of '{ctid}'"
                            )
                    if cy - 10 <= ly <= cy + ch + 10:
                        if abs(lx - cx) < 13 or abs(lx - (cx + cw)) < 13:
                            warns.append(
                                f"[WARN] {prefix}LABEL_ON_BORDER: edge '{cid}' label \"{label}\" sits at x={lx:.0f}, "
                                f"too close to vertical border of '{ctid}'"
                            )

        # Duplicate port check
        for (nid, side), pts in ports_used.items():
            if len(pts) < 2:
                continue
            for i in range(len(pts)):
                for j in range(i + 1, len(pts)):
                    x1, y1, e1 = pts[i]
                    x2, y2, e2 = pts[j]
                    if math.hypot(x2 - x1, y2 - y1) < 12.0:
                        fails.append(
                            f"[FAIL] {prefix}DUPLICATE_PORT: edges '{e1}' and '{e2}' share {side} port on '{nid}' "
                            f"(dist={math.hypot(x2 - x1, y2 - y1):.1f}px)"
                        )

        # Parallel edge check
        for (a, b), eids in pair_edges.items():
            if len(eids) >= 2:
                # Verify they don't share near-identical midpoints
                mids = []
                for eid in eids:
                    ec = cells[eid]
                    _, kv = parse_style(ec.get("style", ""))
                    sr, dr = geom_map[ec.get("source")], geom_map[ec.get("target")]
                    p1x, p1y, _ = attach_point(cells[ec.get("source")], sr, parse_opt_float(kv, "exitX"), parse_opt_float(kv, "exitY"), (dr[0]+dr[2]/2, dr[1]+dr[3]/2))
                    p2x, p2y, _ = attach_point(cells[ec.get("target")], dr, parse_opt_float(kv, "entryX"), parse_opt_float(kv, "entryY"), (sr[0]+sr[2]/2, sr[1]+sr[3]/2))
                    mids.append((eid, (p1x + p2x) / 2, (p1y + p2y) / 2))
                for i in range(len(mids)):
                    for j in range(i + 1, len(mids)):
                        if math.hypot(mids[j][1] - mids[i][1], mids[j][2] - mids[i][2]) < 14.0:
                            fails.append(
                                f"[FAIL] {prefix}PARALLEL_EDGE_OVERLAP: parallel edges '{mids[i][0]}' and '{mids[j][0]}' "
                                f"between '{a}' and '{b}' overlap"
                            )

    page_info = f" ({len(models)} pages)" if multi else ""
    print(f"Lint report for {path.name}{page_info}: {len(fails)} FAIL, {len(warns)} WARN")
    for line in fails:
        print(" ", line)
    for line in warns:
        print(" ", line)
    if not fails and not warns:
        print("  ALL CHECKS PASSED (0 overlaps, 0 header crossings, 0 duplicate ports, 0 border labels)")
    return 1 if (fails or (strict and warns)) else 0


# ---------- Subcommand: fix-edges ----------

def run_fix_edges(in_path: Path, out_path: Path, jump_style: str, margin: float) -> int:
    tree, _, models = load_models(in_path)
    total_fixed = 0
    total_seq_preserved = 0

    for _diag_id, _diag_name, model in models:
        cells, wrappers = get_cells_with_wrappers(model)

        geom_map: Dict[str, Tuple[float, float, float, float]] = {}
        containers: Dict[str, Tuple[float, float, float, float]] = {}
        for cid, c in cells.items():
            if c.get("vertex") == "1":
                r = abs_geom(cid, cells)
                if r is not None:
                    geom_map[cid] = r
                    if is_container(c):
                        containers[cid] = r

        bg = model.get("background")
        label_bg = bg if bg else "default"

        # Collect edges and pick optimal facing side
        edges_info: List[Dict] = []
        pair_buckets: Dict[Tuple[str, str], List[Dict]] = {}
        for cid, c in cells.items():
            if c.get("edge") != "1":
                continue
            src, dst = c.get("source"), c.get("target")
            if src not in geom_map or dst not in geom_map:
                continue

            if is_sequence_edge(c, cells):
                flags, kv = parse_style(c.get("style", ""))
                kv["html"] = "1"
                kv["labelBackgroundColor"] = label_bg
                kv["defaultLabelBackgroundColor"] = "page"
                c.set("style", format_style(flags, kv))
                total_seq_preserved += 1
                continue

            # Fix edge parent to lowest common ancestor container
            c.set("parent", lca_container(src, dst, cells))
            sr, dr = geom_map[src], geom_map[dst]

            if src == dst:
                info = {
                    "id": cid, "cell": c, "src": src, "dst": dst,
                    "s_side": "right", "d_side": "right", "orient": "SELF",
                    "sr": sr, "dr": dr,
                    "exitX": 1.0, "exitY": 0.25, "entryX": 1.0, "entryY": 0.75,
                }
                edges_info.append(info)
                continue

            scx, scy = sr[0] + sr[2] / 2, sr[1] + sr[3] / 2
            dcx, dcy = dr[0] + dr[2] / 2, dr[1] + dr[3] / 2

            # Determine dominant axis using edge-to-edge gap (better for wide layer boxes)
            vert_gap = max(dr[1] - (sr[1] + sr[3]), sr[1] - (dr[1] + dr[3]))
            horiz_gap = max(dr[0] - (sr[0] + sr[2]), sr[0] - (dr[0] + dr[2]))
            if vert_gap >= horiz_gap:
                if dcy >= scy:
                    s_side, d_side = "bottom", "top"
                else:
                    s_side, d_side = "top", "bottom"
                orient = "V"
            else:
                if dcx >= scx:
                    s_side, d_side = "right", "left"
                else:
                    s_side, d_side = "left", "right"
                orient = "H"

            info = {
                "id": cid, "cell": c, "src": src, "dst": dst,
                "s_side": s_side, "d_side": d_side, "orient": orient,
                "sr": sr, "dr": dr,
                "exitX": None, "exitY": None, "entryX": None, "entryY": None,
            }
            edges_info.append(info)
            pair_buckets.setdefault((min(src, dst), max(src, dst)), []).append(info)

        # First pass: compute ideal straight-line coordinates where boxes overlap
        for info in edges_info:
            if info["orient"] == "SELF":
                continue
            sr, dr = info["sr"], info["dr"]
            if info["orient"] == "V":
                ov_l = max(sr[0], dr[0])
                ov_r = min(sr[0] + sr[2], dr[0] + dr[2])
                if ov_r - ov_l >= 16.0:
                    mid_x = (ov_l + ov_r) / 2.0
                    info["exitX"] = (mid_x - sr[0]) / sr[2]
                    info["entryX"] = (mid_x - dr[0]) / dr[2]
                else:
                    info["exitX"] = 0.5
                    info["entryX"] = 0.5
                info["exitY"] = 1.0 if info["s_side"] == "bottom" else 0.0
                info["entryY"] = 0.0 if info["d_side"] == "top" else 1.0
            else:
                ov_t = max(sr[1], dr[1])
                ov_b = min(sr[1] + sr[3], dr[1] + dr[3])
                if ov_b - ov_t >= 16.0:
                    mid_y = (ov_t + ov_b) / 2.0
                    info["exitY"] = (mid_y - sr[1]) / sr[3]
                    info["entryY"] = (mid_y - dr[1]) / dr[3]
                else:
                    info["exitY"] = 0.5
                    info["entryY"] = 0.5
                info["exitX"] = 1.0 if info["s_side"] == "right" else 0.0
                info["entryX"] = 0.0 if info["d_side"] == "left" else 1.0

        # Separate parallel edges between same unordered node pair
        for _, bucket in pair_buckets.items():
            if len(bucket) < 2:
                continue
            k = len(bucket)
            for idx, info in enumerate(bucket):
                frac = margin + (1.0 - 2.0 * margin) * (idx + 0.5) / k
                if info["orient"] == "V":
                    ov_l = max(info["sr"][0], info["dr"][0])
                    ov_r = min(info["sr"][0] + info["sr"][2], info["dr"][0] + info["dr"][2])
                    if ov_r - ov_l >= 30.0:
                        px = ov_l + (ov_r - ov_l) * frac
                        info["exitX"] = (px - info["sr"][0]) / info["sr"][2]
                        info["entryX"] = (px - info["dr"][0]) / info["dr"][2]
                    else:
                        info["exitX"] = frac
                        info["entryX"] = frac
                else:
                    ov_t = max(info["sr"][1], info["dr"][1])
                    ov_b = min(info["sr"][1] + info["sr"][3], info["dr"][1] + info["dr"][3])
                    if ov_b - ov_t >= 30.0:
                        py = ov_t + (ov_b - ov_t) * frac
                        info["exitY"] = (py - info["sr"][1]) / info["sr"][3]
                        info["entryY"] = (py - info["dr"][1]) / info["dr"][3]
                    else:
                        info["exitY"] = frac
                        info["entryY"] = frac

        # Second pass: resolve any crowded ports on each (node, side)
        side_slots: Dict[Tuple[str, str], List[Tuple[Dict, str]]] = {}
        for info in edges_info:
            if info["orient"] == "SELF":
                continue
            side_slots.setdefault((info["src"], info["s_side"]), []).append((info, "src"))
            side_slots.setdefault((info["dst"], info["d_side"]), []).append((info, "dst"))

        for (nid, side), entries in side_slots.items():
            if len(entries) < 2:
                continue
            nr = geom_map[nid]
            is_vert_side = side in ("top", "bottom")
            length = nr[2] if is_vert_side else nr[3]

            def sort_key(item: Tuple[Dict, str]) -> float:
                inf, role = item
                other_r = inf["dr"] if role == "src" else inf["sr"]
                return (other_r[0] + other_r[2] / 2) if is_vert_side else (other_r[1] + other_r[3] / 2)

            entries.sort(key=sort_key)
            min_gap_frac = min(0.18, 22.0 / max(length, 1.0))

            # Check if ideal positions already have enough clearance
            coords = []
            for inf, role in entries:
                if role == "src":
                    coords.append(inf["exitX"] if is_vert_side else inf["exitY"])
                else:
                    coords.append(inf["entryX"] if is_vert_side else inf["entryY"])
            crowded = any(abs(coords[i + 1] - coords[i]) < min_gap_frac for i in range(len(coords) - 1))
            if crowded:
                k = len(entries)
                for idx, (inf, role) in enumerate(entries):
                    pos = margin + (1.0 - 2.0 * margin) * (idx + 0.5) / k
                    if role == "src":
                        if is_vert_side:
                            inf["exitX"] = pos
                        else:
                            inf["exitY"] = pos
                    else:
                        if is_vert_side:
                            inf["entryX"] = pos
                        else:
                            inf["entryY"] = pos

        # Apply normalized styles, ports, clean mxGeometry, and nudge labels off container borders
        for info in edges_info:
            cell = info["cell"]
            flags, kv = parse_style(cell.get("style", ""))
            kv["edgeStyle"] = "orthogonalEdgeStyle"
            kv["rounded"] = "1"
            kv["orthogonalLoop"] = "1"
            kv["jettySize"] = "auto"
            kv["html"] = "1"
            kv["jumpStyle"] = jump_style
            kv["jumpSize"] = "10"
            kv["labelBackgroundColor"] = label_bg
            kv["defaultLabelBackgroundColor"] = "page"
            kv["labelPlacement"] = "auto"
            kv.pop("libavoidRouting", None)
            kv["exitX"] = f"{info['exitX']:.4f}"
            kv["exitY"] = f"{info['exitY']:.4f}"
            kv["exitDx"] = "0"
            kv["exitDy"] = "0"
            kv["entryX"] = f"{info['entryX']:.4f}"
            kv["entryY"] = f"{info['entryY']:.4f}"
            kv["entryDx"] = "0"
            kv["entryDy"] = "0"
            cell.set("style", format_style(flags, kv))

            g = cell.find("mxGeometry")
            if g is None:
                g = ET.SubElement(cell, "mxGeometry")
            g.set("relative", "1")
            g.set("as", "geometry")
            # Drop stale empty/auto waypoints
            for arr in list(g.findall("Array")):
                g.remove(arr)

            # Nudge label away from container borders if needed
            if strip_html(get_cell_text(info["id"], cells, wrappers)):
                sr, dr = info["sr"], info["dr"]
                p1x, p1y = sr[0] + sr[2] * info["exitX"], sr[1] + sr[3] * info["exitY"]
                p2x, p2y = dr[0] + dr[2] * info["entryX"], dr[1] + dr[3] * info["entryY"]

                def label_clear(rel_x: float) -> bool:
                    t = (rel_x + 1.0) / 2.0
                    lx = p1x + (p2x - p1x) * t
                    ly = p1y + (p2y - p1y) * t
                    for cx, cy, cw, ch in containers.values():
                        if cx - 10 <= lx <= cx + cw + 10 and (abs(ly - cy) < 13 or abs(ly - (cy + ch)) < 13):
                            return False
                        if cy - 10 <= ly <= cy + ch + 10 and (abs(lx - cx) < 13 or abs(lx - (cx + cw)) < 13):
                            return False
                    return True

                cur_rx = float(g.get("x", 0) or 0)
                if not label_clear(cur_rx):
                    chosen = cur_rx
                    for cand in (0.0, -0.25, 0.25, -0.45, 0.45, -0.6, 0.6):
                        if label_clear(cand):
                            chosen = cand
                            break
                    if chosen != 0.0:
                        g.set("x", f"{chosen:.2f}")
                    elif "x" in g.attrib:
                        del g.attrib["x"]

        total_fixed += len(edges_info)

    write_xml(tree, out_path)
    extra = f", preserved {total_seq_preserved} sequence edges" if total_seq_preserved else ""
    page_info = f" across {len(models)} pages" if len(models) > 1 else ""
    print(f"Fixed {total_fixed} edges{page_info}{extra} -> {out_path}")
    return 0


# ---------- Subcommand: theme ----------

def run_theme(in_path: Path, out_path: Path, preset: str, custom_bg: Optional[str]) -> int:
    if preset not in THEMES:
        raise SystemExit(f"Unknown preset '{preset}'. Choose one of: {', '.join(THEMES)}")
    theme = THEMES[preset]
    tree, _, models = load_models(in_path)

    page_bg = custom_bg if custom_bg else theme["background"]
    if page_bg:
        if not re.fullmatch(r"#[0-9a-fA-F]{6}", page_bg):
            raise SystemExit(f"Invalid --bg hex color '{page_bg}'. Expected format #RRGGBB.")
        label_bg = page_bg
        is_dark = rel_luminance(page_bg) < 0.45
    else:
        label_bg = theme["label_bg"]
        is_dark = False

    title_font = theme["title_font"]
    legend_font = theme["legend_font"]
    if custom_bg:
        if is_dark and rel_luminance(title_font) < 0.45:
            title_font, legend_font = "#F1F5F9", "#94A3B8"
        elif not is_dark and rel_luminance(title_font) > 0.55:
            title_font, legend_font = "#0F172A", "#475569"

    for _diag_id, _diag_name, model in models:
        if page_bg:
            model.set("background", page_bg)
            model.set("adaptiveColors", "none")
        else:
            if "background" in model.attrib:
                del model.attrib["background"]
            model.set("adaptiveColors", theme["adaptiveColors"])

        cells, wrappers = get_cells_with_wrappers(model)
        for cid, c in cells.items():
            if cid in ("0", "1"):
                continue
            flags, kv = parse_style(c.get("style", ""))
            role = kv.get("ddRole")

            if c.get("vertex") == "1":
                if is_divider_line(c):
                    kv["fillColor"] = "none"
                    kv["strokeColor"] = theme["divider_stroke"]
                    kv["ddRole"] = "divider"
                elif is_nav_button(cid, c) or role in ("btn_primary", "btn_secondary"):
                    btn_role = "btn_secondary" if (cid == "btn_home" or role == "btn_secondary") else "btn_primary"
                    fill, stroke, font = theme[btn_role]
                    kv["fillColor"] = fill
                    kv["strokeColor"] = stroke
                    kv["fontColor"] = font
                    kv["ddRole"] = btn_role
                elif is_lifeline(c):
                    if role not in theme["roles"]:
                        role = "step"
                    fill, stroke, font = theme["roles"][role]
                    kv["fillColor"] = fill
                    kv["strokeColor"] = stroke
                    kv["fontColor"] = font
                    kv["ddRole"] = role
                elif is_text_only(c):
                    fs = float(kv.get("fontSize", 12) or 12)
                    kv["fontColor"] = title_font if fs >= 16 or "title" in cid.lower() else legend_font
                    kv["ddRole"] = "title" if fs >= 16 or "title" in cid.lower() else "legend"
                elif is_container(c):
                    fill, stroke, font = theme["roles"]["container"]
                    kv["fillColor"] = fill
                    kv["strokeColor"] = stroke
                    kv["fontColor"] = font
                    if "swimlaneFillColor" in kv:
                        kv["swimlaneFillColor"] = fill
                    kv["ddRole"] = "container"
                else:
                    if role not in theme["roles"]:
                        role = classify_color_role(kv.get("fillColor") or kv.get("strokeColor"), fallback="step")
                    fill, stroke, font = theme["roles"][role]
                    kv["fillColor"] = fill
                    kv["strokeColor"] = stroke
                    kv["fontColor"] = font
                    kv["ddRole"] = role
                c.set("style", format_style(flags, kv))

                txt = get_cell_text(cid, cells, wrappers)
                new_txt = recolor_neutral_html_colors(txt, legend_font)
                if new_txt != txt:
                    set_cell_text(cid, new_txt, cells, wrappers)
            elif c.get("edge") == "1":
                if role not in theme["edge_roles"]:
                    role = classify_color_role(kv.get("strokeColor") or kv.get("fontColor"), fallback="neutral")
                stroke, font = theme["edge_roles"][role]
                kv["strokeColor"] = stroke
                kv["fontColor"] = font
                kv["labelBackgroundColor"] = label_bg
                kv["defaultLabelBackgroundColor"] = "page"
                kv["ddRole"] = role
                c.set("style", format_style(flags, kv))

                txt = get_cell_text(cid, cells, wrappers)
                new_txt = recolor_neutral_html_colors(txt, font)
                if new_txt != txt:
                    set_cell_text(cid, new_txt, cells, wrappers)

    write_xml(tree, out_path)
    page_info = f" ({len(models)} pages)" if len(models) > 1 else ""
    print(f"Applied theme '{preset}'" + (f" (bg={page_bg})" if page_bg else " (adaptive)") + f"{page_info} -> {out_path}")
    return 0


# ---------- Subcommand: extract-xml ----------

def run_extract_xml(path: Path, page: Optional[str] = None) -> int:
    _, _, models = load_models(path)
    selected = models[0][2]
    if page is not None:
        matched = None
        for diag_id, _diag_name, model in models:
            if diag_id == page:
                matched = model
                break
        if matched is None and page.isdigit():
            idx = int(page) - 1
            if 0 <= idx < len(models):
                matched = models[idx][2]
        if matched is None:
            avail = ", ".join(f"{i+1}:{mid}" for i, (mid, _, _) in enumerate(models))
            raise SystemExit(f"{path}: page '{page}' not found. Available: {avail}")
        selected = matched
    xml_str = ET.tostring(selected, encoding="unicode")
    # Collapse inter-tag whitespace for clean single-line MCP payload
    xml_str = re.sub(r">\s+<", "><", xml_str).strip()
    print(xml_str)
    return 0


# ---------- CLI ----------

def main() -> int:
    ap = argparse.ArgumentParser(description="Lint, polish edge routing, and re-theme draw.io diagrams.")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_lint = sub.add_parser("lint", help="Check diagram for overlaps, duplicate ports, and border collisions.")
    p_lint.add_argument("file", type=Path)
    p_lint.add_argument("--strict", action="store_true", help="Exit non-zero on warnings too.")

    p_fix = sub.add_parser("fix-edges", help="Align straight edges, spread shared ports, add jumpStyle arcs.")
    p_fix.add_argument("file", type=Path)
    p_fix.add_argument("-o", "--output", type=Path, help="Output path (defaults to in-place).")
    p_fix.add_argument("--jump-style", choices=["arc", "gap", "sharp"], default="arc")
    p_fix.add_argument("--margin", type=float, default=0.15)

    p_theme = sub.add_parser("theme", help="Switch background and role-based color palette.")
    p_theme.add_argument("file", type=Path)
    p_theme.add_argument("--preset", choices=list(THEMES.keys()), default="obsidian-dark")
    p_theme.add_argument("--bg", help="Override page background hex color (e.g. #181825).")
    p_theme.add_argument("-o", "--output", type=Path, help="Output path (defaults to in-place).")

    p_ext = sub.add_parser("extract-xml", help="Print compact <mxGraphModel> XML for draw.io MCP.")
    p_ext.add_argument("file", type=Path)
    p_ext.add_argument("--page", help="Diagram page ID or 1-based index (defaults to first page).")

    args = ap.parse_args()
    if args.cmd == "lint":
        return run_lint(args.file, args.strict)
    if args.cmd == "fix-edges":
        return run_fix_edges(args.file, args.output or args.file, args.jump_style, args.margin)
    if args.cmd == "theme":
        return run_theme(args.file, args.output or args.file, args.preset, args.bg)
    if args.cmd == "extract-xml":
        return run_extract_xml(args.file, args.page)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
