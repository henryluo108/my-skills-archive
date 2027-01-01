#!/usr/bin/env python3
"""Detect and crop PDF figure/table regions without saving full-page images."""

import argparse
import base64
import io
import json
import os
import re
import sys
from pathlib import Path

try:
    import fitz
except ImportError:
    sys.exit("PyMuPDF is required: pip3 install pymupdf")

try:
    from PIL import Image
except ImportError:
    Image = None

CAPTION_RE = re.compile(
    r"^\s*(Figure|Fig\.?|Table|TABLE|图|表)\s*([0-9]+(?:\.[0-9]+)*|[IVX]+)\b"
    r"\s*[:.．]?\s*(.*)",
    re.S,
)
CROSSREF_VERBS = {
    "shows", "show", "illustrates", "illustrate", "depicts", "depict",
    "presents", "present", "lists", "list", "demonstrates", "demonstrate",
    "compares", "compare", "summarizes", "summarize", "gives", "give",
    "provides", "provide", "contains", "contain", "describes", "describe",
    "reports", "report", "displays", "display", "indicates", "indicate",
}


def norm_label(kind_word, num):
    kw = kind_word.lower()
    kind = "table" if kw in ("table", "表") else "figure"
    prefix = "Table" if kind == "table" else "Figure"
    return kind, f"{prefix} {num}"


def get_captions(page):
    caps = []
    for b in page.get_text("blocks"):
        x0, y0, x1, y1, text, bno, btype = b[:7]
        if btype != 0:
            continue
        t = text.strip()
        m = CAPTION_RE.match(t)
        if not m:
            continue
        rest = m.group(3).strip().split()
        first_word = re.sub(r"[^a-z]", "", rest[0].lower()) if rest else ""
        if first_word in CROSSREF_VERBS and len(t) > 120:
            continue
        kind, label = norm_label(m.group(1), m.group(2))
        caps.append({
            "kind": kind,
            "label": label,
            "page": page.number + 1,
            "caption": " ".join(t.split()),
            "caption_bbox": [round(v, 2) for v in (x0, y0, x1, y1)],
        })
    seen = set()
    unique = []
    for c in caps:
        key = (c["kind"], c["label"], tuple(round(v) for v in c["caption_bbox"]))
        if key not in seen:
            seen.add(key)
            unique.append(c)
    return unique


def get_visual_rects(page, kind):
    rects = []
    pw, ph = page.rect.width, page.rect.height
    try:
        for info in page.get_image_info():
            r = fitz.Rect(info["bbox"])
            if not r.is_empty and r.width > 8 and r.height > 8:
                rects.append(r)
    except Exception:
        pass
    try:
        for d in page.get_drawings():
            raw = d["rect"]
            w = raw[2] - raw[0]
            h = raw[3] - raw[1]
            if w < 3:
                continue
            if kind == "table" and h < 3:
                if w >= 50:
                    rects.append(fitz.Rect(raw[0], raw[1] - 0.5, raw[2], raw[3] + 0.5))
                continue
            if h < 2:
                continue
            r = fitz.Rect(raw)
            if r.width * r.height > 0.75 * pw * ph:
                continue
            if r.width > 0.85 * pw and r.height < 3:
                continue
            rects.append(r)
    except Exception:
        pass
    if kind == "table":
        try:
            for tab in page.find_tables().tables:
                r = fitz.Rect(tab.bbox)
                if not r.is_empty and r.width > 30 and r.height > 15:
                    rects.append(r)
        except Exception:
            pass
    return rects


def overlap_x(r, band):
    lo, hi = band
    return max(0.0, min(r[2], hi) - max(r[0], lo))


def cluster_rects(rects, gap=18.0):
    clusters = []
    for r in sorted(rects, key=lambda x: (x.y0, x.x0)):
        merged = False
        for c in clusters:
            expanded = fitz.Rect(c[0] - gap, c[1] - gap, c[2] + gap, c[3] + gap)
            if expanded.intersects(r):
                c.include_rect(r)
                merged = True
                break
        if not merged:
            clusters.append(fitz.Rect(r))
    changed = True
    while changed:
        changed = False
        for i in range(len(clusters)):
            for j in range(i + 1, len(clusters)):
                a, b = clusters[i], clusters[j]
                exp = fitz.Rect(a.x0 - gap, a.y0 - gap, a.x1 + gap, a.y1 + gap)
                if exp.intersects(b):
                    a.include_rect(b)
                    clusters.pop(j)
                    changed = True
                    break
            if changed:
                break
    return clusters


