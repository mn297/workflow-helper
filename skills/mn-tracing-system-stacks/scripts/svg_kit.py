"""Draw system-stack diagrams as inline SVG strings: boxes, labeled arrows, bands, and sequence diagrams.

Copy this file next to a page generator and import it. Every helper returns an
SVG fragment string; ``svg()`` wraps fragments into one figure. Colors come from
the CSS in ``CSS``, so the page must include it. Layer classes: ``hw``
(hardware), ``k`` (kernel), ``sys`` (system services), ``d`` (daemon), ``app``
(the user's process). Add ``band`` for a process outline, ``inner`` for a
thread box inside a band, ``hlbox`` to mark the box on the data path.

Run ``python3 svg_kit.py --demo out.html`` for a PCI and USB example page.
"""

import sys
from html import escape

CSS = """
:root {
  --bg: #f3f5f8; --surface: #ffffff; --fg: #1a1f29; --muted: #5a6474; --line: #c6ccd7;
  --accent: #d9531e;
  --hw: #86691b; --hw-bg: #f5eed8; --k: #2d5cb0; --k-bg: #e3ebfa;
  --sys: #6a4db0; --sys-bg: #ece6f8; --d: #1b7656; --d-bg: #ddf1e7;
  --app: #ad3a64; --app-bg: #f8e3eb;
  --sans: "IBM Plex Sans", "Segoe UI", system-ui, sans-serif;
  --mono: "IBM Plex Mono", ui-monospace, Menlo, monospace;
}
@media (prefers-color-scheme: dark) { :root:not([data-theme="light"]) {
  --bg: #11141a; --surface: #181c24; --fg: #e3e7ee; --muted: #9aa3b2; --line: #343b48;
  --accent: #ff8a57; --hw: #d6b65e; --hw-bg: #2b2615; --k: #86a8ec; --k-bg: #172238;
  --sys: #ae99e8; --sys-bg: #241d39; --d: #62c69e; --d-bg: #122c23;
  --app: #ec8fb0; --app-bg: #351a28; color-scheme: dark;
} }
:root[data-theme="dark"] {
  --bg: #11141a; --surface: #181c24; --fg: #e3e7ee; --muted: #9aa3b2; --line: #343b48;
  --accent: #ff8a57; --hw: #d6b65e; --hw-bg: #2b2615; --k: #86a8ec; --k-bg: #172238;
  --sys: #ae99e8; --sys-bg: #241d39; --d: #62c69e; --d-bg: #122c23;
  --app: #ec8fb0; --app-bg: #351a28; color-scheme: dark;
}
figure svg { display: block; width: 100%; min-width: 840px; height: auto; }
svg .t { font: 600 12.5px var(--sans); fill: var(--fg); }
svg .s { font: 11px var(--sans); fill: var(--muted); }
svg .m { font: 11.5px var(--mono); fill: var(--fg); }
svg .lbl { font: 11px var(--sans); fill: var(--fg); }
svg .halo { paint-order: stroke; stroke: var(--surface); stroke-width: 4px; stroke-linejoin: round; }
svg .edge { stroke: var(--fg); stroke-width: 1.3; fill: none; }
svg .edge.hl { stroke: var(--accent); stroke-width: 2; }
svg .edge.dash { stroke-dasharray: 5 4; }
svg .ahp { fill: var(--fg); }
svg .ahp.hl { fill: var(--accent); }
svg .lifeline { stroke: var(--line); stroke-dasharray: 3 4; }
svg .divider { stroke: var(--muted); stroke-dasharray: 8 5; }
svg .bracket, svg .frag { fill: none; stroke: var(--muted); stroke-width: 1; }
svg .fragtab { fill: var(--surface); stroke: var(--muted); stroke-width: 1; }
svg .fragt { font: 600 11px var(--sans); fill: var(--muted); }
svg .hw { fill: var(--hw-bg); stroke: var(--hw); stroke-width: 1.3; }
svg .k { fill: var(--k-bg); stroke: var(--k); stroke-width: 1.3; }
svg .sys { fill: var(--sys-bg); stroke: var(--sys); stroke-width: 1.3; }
svg .d { fill: var(--d-bg); stroke: var(--d); stroke-width: 1.3; }
svg .app { fill: var(--app-bg); stroke: var(--app); stroke-width: 1.3; }
svg .band { stroke-dasharray: 2 3; }
svg .inner { fill: var(--surface); }
svg .hlbox { stroke: var(--accent); stroke-width: 2; }
"""


