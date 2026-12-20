"""Stripboard model, connectivity check and SVG rendering.

Strips run horizontally (along rows). Rows are lettered A.., columns numbered 1...
Cuts are made at a hole with the track cutter: the hole is removed from the strip.
"""
import json, html

ROWS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"


def hn(r, c):
    return f"{ROWS[r]}{c + 1}"


class Board:
    def __init__(self, name, rows, cols, netlist):
        self.name, self.rows, self.cols = name, rows, cols
        self.netlist = netlist          # "REF.PIN" -> net
        self.parts = []                 # dicts
        self.cuts = set()
        self.links = []                 # (a, b, net_hint)
        self.wires = []                 # insulated jumper wires (a, b), any route
        self.errors = []
        self.alias = {}

    # ---- placement helpers -------------------------------------------------
    def part(self, ref, kind, pins, value="", nets=None, body=None, label=None, note=""):
        """pins: {pin_id: (r, c)}; nets: {pin_id: net} overrides netlist lookup."""
        p = dict(ref=ref, kind=kind, pins=pins, value=value, nets=nets or {}, body=body,
                 label=label or ref, note=note)
        self.parts.append(p)
        return p

    def two(self, ref, kind, a, b, value="", pin_ids=("1", "2"), nets=None, note=""):
        return self.part(ref, kind, {pin_ids[0]: a, pin_ids[1]: b}, value, nets, note=note)

    def dip(self, ref, r, c, n=8, rot=False, value="", nets=None, note="", adapter=False, nocut=()):
        """Pin 1 top-left (rot=False) or bottom-right (rot=True). Rows 0.3in apart (3 holes)."""
        h = n // 2
        pins = {}
        for i in range(h):
            if not rot:
                pins[str(i + 1)] = (r + i, c)
                pins[str(n - i)] = (r + i, c + 3)
            else:
                pins[str(i + 1)] = (r + h - 1 - i, c + 3)
                pins[str(n - i)] = (r + h - 1 - i, c)
        for i in range(h):
            if r + i not in nocut:
                self.cut(r + i, c + (2 if rot else 1))
        return self.part(ref, "DIP", pins, value, nets, body=(r, c, h, rot, adapter), note=note)

    def header(self, ref, r, c, names, value="", down=True, kind="HDR", body=None, pin_ids=None, note="", label=None):
        """Vertical single-row header. names: list of net names (or None to use pin ids via netlist)."""
        pins, nets = {}, {}
        for i, nm in enumerate(names):
            pid = pin_ids[i] if pin_ids else str(i + 1)
            pins[pid] = (r + i if down else r - i, c)
            if nm is not None and not pin_ids:
                nets[pid] = nm
            elif nm is not None:
                nets[pid] = nm
        return self.part(ref, kind, pins, value, nets, body=body, note=note, label=label)

    def crop(self):
        """Drop unused outer rows/columns (call after placing everything)."""
        hs = [h for p in self.parts for h in p["pins"].values()] + [h for l in self.links + self.wires for h in l]
        r0, c0 = min(h[0] for h in hs), min(h[1] for h in hs)
        r1, c1 = max(h[0] for h in hs), max(h[1] for h in hs)
        mv = lambda h: (h[0] - r0, h[1] - c0)
        for p in self.parts:
            p["pins"] = {k: mv(h) for k, h in p["pins"].items()}
            if p["kind"] == "DIP":
                r, c, n, rot, ad = p["body"]
                p["body"] = (r - r0, c - c0, n, rot, ad)
            elif p["body"]:
                a, b, cc, d = p["body"]
                p["body"] = (a - r0, b - c0, cc - r0, d - c0)
        self.links = [(mv(a), mv(b)) for a, b in self.links]
        self.wires = [(mv(a), mv(b)) for a, b in self.wires]
        self.cuts = {mv(h) for h in self.cuts if r0 <= h[0] <= r1 and c0 <= h[1] <= c1}
        self.rows, self.cols = r1 - r0 + 1, c1 - c0 + 1

    def cut(self, r, c):
        self.cuts.add((r, c))

    def wire(self, a, b):
        self.wires.append((a, b))

    def link(self, a, b):
        self.links.append((a, b))

    # ---- analysis ----------------------------------------------------------
    def pin_net(self, p, pid):
        if pid in p["nets"]:
            return p["nets"][pid]
        key = f'{p["ref"]}.{pid}'
        return self.netlist.get(key, f"NC:{key}")

    def analyse(self):
        R, C = self.rows, self.cols
        parent = {}

        def find(x):
            while parent[x] != x:
                parent[x] = parent[parent[x]]
                x = parent[x]
            return x

        def union(a, b):
            parent[find(a)] = find(b)

        for r in range(R):
            for c in range(C):
                parent[(r, c)] = (r, c)
        for r in range(R):
            for c in range(C - 1):
                if (r, c) not in self.cuts and (r, c + 1) not in self.cuts:
                    union((r, c), (r, c + 1))
        used = {}

        def occupy(h, what):
            r, c = h
            if not (0 <= r < R and 0 <= c < C):
                self.errors.append(f"{what} off board at {h}")
                return
            if h in self.cuts:
                self.errors.append(f"{what} in cut hole {hn(*h)}")
            if h in used:
                self.errors.append(f"{what} shares hole {hn(*h)} with {used[h]}")
            used[h] = what

        for p in self.parts:
            for pid, h in p["pins"].items():
                occupy(h, f'{p["ref"]}.{pid}')
        for a, b in self.links:
            occupy(a, f"link {hn(*a)}-{hn(*b)}")
            occupy(b, f"link {hn(*a)}-{hn(*b)}")
            if a in parent and b in parent:
                union(a, b)
        for a, b in self.wires:
            occupy(a, f"wire {hn(*a)}-{hn(*b)}")
            occupy(b, f"wire {hn(*a)}-{hn(*b)}")
            if a in parent and b in parent:
                union(a, b)
        # links passing over occupied holes
        for a, b in self.links:
            if a[1] == b[1]:
                for r in range(min(a[0], b[0]) + 1, max(a[0], b[0])):
                    if (r, a[1]) in used:
                        self.errors.append(f"link {hn(*a)}-{hn(*b)} passes over {used[(r, a[1])]}")
            elif a[0] == b[0]:
                for c in range(min(a[1], b[1]) + 1, max(a[1], b[1])):
                    if (a[0], c) in used:
                        self.errors.append(f"link {hn(*a)}-{hn(*b)} passes over {used[(a[0], c)]}")
            else:
                self.errors.append(f"link {hn(*a)}-{hn(*b)} not straight")
        # bodies: holes a part covers must not hold another lead
        def covered(p):
            k = p["kind"]
            if k == "DIP":
                r0, c0, h, rot, ad = p["body"]
                return {(r, c) for r in range(r0, r0 + h) for c in range(c0, c0 + 4)}
            if k == "MOD" and p["body"]:
                r0, c0, r1, c1 = p["body"]
                return {(r, c) for r in range(min(r0, r1), max(r0, r1) + 1) for c in range(min(c0, c1), max(c0, c1) + 1)}
            if k in ("R", "L", "C"):
                (a, b) = list(p["pins"].values())
                if a[1] == b[1]:
                    return {(r, a[1]) for r in range(min(a[0], b[0]), max(a[0], b[0]) + 1)}
                if a[0] == b[0]:
                    return {(a[0], c) for c in range(min(a[1], b[1]), max(a[1], b[1]) + 1)}
            if k == "E":
                (a, b) = list(p["pins"].values())
                cr, cc, rad = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2, p.get("dia", 2.0) / 2
                return {(r, c) for r in range(R) for c in range(C) if (r - cr) ** 2 + (c - cc) ** 2 < rad ** 2}
            return set()
        for p in self.parts:
            own = set(p["pins"].values())
            for h in covered(p) - own:
                if h in used:
                    self.errors.append(f"{used[h]} at {hn(*h)} is under {p['ref']}")
        for (r, c) in self.cuts:
            if not (0 <= r < R and 0 <= c < C):
                self.errors.append(f"cut off board {(r, c)}")
        # non-polarised two-lead parts: pick the lead orientation that agrees with the netlist
        free = [p for p in self.parts if p["kind"] in ("R", "C", "L") and not p["nets"]]
        for _ in range(4):
            votes = {}
            for p in self.parts:
                if p in free and "_oriented" not in p:
                    continue
                for pid, h in p["pins"].items():
                    if h in parent:
                        votes.setdefault(find(h), set()).add(self.pin_net(p, pid))
            for p in free:
                (pa, ha), (pb, hb) = list(p["pins"].items())
                ga, gb = find(ha), find(hb)
                na, nb = self.pin_net(p, pa), self.pin_net(p, pb)
                keep = (na in votes.get(ga, ())) + (nb in votes.get(gb, ()))
                swap = (nb in votes.get(ga, ())) + (na in votes.get(gb, ()))
                if swap > keep:
                    p["pins"] = {pa: hb, pb: ha}
                if max(keep, swap) > 0:
                    p["_oriented"] = True
        # group -> nets
        groups = {}
        for p in self.parts:
            for pid, h in p["pins"].items():
                if h in parent:
                    groups.setdefault(find(h), set()).add((self.pin_net(p, pid), f'{p["ref"]}.{pid}'))
        net_groups = {}
        for g, members in groups.items():
            nets = {n for n, _ in members}
            if len(nets) > 1:
                self.errors.append("SHORT: " + " | ".join(
                    f"{n}: " + ",".join(sorted(m for nn, m in members if nn == n)) for n in sorted(nets)))
            for n, m in members:
                net_groups.setdefault(n, {}).setdefault(g, []).append(m)
        for n, gs in net_groups.items():
            if len(gs) > 1 and not n.startswith("NC:"):
                self.errors.append(f"OPEN {n}: " + " / ".join(",".join(sorted(v)) for v in gs.values()))
        self.find, self.used, self.net_groups = find, used, net_groups
        # which net is each strip segment
        self.hole_net = {}
        for n, gs in net_groups.items():
            for g in gs:
                self.hole_net[g] = n
        return self.errors

    def seg_net(self, h):
        return self.hole_net.get(self.find(h))

    # ---- rendering ---------------------------------------------------------
    def svg(self, copper=False, pitch=24):
        R, C = self.rows, self.cols
        m = 40
        W, H = m * 2 + C * pitch, m * 2 + R * pitch + 30
        X = (lambda c: m + (C - 1 - c) * pitch + pitch / 2) if copper else (lambda c: m + c * pitch + pitch / 2)
        Y = lambda r: m + r * pitch + pitch / 2
        o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
             f'font-family="Arial, Helvetica, sans-serif">',
             f'<rect width="{W}" height="{H}" fill="white"/>',
             f'<rect x="{m - 6}" y="{m - 6}" width="{C * pitch + 12}" height="{R * pitch + 12}" rx="4" '
             f'fill="{"#d9c7a0" if copper else "#e9dcc0"}" stroke="#8a7650"/>']
        title = f'{self.name} – {"COPPER side (flipped left-right; cuts = red ×)" if copper else "COMPONENT side"}'
        o.append(f'<text x="{m}" y="{m - 18}" font-size="15" font-weight="bold">{html.escape(title)}</text>')
        for r in range(R):
            o.append(f'<text x="{m - 22}" y="{Y(r) + 4}" font-size="10" fill="#555">{ROWS[r]}</text>')
            o.append(f'<text x="{m + C * pitch + 10}" y="{Y(r) + 4}" font-size="10" fill="#555">{ROWS[r]}</text>')
        for c in range(C):
            if c % 5 == 4 or c == 0:
                o.append(f'<text x="{X(c)}" y="{m - 6 + R * pitch + 24}" font-size="9" fill="#555" '
                         f'text-anchor="middle">{c + 1}</text>')
        # strips
        for r in range(R):
            c = 0
            while c < C:
                if (r, c) in self.cuts:
                    c += 1
                    continue
                c0 = c
                while c + 1 < C and (r, c + 1) not in self.cuts:
                    c += 1
                x0, x1 = sorted((X(c0), X(c)))
                col = "#c8793a" if copper else "#e3c9a0"
                o.append(f'<rect x="{x0 - pitch * 0.42}" y="{Y(r) - pitch * 0.36}" width="{x1 - x0 + pitch * 0.84}" '
                         f'height="{pitch * 0.72}" rx="3" fill="{col}"/>')
                c += 1
        for r in range(R):
            for c in range(C):
                if (r, c) in self.cuts:
                    s = pitch * 0.28
                    o.append(f'<path d="M{X(c) - s},{Y(r) - s} L{X(c) + s},{Y(r) + s} M{X(c) - s},{Y(r) + s} '
                             f'L{X(c) + s},{Y(r) - s}" stroke="#d00" stroke-width="{3 if copper else 1.6}"/>')
                else:
                    filled = copper and (r, c) in self.used
                    o.append(f'<circle cx="{X(c)}" cy="{Y(r)}" r="{pitch * (0.2 if filled else 0.11)}" '
                             f'fill="{"#888" if filled else "#fff"}" stroke="#a08060" stroke-width="0.6"/>')
        if copper:
            # net names on segments (one label per segment, at its left end)
            for r in range(R):
                c = 0
                while c < C:
                    if (r, c) in self.cuts:
                        c += 1
                        continue
                    c0 = c
                    while c + 1 < C and (r, c + 1) not in self.cuts:
                        c += 1
                    n = self.hole_net.get(self.find((r, c0)))
                    if n and not n.startswith("NC:") and not n.startswith("N$"):
                        # label at the visually-left end of the segment (largest column on the copper side)
                        o.append(f'<text x="{X(c) - pitch * 0.3}" y="{Y(r) + 3}" font-size="7.5" fill="#000" '
                                 f'stroke="#f3e2c8" stroke-width="2.2" paint-order="stroke">{html.escape(n)}</text>')
                    c += 1
            o.append('</svg>')
            return "\n".join(o)
        # links
        for a, b in self.links:
            o.append(f'<line x1="{X(a[1])}" y1="{Y(a[0])}" x2="{X(b[1])}" y2="{Y(b[0])}" stroke="#1a5fd0" '
                     f'stroke-width="3" stroke-linecap="round"/>')
            for h in (a, b):
                o.append(f'<circle cx="{X(h[1])}" cy="{Y(h[0])}" r="3.2" fill="#1a5fd0"/>')
        # parts
        for p in self.parts:
            o += self._draw_part(p, X, Y, pitch)
        # insulated wires on top, curved so they read apart from links
        for a, b in self.wires:
            x1, y1, x2, y2 = X(a[1]), Y(a[0]), X(b[1]), Y(b[0])
            mx, my = (x1 + x2) / 2 + (y2 - y1) * 0.12, (y1 + y2) / 2 - (x2 - x1) * 0.12
            o.append(f'<path d="M{x1},{y1} Q{mx},{my} {x2},{y2}" fill="none" stroke="#d0207a" stroke-width="2.2" stroke-dasharray="7,3" opacity="0.85"/>')
            for h in (a, b):
                o.append(f'<circle cx="{X(h[1])}" cy="{Y(h[0])}" r="3.4" fill="#d0207a"/>')
        o.append('</svg>')
        return "\n".join(o)

    def _draw_part(self, p, X, Y, P):
        o = []
        k = p["kind"]
        pins = p["pins"]
        esc = html.escape
        if k == "DIP":
            r, c, h, rot, adapter = p["body"]
            x0, y0 = X(c) - P * 0.45, Y(r) - P * 0.45
            w, hh = X(c + 3) - X(c) + P * 0.9, (h - 1) * P + P * 0.9
            o.append(f'<rect x="{x0}" y="{y0}" width="{w}" height="{hh}" rx="3" fill="{"#2f7d4a" if adapter else "#333"}" '
                     f'fill-opacity="0.85" stroke="#111"/>')
            # pin-1 marker
            p1 = pins["1"]
            o.append(f'<circle cx="{X(p1[1]) + (P * 0.45 if not rot else -P * 0.45)}" cy="{Y(p1[0])}" r="3" fill="#ff0"/>')
            cx, cy = (X(c) + X(c + 3)) / 2, y0 + hh / 2
            o.append(f'<text x="{cx}" y="{cy - 3}" font-size="10" fill="white" text-anchor="middle" '
                     f'font-weight="bold">{esc(p["ref"])}</text>')
            o.append(f'<text x="{cx}" y="{cy + 9}" font-size="7.5" fill="white" text-anchor="middle">{esc(p["value"])}</text>')
            for pid, (pr, pc) in pins.items():
                o.append(f'<circle cx="{X(pc)}" cy="{Y(pr)}" r="3.6" fill="#ccc" stroke="#111"/>')
                o.append(f'<text x="{X(pc)}" y="{Y(pr) + 2.6}" font-size="6.5" text-anchor="middle">{pid}</text>')
            return o
        if k in ("HDR", "MOD"):
            hs = list(pins.values())
            rs = [h[0] for h in hs]
            cs = [h[1] for h in hs]
            if p["body"]:
                (br0, bc0, br1, bc1) = p["body"]
                xa, xb = sorted((X(bc0), X(bc1)))
                o.append(f'<rect x="{xa - P * 0.45}" y="{Y(br0) - P * 0.45}" width="{xb - xa + P * 0.9}" '
                         f'height="{Y(br1) - Y(br0) + P * 0.9}" rx="4" fill="#7a3fa0" fill-opacity="0.18" '
                         f'stroke="#7a3fa0" stroke-dasharray="5,3"/>')
            o.append(f'<rect x="{min(map(X, cs)) - P * 0.4}" y="{Y(min(rs)) - P * 0.4}" '
                     f'width="{max(map(X, cs)) - min(map(X, cs)) + P * 0.8}" height="{Y(max(rs)) - Y(min(rs)) + P * 0.8}" '
                     f'fill="#222" rx="2"/>')
            for pid, (pr, pc) in pins.items():
                o.append(f'<rect x="{X(pc) - 3}" y="{Y(pr) - 3}" width="6" height="6" fill="#e0b020"/>')
                n = self.pin_net(p, pid)
                n = self.alias.get(n, n)
                if n.startswith("NC:"):
                    n = "nc"
                txt = n if k == "HDR" else p.get("pin_names", {}).get(pid, pid)
                o.append(f'<text x="{X(pc) + P * 0.5}" y="{Y(pr) + 3}" font-size="8" fill="#000" '
                         f'stroke="white" stroke-width="2.5" paint-order="stroke">{esc(txt)}</text>')
            lx = X(cs[0])
            o.append(f'<text x="{lx}" y="{Y(min(rs)) - P * 0.55}" font-size="10" font-weight="bold" text-anchor="middle" '
                     f'stroke="white" stroke-width="3" paint-order="stroke">{esc(p["label"])}</text>')
            return o
        # two-lead parts
        (pa, a), (pb, b) = list(pins.items())
        xa, ya, xb, yb = X(a[1]), Y(a[0]), X(b[1]), Y(b[0])
        color = {"R": "#d8b88a", "C": "#e8a030", "E": "#2a4fa0", "L": "#3a8a5a", "D": "#555"}.get(k, "#999")
        o.append(f'<line x1="{xa}" y1="{ya}" x2="{xb}" y2="{yb}" stroke="#666" stroke-width="1.6"/>')
        mx, my = (xa + xb) / 2, (ya + yb) / 2
        vertical = abs(xa - xb) < 1
        L = max(abs(xa - xb), abs(ya - yb))
        if k in ("R", "L"):
            bl = min(L - P * 0.6, P * 2.4)
            bw = P * 0.55
            if vertical:
                o.append(f'<rect x="{mx - bw / 2}" y="{my - bl / 2}" width="{bw}" height="{bl}" rx="4" fill="{color}" stroke="#444"/>')
            else:
                o.append(f'<rect x="{mx - bl / 2}" y="{my - bw / 2}" width="{bl}" height="{bw}" rx="4" fill="{color}" stroke="#444"/>')
        elif k == "C":
            o.append(f'<ellipse cx="{mx}" cy="{my}" rx="{P * 0.42 if vertical else P * 0.5}" ry="{P * 0.5 if vertical else P * 0.42}" '
                     f'fill="{color}" stroke="#444"/>')
        elif k == "E":
            o.append(f'<circle cx="{mx}" cy="{my}" r="{P * p.get('dia', 2.0) / 2}" fill="{color}" fill-opacity="0.75" stroke="#111"/>')
            # + marker near + pin
            hp = pins[p.get("plus", "1")]
            o.append(f'<text x="{X(hp[1]) + (8 if vertical else 0)}" y="{Y(hp[0]) + (0 if vertical else -8) + 4}" '
                     f'font-size="12" font-weight="bold" fill="#fff" stroke="#000" stroke-width="2.5" paint-order="stroke" '
                     f'text-anchor="middle">+</text>')
        for (pr, pc) in (a, b):
            o.append(f'<circle cx="{X(pc)}" cy="{Y(pr)}" r="3" fill="#999" stroke="#333"/>')
        lab = f'{p["ref"]} {p["value"]}'
        side = p.get("lab")       # optional: "left" / "above" / "below" to dodge a neighbour
        if side:
            tx, ty, anc = {"left": (mx - P * 0.42, my + 3, "end"), "above": (mx, min(ya, yb) - P * 0.45, "middle"),
                           "below": (mx, max(ya, yb) + P * 0.75, "middle")}[side]
            o.append(f'<text x="{tx}" y="{ty}" font-size="8.5" text-anchor="{anc}" stroke="white" stroke-width="2.5" '
                     f'paint-order="stroke">{esc(lab)}</text>')
        elif vertical:
            o.append(f'<text x="{mx + P * 0.42}" y="{my + 3}" font-size="8.5" stroke="white" stroke-width="2.5" '
                     f'paint-order="stroke">{esc(lab)}</text>')
        else:
            o.append(f'<text x="{mx}" y="{my - P * 0.42}" font-size="8.5" text-anchor="middle" stroke="white" '
                     f'stroke-width="2.5" paint-order="stroke">{esc(lab)}</text>')
        return o

    # ---- build list ----------------------------------------------------------
    def build_list(self):
        L = [f"### {self.name}", "", f"Board: {self.rows} strips × {self.cols} holes (rows {ROWS[0]}–{ROWS[self.rows - 1]}, "
             f"columns 1–{self.cols}). Strips run left–right.", ""]
        cuts = sorted(self.cuts, key=lambda h: (h[1], h[0]))
        L.append(f"**Track cuts ({len(cuts)})**, by column: " + ", ".join(hn(*h) for h in cuts))
        L.append("")
        L.append(f"**Wire links ({len(self.links)})**, component side:")
        L.append("")
        L.append("| Link | Net |")
        L.append("|---|---|")
        for a, b in self.links:
            n = self.seg_net(a) or ""
            L.append(f"| {hn(*a)}–{hn(*b)} | {n if not n.startswith(('N$', 'NC:')) else ''} |")
        L.append("")
        if self.wires:
            L.append(f"**Insulated wires ({len(self.wires)})**, component side, soldered at both ends:")
            L.append("")
            L.append("| From | To | Net |")
            L.append("|---|---|---|")
            for a, b in self.wires:
                n = self.seg_net(a) or ""
                L.append(f"| {hn(*a)} | {hn(*b)} | {self.alias.get(n, n)} |")
            L.append("")
        L.append("**Parts**")
        L.append("")
        L.append("| Ref | Value | Holes |")
        L.append("|---|---|---|")
        for p in self.parts:
            if p["kind"] == "DIP":
                holes = f'pin 1 at {hn(*p["pins"]["1"])}, pin {len(p["pins"])} at {hn(*p["pins"][str(len(p["pins"]))])}'
                if p["body"][3]:
                    holes += " (turned 180°)"
            elif p["kind"] in ("HDR", "MOD"):
                ps = list(p["pins"].items())
                holes = f'{len(ps)} pins {hn(*ps[0][1])}–{hn(*ps[-1][1])}: ' + ", ".join(
                    f'{hn(*h)} {self.alias.get(self.pin_net(p, pid), self.pin_net(p, pid)) if p["kind"] == "HDR" else pid}' for pid, h in ps)
                holes = holes.replace("NC:", "nc ")
            else:
                holes = " – ".join(f'{hn(*h)}' + ((" (+)" if pid == p.get("plus") else " (−)") if p["kind"] == "E" else "") for pid, h in p["pins"].items())
            val = p["value"] + (f' ({p["note"]})' if p["note"] else "")
            L.append(f'| {p["ref"]} | {val} | {holes} |')
        L.append("")
        return "\n".join(L)