_VIS_CACHE = {}


def infer_bbox(page, cap, pad=6.0, include_caption=True, max_dist=420.0):
    pw, ph = page.rect.width, page.rect.height
    cb = fitz.Rect(cap["caption_bbox"])
    mid = pw / 2.0
    margin_l, margin_r = 0.08 * pw, 0.92 * pw

    text_blocks = [
        b for b in page.get_text("blocks")
        if b[6] == 0 and b[4].strip() and not (abs(b[0] - cb.x0) < 1 and abs(b[1] - cb.y0) < 1)
    ]
    footer_blocks = [b for b in text_blocks if b[1] > 0.92 * ph]
    bottom_limit = min((b[1] for b in footer_blocks), default=0.94 * ph)

    if cap["kind"] == "figure":
        if cb.x1 < mid + 25 and cb.x0 < mid - 30:
            band = (margin_l, mid - 8)
        elif cb.x0 > mid - 25:
            band = (mid + 8, margin_r)
        else:
            band = (margin_l, margin_r)
        primary_above = True
    else:
        if cb.x1 < mid + 25 and cb.x0 < mid - 30:
            band = (margin_l, mid - 8)
        elif cb.x0 > mid - 25:
            band = (mid + 8, margin_r)
        else:
            band = (margin_l, margin_r)
        primary_above = False

    cache_key = (page.number, cap["kind"])
    if cache_key not in _VIS_CACHE:
        _VIS_CACHE[cache_key] = get_visual_rects(page, cap["kind"])
    vrects = []
    for r in _VIS_CACHE[cache_key]:
        ox = overlap_x(r, band)
        if ox > 0.15 * min(r.width, band[1] - band[0]):
            vrects.append(r)

    clusters = [c for c in cluster_rects(vrects) if c.height >= 10 and c.width >= 15]

    def merge_neighbors(seed):
        group = fitz.Rect(seed)
        members = [seed]
        changed = True
        while changed:
            changed = False
            for c in clusters:
                if any(c is m for m in members):
                    continue
                vgap = max(0.0, max(c.y0 - group.y1, group.y0 - c.y1))
                hgap = max(0.0, max(c.x0 - group.x1, group.x0 - c.x1))
                close = (hgap <= 35 and vgap <= 35) or (vgap <= 25 and hgap <= 60)
                if close and cb.y0 - (group.y1) < max_dist and cb.y0 - c.y1 < max_dist + 60:
                    mid_y = (min(group.y1, c.y1) + max(group.y0, c.y0)) / 2
                    crosses_other_cap = any(
                        (fitz.Rect(o["caption_bbox"]).y0 < mid_y < fitz.Rect(o["caption_bbox"]).y1)
                        for o in get_captions(page)
                    )
                    if not crosses_other_cap:
                        group.include_rect(c)
                        members.append(c)
                        changed = True
        return group

    def pick_cluster(above):
        best = None
        best_score = 1e9
        for c in clusters:
            if above:
                dist = cb.y0 - c.y1
                overlap = overlap_x(c, (cb.x0, cb.x1))
            else:
                dist = c.y0 - cb.y1
                overlap = overlap_x(c, (cb.x0, cb.x1))
            if dist < -25 or dist > max_dist:
                continue
            penalty = 0 if overlap > 0 else 200
            score = max(0, dist) + penalty + (0 if overlap_x(c, band) > 0.3 * c.width else 100)
            if score < best_score:
                best_score = score
                best = c
        return best

    content = None
    method = "visual"
    if cap["kind"] == "table":
        all_caps = [c for c in get_captions(page) if c is not cap]
        next_caps_below = [
            fitz.Rect(c["caption_bbox"]).y0 for c in all_caps
            if fitz.Rect(c["caption_bbox"]).y0 > cb.y1 - 2
            and overlap_x(fitz.Rect(c["caption_bbox"]), band) > 10
        ]
        cap_limit = min(next_caps_below, default=cb.y1 + 360)

        def rule_groups():
            rules = sorted(
                [r for r in vrects if r.height <= 3 and r.y0 >= cb.y1 - 4 and r.y0 < cap_limit - 4],
                key=lambda r: r.y0,
            )
            groups = []
            for r in rules:
                if groups and r.y0 - groups[-1][-1].y0 <= 250:
                    groups[-1].append(r)
                else:
                    groups.append([r])
            return [g for g in groups if len(g) >= 2]

        groups = rule_groups()
        if groups:
            g = groups[0]
            top, bot = min(r.y0 for r in g), max(r.y1 for r in g)
            left = min(r.x0 for r in g)
            right = max(r.x1 for r in g)
            content = fitz.Rect(left, top, right, bot)
            for b in text_blocks:
                r = fitz.Rect(b[:4])
                yc = (r.y0 + r.y1) / 2
                if top - 1 <= yc <= bot + 1 and overlap_x(r, (left - 5, right + 5)) > 0:
                    content.include_rect(r)
            content.y0 = max(content.y0, cb.y1 + 0.5)
            method = "table-rules"
        else:
            content = pick_cluster(primary_above)
            if content is None:
                content = pick_cluster(not primary_above)
    else:
        content = pick_cluster(primary_above)
        if content is None:
            content = pick_cluster(not primary_above)
        if content is not None:
            content = merge_neighbors(content)

    if content is None:
        method = "text-gap"
        side_blocks = []
        for b in text_blocks:
            r = fitz.Rect(b[:4])
            if r.y1 < bottom_limit - 5 and overlap_x(r, band) > 0.4 * min(r.width, band[1] - band[0]):
                side_blocks.append(r)
        if primary_above:
            candidates = sorted(
                [r for r in side_blocks if r.y1 <= cb.y0 + 4 and cb.y0 - r.y1 < max_dist],
                key=lambda r: -r.y1,
            )
        else:
            candidates = sorted(
                [r for r in side_blocks if r.y0 >= cb.y1 - 4 and r.y0 - cb.y1 < max_dist],
                key=lambda r: r.y0,
            )
        region = None
        for r in candidates:
            if region is None:
                region = fitz.Rect(r)
                continue
            gap = (region.y0 - r.y1) if primary_above else (r.y0 - region.y1)
            if gap <= 24:
                region.include_rect(r)
            else:
                break
        content = region

    if content is not None:
        content = fitz.Rect(content)
        orig = fitz.Rect(content)
        if method != "table-rules":
            for _ in range(2):
                grown = False
                for b in text_blocks:
                    r = fitz.Rect(b[:4])
                    if primary_above and r.y0 >= cb.y0 - 2:
                        continue
                    if not primary_above and r.y1 <= cb.y1 + 2:
                        continue
                    inter = r & orig
                    inside = (not inter.is_empty) and (inter.width * inter.height) > 0.5 * max(r.width * r.height, 1)
                    short_label = r.height < 22 and r.width < 0.5 * orig.width
                    adjacent = short_label and (
                        (0 <= orig.y0 - r.y1 <= 12 and overlap_x(r, (orig.x0, orig.x1)) > 0.3 * r.width)
                        or (0 <= r.y0 - orig.y1 <= 6 and overlap_x(r, (orig.x0, orig.x1)) > 0.3 * r.width)
                    )
                    if (inside or adjacent) and overlap_x(r, band) > 0 and not content.contains(r):
                        content.include_rect(r)
                        grown = True
                if not grown:
                    break

        for b in text_blocks:
            r = fitz.Rect(b[:4])
            ox = overlap_x(r, (content.x0, content.x1))
            if ox < 0.5 * (content.width or 1):
                continue
            if primary_above:
                if r.y0 >= content.y1 - 2 and r.y1 <= cb.y0 + 1:
                    content.y1 = min(content.y1, r.y0 - 2)
                elif r.y1 <= content.y0 + 2 and cb.y0 - r.y1 < max_dist and r.height > 40 and r.width > 0.6 * (band[1] - band[0]):
                    if r.y1 > content.y0 - 30:
                        content.y0 = max(content.y0, r.y1 + 2)
            else:
                if r.y1 <= content.y0 + 2 and r.y0 >= cb.y1 - 1:
                    content.y0 = max(content.y0, r.y1 + 2)

        if include_caption:
            content.include_rect(cb)
    else:
        content = fitz.Rect(cb)
        method = "caption-only"

    content.x0 = max(0.0, content.x0 - pad)
    content.y0 = max(0.0, content.y0 - pad)
    content.x1 = min(pw, content.x1 + pad)
    content.y1 = min(ph, content.y1 + pad)
    return [round(v, 2) for v in (content.x0, content.y0, content.x1, content.y1)], method