def t(x, y, s, cls="lbl", anchor="middle"):
    """Place one line of text; ``cls`` picks the style (t, s, m, lbl; add ``halo`` over lines)."""
    return f'<text x="{x}" y="{y}" class="{cls}" text-anchor="{anchor}">{escape(s)}</text>'


def box(x, y, w, h, cls, rx=6):
    """Draw a rounded rectangle styled by its layer class."""
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" class="{cls}"/>'


def line(x1, y1, x2, y2, cls="edge"):
    """Draw a straight line without arrowheads."""
    return f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" class="{cls}"/>'


def arrow(points, mid, cls="edge", both=False):
    """Draw a polyline through ``points`` with an arrowhead from ``defs(mid)``.

    Pass ``mid + "h"`` and ``cls="edge hl"`` for the data path; ``both=True`` puts heads on both ends.
    """
    pts = " ".join(f"{x},{y}" for x, y in points)
    start = f' marker-start="url(#{mid})"' if both else ""
    return f'<polyline points="{pts}" class="{cls}"{start} marker-end="url(#{mid})"/>'


def defs(mid):
    """Define the plain (``mid``) and data-path (``mid + "h"``) arrowheads; ids must be unique per page."""
    head = '<path d="M0,0 L10,5 L0,10 z" class="{}"/>'
    return (
        "<defs>"
        f'<marker id="{mid}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" '
        f'markerHeight="7" orient="auto-start-reverse">{head.format("ahp")}</marker>'
        f'<marker id="{mid}h" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" '
        f'markerHeight="6" orient="auto-start-reverse">{head.format("ahp hl")}</marker>'
        "</defs>"
    )


def svg(w, h, label, parts):
    """Wrap fragments into one accessible figure; ``label`` states the figure's claim."""
    body = "\n".join(parts)
    return f'<svg viewBox="0 0 {w} {h}" role="img" aria-label="{escape(label)}">\n{body}\n</svg>'


def panel(x, y, w, h, title, sub, lines, layer, hl=False):
    """Draw a titled box with a subtitle and monospace lines, such as a thread inside a process band."""
    out = [box(x, y, w, h, f"{layer} inner" + (" hlbox" if hl else ""))]
    out.append(t(x + 12, y + 24, title, "t", "start"))
    out.append(t(x + 12, y + 42, sub, "s", "start"))
    out += [t(x + 12, y + 68 + j * 20, s, "m", "start") for j, s in enumerate(lines)]
    return out


def sequence(mid, lanes, rows, height, label, frags=(), divider=None, width=1000, left_from=None):
    """Draw a sequence diagram: one lifeline per lane, messages top to bottom.

    lanes: (name, subtitle, layer) per lifeline, spaced evenly across ``width``.
    rows: (y, from_lane, to_lane, text, style); style is "call", "ret", "hl" or "hlret".
      from_lane == to_lane draws a self-call; lanes at index >= ``left_from`` loop to the left.
    frags: (first_lane, last_lane, y_top, y_bottom, title) frames drawn behind the messages.
      Start the frame's first row at least 42 px below y_top so the title tab stays clear.
    divider: (y, text) dashed line across all lanes.
    """
    n = len(lanes)
    step = (width - 120) / max(n - 1, 1)
    xs = [60 + i * step for i in range(n)]
    left_from = n - 2 if left_from is None else left_from
    p = [defs(mid)]
    for a, b, y0, y1, title in frags:
        x0 = max(4, xs[a] - 62)
        x1 = min(width - 4, xs[b] + 62)
        p.append(box(x0, y0, x1 - x0, y1 - y0, "frag", rx=4))
        p.append(box(x0, y0, len(title) * 6.3 + 16, 18, "fragtab", rx=4))
        p.append(t(x0 + 8, y0 + 13, title, "fragt", "start"))
    for x, (name, sub, layer) in zip(xs, lanes):
        p.append(line(x, 56, x, height - 6, "lifeline"))
        p.append(box(x - 56, 8, 112, 48, layer))
        p.append(t(x, 29, name, "t"))
        p.append(t(x, 46, sub, "s"))
    if divider:
        y, text = divider
        p.append(line(10, y, width - 10, y, "divider"))
        p.append(t(width / 2, y + 4, text, "s halo"))
    for y, a, b, text, style in rows:
        hl = style.startswith("hl")
        cls = "edge" + (" hl" if hl else "") + (" dash" if style.endswith("ret") else "")
        mk = mid + ("h" if hl else "")
        xa, xb = xs[a], xs[b]
        if a == b:
            d = -1 if a >= left_from else 1
            xl = xa + d * 28
            p.append(arrow([(xa, y - 8), (xl, y - 8), (xl, y + 8), (xa + d * 2, y + 8)], mk, cls))
            p.append(t(xl + d * 8, y + 4, text, "lbl halo", "start" if d > 0 else "end"))
        else:
            p.append(arrow([(xa, y), (xb, y)], mk, cls))
            p.append(t((xa + xb) / 2, y - 6, text, "lbl halo"))
    return svg(width, height, label, p)


