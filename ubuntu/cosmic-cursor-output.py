#!/usr/bin/env python3
"""Print the connector name (DP-1, HDMI-A-1, ...) of the COSMIC output under the cursor.

Wayland gives clients no global cursor position. But cosmic-comp places a
layer-shell surface created without an output on the seat's active output, and
pointer motion sets the active output. So this script maps an invisible 1x1
overlay surface with no output and an empty input region, then prints the name
of the output that the compositor reports in wl_surface.enter.

It speaks the Wayland wire protocol over the socket, so it needs no packages.

Exit status: 0 with the name on stdout, 1 with the reason on stderr.
"""

import os
import socket
import struct
import sys

TIMEOUT_S = 2.0

# Object ids, opcodes and enum values come from wayland.xml,
# wlr-layer-shell-unstable-v1.xml and single-pixel-buffer-v1.xml.
DISPLAY_ID = 1
LAYER_OVERLAY = 3


class Conn:
    def __init__(self):
        name = os.environ.get("WAYLAND_DISPLAY", "wayland-0")
        path = name if name.startswith("/") else os.path.join(os.environ["XDG_RUNTIME_DIR"], name)
        self.sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        self.sock.settimeout(TIMEOUT_S)
        self.sock.connect(path)
        self.buf = b""
        self.next_id = 2
        self.handlers = {}  # object id -> function(opcode, payload)
        self.handlers[DISPLAY_ID] = self._on_display

    def new_id(self):
        oid = self.next_id
        self.next_id += 1
        return oid

    def send(self, oid, opcode, *args):
        # args: int -> uint32, str -> string, ("i", n) -> int32
        body = b""
        for a in args:
            if isinstance(a, str):
                raw = a.encode() + b"\0"
                raw += b"\0" * (-len(raw) % 4)
                body += struct.pack("<I", len(a.encode()) + 1) + raw
            elif isinstance(a, tuple):
                body += struct.pack("<i", a[1])
            else:
                body += struct.pack("<I", a)
        self.sock.sendall(struct.pack("<II", oid, (8 + len(body)) << 16 | opcode) + body)

    def dispatch_one(self):
        while len(self.buf) < 8 or len(self.buf) < (struct.unpack_from("<I", self.buf, 4)[0] >> 16):
            chunk = self.sock.recv(65536)
            if not chunk:
                sys.exit("compositor closed the connection")
            self.buf += chunk
        oid, word = struct.unpack_from("<II", self.buf)
        size = word >> 16
        payload, self.buf = self.buf[8:size], self.buf[size:]
        handler = self.handlers.get(oid)
        if handler:
            handler(word & 0xFFFF, payload)

    def roundtrip(self):
        cb = self.new_id()
        done = []
        self.handlers[cb] = lambda op, p: done.append(True)
        self.send(DISPLAY_ID, 0, cb)  # wl_display.sync
        while not done:
            self.dispatch_one()

    def _on_display(self, opcode, payload):
        if opcode == 0:  # wl_display.error(object, code, message)
            _, code = struct.unpack_from("<II", payload)
            sys.exit(f"protocol error {code}: {read_string(payload, 8)[0]}")


def read_string(payload, offset):
    (n,) = struct.unpack_from("<I", payload, offset)
    text = payload[offset + 4 : offset + 4 + n - 1].decode(errors="replace")
    return text, offset + 4 + n + (-n % 4)


def main():
    if not os.environ.get("XDG_RUNTIME_DIR"):
        sys.exit("XDG_RUNTIME_DIR is not set: run this inside the desktop session")
    c = Conn()

    globals_ = []  # (name, interface, version)

    def on_registry(opcode, p):
        if opcode == 0:  # global(name, interface, version)
            (name,) = struct.unpack_from("<I", p)
            iface, off = read_string(p, 4)
            (version,) = struct.unpack_from("<I", p, off)
            globals_.append((name, iface, version))

    registry = c.new_id()
    c.handlers[registry] = on_registry
    c.send(DISPLAY_ID, 1, registry)  # wl_display.get_registry
    c.roundtrip()

    def bind(name, iface, version):
        oid = c.new_id()
        c.send(registry, 0, name, iface, version, oid)
        return oid

    def find(iface):
        hits = [g for g in globals_ if g[1] == iface]
        if not hits:
            sys.exit(f"compositor lacks {iface}: this helper needs COSMIC (or a wlroots-like compositor)")
        return hits[0]

    name, _, ver = find("wl_compositor")
    compositor = bind(name, "wl_compositor", min(ver, 4))
    name, _, _ = find("zwlr_layer_shell_v1")
    layer_shell = bind(name, "zwlr_layer_shell_v1", 1)
    name, _, _ = find("wp_single_pixel_buffer_manager_v1")
    pixels = bind(name, "wp_single_pixel_buffer_manager_v1", 1)

    outputs = {}  # wl_output object id -> connector name
    for name, iface, ver in globals_:
        if iface != "wl_output":
            continue
        if ver < 4:
            sys.exit("wl_output is older than v4, which carries the connector name")
        oid = bind(name, "wl_output", 4)
        outputs[oid] = None

        def on_output(opcode, p, oid=oid):
            if opcode == 4:  # wl_output.name(name)
                outputs[oid] = read_string(p, 0)[0]

        c.handlers[oid] = on_output
    c.roundtrip()

    surface = c.new_id()
    c.send(compositor, 0, surface)  # wl_compositor.create_surface
    region = c.new_id()
    c.send(compositor, 1, region)  # wl_compositor.create_region: empty, so clicks pass through
    c.send(surface, 5, region)  # wl_surface.set_input_region

    entered = []
    configured = []

    def on_surface(opcode, p):
        if opcode == 0:  # wl_surface.enter(output)
            entered.append(struct.unpack_from("<I", p)[0])

    def on_layer(opcode, p):
        if opcode == 0:  # configure(serial, width, height)
            configured.append(struct.unpack_from("<I", p)[0])
        elif opcode == 1:  # closed
            sys.exit("compositor closed the layer surface")

    layer = c.new_id()
    c.handlers[surface] = on_surface
    c.handlers[layer] = on_layer
    # Output 0 (null) asks the compositor to choose: cosmic-comp picks the active output.
    c.send(layer_shell, 0, layer, surface, 0, LAYER_OVERLAY, "cursor-output")
    c.send(layer, 0, 1, 1)  # set_size(1, 1)
    c.send(surface, 6)  # commit with no buffer: asks for the first configure
    while not configured:
        c.dispatch_one()
    c.send(layer, 6, configured[-1])  # ack_configure

    buffer = c.new_id()
    c.send(pixels, 1, buffer, 0, 0, 0, 0)  # create_u32_rgba_buffer: fully transparent
    c.send(surface, 1, buffer, ("i", 0), ("i", 0))  # attach
    c.send(surface, 6)  # commit: maps the surface
    try:
        while not entered:
            c.dispatch_one()
    except socket.timeout:
        sys.exit("no wl_surface.enter within 2 s")

    name = outputs.get(entered[0])
    if not name:
        sys.exit(f"entered output object {entered[0]} has no name")
    print(name)


if __name__ == "__main__":
    main()