def parse_pages(spec, total):
    if not spec:
        return range(total)
    pages = set()
    for part in spec.split(","):
        part = part.strip()
        if "-" in part:
            a, b = part.split("-", 1)
            pages.update(range(int(a), int(b) + 1))
        elif part:
            pages.add(int(part))
    return sorted(p for p in pages if 1 <= p <= total)


def list_items(doc, pages=None, label_queries=None):
    items = []
    target_pages = pages or range(1, len(doc) + 1)
    for pno in target_pages:
        page = doc[pno - 1]
        caps = get_captions(page)
        if label_queries:
            chosen = []
            for q in label_queries:
                ql = q.strip().lower().replace("fig.", "figure")
                matches = [c for c in caps if c["label"].lower() == ql]
                if not matches:
                    matches = [c for c in caps if ql in c["label"].lower() or ql in c["caption"].lower()]
                for c in matches[:1]:
                    if c not in chosen:
                        chosen.append(c)
            caps = chosen
        for cap in caps:
            bbox, method = infer_bbox(page, cap)
            items.append({**cap, "bbox": bbox, "method": method})
    return items


def render_crop(page, bbox, dpi=200, fmt="webp", quality=88):
    clip = fitz.Rect(bbox) & page.rect
    if clip.is_empty or clip.width < 2 or clip.height < 2:
        raise ValueError(f"Invalid or out-of-page bbox: {bbox} on page {page.number + 1} {page.rect}")
    pix = page.get_pixmap(clip=clip, dpi=dpi, alpha=False)
    if fmt == "png":
        return pix.tobytes("png")
    if Image is None:
        return pix.tobytes("png")
    img = Image.open(io.BytesIO(pix.tobytes("png")))
    buf = io.BytesIO()
    img.save(buf, format="WEBP", quality=quality, method=6)
    return buf.getvalue()