# ---------- Demo: PCI and USB ----------

def demo_topology():
    m = "d1"
    p = [defs(m)]
    p.append(arrow([(60, 80), (60, 28), (790, 28), (790, 80)], m))
    p.append(t(450, 22, "MMIO: the CPU writes controller registers and doorbells through a BAR", "lbl halo"))
    p.append(arrow([(700, 80), (700, 54), (100, 54), (100, 80)], m))
    p.append(t(450, 48, "MSI-X: the controller interrupts a CPU when transfers finish", "lbl halo"))
    nodes = [("CPU root complex", "00:00.0"), ("PCIe bridge", "00:02.1"),
             ("PCIe switch port", "04:0c.0"), ("USB controller (xHCI)", "0a:00.0")]
    for i, (a, b) in enumerate(nodes):
        x = 20 + i * 210
        p.append(box(x, 80, 170, 60, "hw" + (" hlbox" if i == 3 else "")))
        p.append(t(x + 85, 105, a, "t"))
        p.append(t(x + 85, 125, b, "m"))
        if i:
            p.append(line(x - 40, 110, x, 110))
            p.append(t(x - 20, 102, "PCIe", "s"))
    p.append(arrow([(680, 140), (680, 180), (100, 180), (100, 230)], m + "h", "edge hl"))
    p.append(t(430, 174, "DMA: the controller writes received data straight into RAM", "lbl halo"))
    p.append(box(20, 230, 170, 60, "hw"))
    p.append(t(105, 255, "RAM", "t"))
    p.append(t(105, 275, "transfer buffers", "m"))
    p.append(arrow([(780, 230), (780, 140)], m + "h", "edge hl"))
    p.append(t(768, 205, "USB bus 1, port 2", "lbl halo", "end"))
    p.append(box(600, 230, 380, 60, "hw"))
    p.append(t(790, 255, "USB device 1-2", "t"))
    p.append(t(790, 275, "interfaces 1-2:1.0, 1-2:1.1", "m"))
    return svg(1000, 300, "PCI path from the CPU to a USB controller, and the USB path to a device", p)


def demo_enumeration():
    lanes = [("USB device", "hardware", "hw"), ("xHCI", "controller", "hw"),
             ("xhci_hcd", "kernel", "k"), ("USB core", "kernel", "k"),
             ("class driver", "kernel", "k"), ("udevd", "systemd", "sys")]
    rows = [
        (90, 0, 1, "plug in", "call"),
        (122, 1, 2, "port status change IRQ", "call"),
        (154, 2, 3, "root hub event", "call"),
        (186, 3, 0, "reset, SET_ADDRESS, GET_DESCRIPTOR", "call"),
        (218, 0, 3, "device + interface descriptors", "ret"),
        (250, 3, 4, "modalias match, probe()", "call"),
        (282, 4, 4, "register device in its subsystem", "call"),
        (314, 4, 5, "uevent", "call"),
        (346, 5, 5, "create /dev node, apply tags", "call"),
    ]
    return sequence("d2", lanes, rows, 370, "USB enumeration from plug-in to device node", left_from=5)


def demo_page():
    return f"""<title>PCI and USB Demo</title>
<style>{CSS}
body {{ background: var(--bg); color: var(--fg); font: 15px/1.6 var(--sans);
  padding-left: max(16px, env(safe-area-inset-left, 0px));
  padding-right: max(16px, env(safe-area-inset-right, 0px)); padding-block: 24px; }}
figure {{ margin: 0 auto 24px; max-width: 1060px; background: var(--surface);
  border: 1px solid var(--line); border-radius: 8px; padding: 16px; }}
.scroll {{ overflow-x: auto; }}
figcaption {{ color: var(--muted); font-size: 13.5px; }}
</style>
<figure><div class="scroll">{demo_topology()}</div>
<figcaption>Topology: the bus tree, with MMIO, interrupt, and DMA paths.</figcaption></figure>
<figure><div class="scroll">{demo_enumeration()}</div>
<figcaption>Setup sequence: how a USB device becomes a device node.</figcaption></figure>
"""


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--demo":
        with open(sys.argv[2], "w") as f:
            f.write(demo_page())
        print(f"wrote {sys.argv[2]}")
    else:
        sys.exit("usage: svg_kit.py --demo out.html")