def slugify_label(text):
    s = re.sub(r"[^A-Za-z0-9]+", "-", text.strip().lower()).strip("-")
    return s or "region"


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("pdf", help="Input PDF path")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_list = sub.add_parser("list", help="List detected figure/table captions and proposed crop bboxes")
    p_list.add_argument("--pages", help="1-based pages, e.g. 1-10,12")
    p_list.add_argument("--label", help="Filter by label substring, e.g. 'Figure 3'")

    p_crop = sub.add_parser("crop", help="Crop selected regions directly from the PDF")
    p_crop.add_argument("--caption", action="append", default=[], help="Crop by caption label (repeatable), e.g. 'Figure 1'")
    p_crop.add_argument("--box", action="append", default=[],
                        help="Explicit region 'page:x0,y0,x1,y1[:name]' in PDF points (repeatable)")
    p_crop.add_argument("--all", action="store_true", help="Crop all detected items on selected pages")
    p_crop.add_argument("--pages", help="Restrict detection to pages, e.g. 1-8")
    p_crop.add_argument("--out-dir", default="figures", help="Output directory (ignored with --data-uri)")
    p_crop.add_argument("--prefix", default=None, help="Filename prefix (default: PDF stem slug)")
    p_crop.add_argument("--dpi", type=int, default=200)
    p_crop.add_argument("--format", choices=["webp", "png"], default="webp")
    p_crop.add_argument("--quality", type=int, default=88)
    p_crop.add_argument("--no-caption", action="store_true", help="Exclude caption text when auto-detecting")
    p_crop.add_argument("--data-uri", action="store_true",
                        help="Write base64 data URIs to a manifest JSON file instead of writing image files")
    p_crop.add_argument("--manifest", help="Manifest JSON path for --data-uri (default: <out-dir>/data_uris.json)")

    p_prev = sub.add_parser("preview", help="Render a temporary coordinate-grid preview of one page for visual verification")
    p_prev.add_argument("--page", type=int, required=True, help="1-based page number")
    p_prev.add_argument("--out", required=True, help="Output PNG path (use a temp/scratchpad path, NOT figures/)")
    p_prev.add_argument("--bbox", help="Optional proposed bbox 'x0,y0,x1,y1' to draw in red")
    p_prev.add_argument("--dpi", type=int, default=110)
    p_prev.add_argument("--grid", type=int, default=50, help="Grid spacing in PDF points")

    args = ap.parse_args()
    doc = fitz.open(args.pdf)

    if args.cmd == "list":
        items = list_items(doc, parse_pages(args.pages, len(doc)))
        if args.label:
            q = args.label.lower()
            items = [i for i in items if q in i["label"].lower()]
        print(json.dumps(items, ensure_ascii=False, indent=2))
        return

    if args.cmd == "preview":
        page = doc[args.page - 1]
        overlay = fitz.open()
        tmp_page = overlay.new_page(width=page.rect.width, height=page.rect.height)
        tmp_page.show_pdf_page(tmp_page.rect, doc, args.page - 1)
        for gx in range(0, int(page.rect.width) + 1, args.grid):
            tmp_page.draw_line((gx, 0), (gx, page.rect.height), color=(0.2, 0.5, 1.0), width=0.5, dashes="2 3")
            tmp_page.insert_text((gx + 2, 11), str(gx), fontsize=7.5, color=(0.05, 0.25, 0.85))
        for gy in range(0, int(page.rect.height) + 1, args.grid):
            tmp_page.draw_line((0, gy), (page.rect.width, gy), color=(0.2, 0.5, 1.0), width=0.5, dashes="2 3")
            tmp_page.insert_text((2, gy - 2), str(gy), fontsize=7.5, color=(0.05, 0.25, 0.85))
        if args.bbox:
            vals = [float(v) for v in args.bbox.split(",")]
            tmp_page.draw_rect(fitz.Rect(*vals), color=(1, 0, 0), width=1.6)
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        tmp_page.get_pixmap(dpi=args.dpi, alpha=False).save(args.out)
        overlay.close()
        print(json.dumps({"preview": os.path.abspath(args.out), "page": args.page,
                          "page_size_points": [page.rect.width, page.rect.height]}, ensure_ascii=False))
        return

    if args.cmd == "crop":
        detected = []
        if args.all:
            detected = list_items(doc, parse_pages(args.pages, len(doc)))
        elif args.caption:
            detected = list_items(doc, parse_pages(args.pages, len(doc)), label_queries=args.caption)
        jobs = []
        if args.all:
            jobs.extend(detected)
        for label_q in args.caption:
            ql = label_q.strip().lower()
            matches = [d for d in detected if d["label"].lower() == ql or d["label"].lower() == ql.replace("fig.", "figure")]
            if not matches:
                matches = [d for d in detected if ql in d["label"].lower() or ql in d["caption"].lower()]
            if not matches:
                print(json.dumps({"error": f"Caption not found: {label_q}"}, ensure_ascii=False), file=sys.stderr)
                continue
            job = dict(matches[0])
            if args.no_caption:
                cap = {k: job[k] for k in ("kind", "label", "page", "caption", "caption_bbox")}
                job["bbox"], _ = infer_bbox(doc[job["page"] - 1], cap, include_caption=False)
            jobs.append(job)
        for idx, spec in enumerate(args.box):
            parts = spec.split(":")
            pno = int(parts[0])
            bbox = [float(v) for v in parts[1].split(",")]
            name = parts[2] if len(parts) > 2 else f"p{pno}-box{idx + 1}"
            jobs.append({"label": name, "page": pno, "bbox": bbox, "name": name, "method": "manual"})

        if not jobs:
            sys.exit("No items specified. Use --caption, --box, or --all.")

        out_dir = Path(args.out_dir)
        if not args.data_uri:
            out_dir.mkdir(parents=True, exist_ok=True)
        prefix = args.prefix or slugify_label(Path(args.pdf).stem)
        results = []
        for job in jobs:
            page = doc[job["page"] - 1]
            data = render_crop(page, job["bbox"], args.dpi, args.format, args.quality)
            name_part = slugify_label(job.get("name") or job.get("label") or f"p{job['page']}-{job['bbox'][1]:.0f}")
            fname = f"{prefix}-{name_part}.{args.format}"
            if not args.data_uri and (out_dir / fname).exists() and job.get("method") == "manual":
                fname = f"{prefix}-{name_part}-{len(results) + 1}.{args.format}"
            entry = {
                "label": job.get("label"),
                "page": job["page"],
                "bbox": [round(float(v), 2) for v in job["bbox"]],
                "bytes": len(data),
            }
            if args.data_uri:
                mime = "image/png" if args.format == "png" else "image/webp"
                entry["data_uri"] = f"data:{mime};base64," + base64.b64encode(data).decode("ascii")
                entry["placeholder"] = f"{{{{data_uri:{name_part}}}}}"
                entry["file"] = None
            else:
                fpath = out_dir / fname
                fpath.write_bytes(data)
                entry["file"] = f"figures/{fname}" if out_dir.name == "figures" else str(fpath)
            results.append(entry)
        if args.data_uri:
            mpath = Path(args.manifest) if args.manifest else out_dir / "data_uris.json"
            mpath.parent.mkdir(parents=True, exist_ok=True)
            mpath.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
            summary = [{k: v for k, v in r.items() if k != "data_uri"} for r in results]
            print(json.dumps({"manifest": str(mpath), "items": summary}, ensure_ascii=False, indent=2))
        else:
            print(json.dumps(results, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
