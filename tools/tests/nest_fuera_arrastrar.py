"""Dragging files out of the window to another program and back in, in a real window on Wayland:
out to a GTK window gives the addresses and leaves the files where they are; in from it moves by
default and copies with Ctrl; a copy-only source copies; out and back in to the other pane moves
once; Escape cancels and a later drag works; the clipboard keeps what it had.

Run with tools/tests/nest.sh tools/tests/nest_fuera_arrastrar.py
"""
import json
import os
import re
import shutil
import struct
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(__file__))
from nest import *

HERE = os.path.dirname(os.path.abspath(__file__))
S = os.environ.get("PRUEBAS", "/tmp/explorer-pruebas")
OUT = os.environ["NEST"]
W = f"/dev/shm/prueba-fuera{os.environ.get('N', '')}"
LOG = OUT + "/fuera.log"
APP_W, APP_H, TITLE = 1180, 760, 28
X0 = Y0 = 0

bad = 0


def check(what, ok, more=""):
    global bad
    bad += not ok
    print("  ", "bien" if ok else "MAL ", what, "" if ok else more, flush=True)


def wait(test, end=5.0):
    until = time.time() + end
    while time.time() < until:
        if test():
            return True
        time.sleep(0.05)
    return False


def shown():
    return re.findall(r"to show (\d+) items of (.*?)(?:, remembered)?$", open(LOG).read(), re.M)


def seeing(path, n):
    return wait(lambda: shown()[-1] == (str(n), path) if shown() else False)


def names(d):
    return [n for n in sorted(os.listdir(d)) if not n.startswith(".")]


def set_files(d, *files):
    # The folder itself stays, since the app watches it.
    os.makedirs(d, exist_ok=True)
    for n in names(d):
        os.unlink(f"{d}/{n}")
    for n in files:
        open(f"{d}/{n}", "w").write(n)


def black_box(im):
    """The window the app drew, which is not the black desktop."""
    px = im.load()
    w, h = im.size
    minx, miny, maxx, maxy = w, h, -1, -1
    for y in range(0, h, 2):
        for x in range(0, w, 2):
            if px[x, y] != (0, 0, 0):
                minx, miny = min(minx, x), min(miny, y)
                maxx, maxy = max(maxx, x), max(maxy, y)
    return (minx, miny, maxx, maxy)


def green_middle(im):
    """The middle of the green window of the helper, or None."""
    px = im.load()
    w, h = im.size
    minx, miny, maxx, maxy = w, h, -1, -1
    for y in range(0, h, 2):
        for x in range(0, w, 2):
            r, g, b = px[x, y][:3]
            if g > 180 and r < 100 and b < 100:
                minx, miny = min(minx, x), min(miny, y)
                maxx, maxy = max(maxx, x), max(maxy, y)
    if maxx < 0:
        return None
    print("    verde", (minx, miny, maxx, maxy), flush=True)
    return ((minx + maxx) // 2, (miny + maxy) // 2)


def helper(source, out, actions="copy-move"):
    env = dict(os.environ, WAYLAND_DISPLAY=SOCK, GDK_BACKEND="wayland", HOME=W,
               XDG_CONFIG_HOME=W + "/.config", XDG_CACHE_HOME=W + "/.cache",
               XDG_DATA_HOME=W + "/.local/share")
    env.pop("DISPLAY", None)
    log = open(OUT + "/gtk.log", "a")
    return subprocess.Popen(
        [sys.executable, os.path.join(HERE, "gtk_fuera_arrastrar.py"),
         f"source={source}", f"out={out}", f"actions={actions}"],
        env=env, stdout=log, stderr=log)


def middle(p, end=4.0):
    until = time.time() + end
    while time.time() < until:
        at = green_middle(shot(OUT + "/fuera-verde.png"))
        if at:
            return at
        time.sleep(0.2)
    return None


def shift(p, at, to=(1780, 220)):
    """Moves the green window out of the app's, with the compositor's own move grab (right button)."""
    p.move(*at)
    time.sleep(0.15)
    p.button(0x111, True)
    time.sleep(0.2)
    for i in range(1, 13):
        p.move(at[0] + (to[0] - at[0]) * i / 12, at[1] + (to[1] - at[1]) * i / 12)
        time.sleep(0.03)
    time.sleep(0.2)
    p.button(0x111, False)
    time.sleep(0.4)
    # Away and back, so the new place is entered afresh.
    # The first press only activates the window: click once without moving.
    at = middle(p)
    if at:
        p.move(*at)
        time.sleep(0.2)
        p.button(0x110, True)
        time.sleep(0.1)
        p.button(0x110, False)
        time.sleep(0.3)
        p.move(1200, 960)
        time.sleep(0.4)
    return middle(p)


def drops(path):
    if not os.path.exists(path):
        return []
    return [json.loads(line) for line in open(path).read().splitlines() if line]


def clip():
    got = Clipboard().look()
    return {m: t[:600] for m, t in got.items()}


for old in ("fuera-fuera.jsonl", "fuera-dentro.jsonl", "fuera-solo.jsonl", "fuera-vuelta.jsonl"):
    if os.path.exists(f"{OUT}/{old}"):
        os.unlink(f"{OUT}/{old}")
for d in ("origen", "destino", "fuera", ".config", ".cache"):
    os.makedirs(f"{W}/{d}", exist_ok=True)
set_files(f"{W}/origen", "a.txt", "b.txt", "c.txt")
set_files(f"{W}/destino")
set_files(f"{W}/fuera")
k = kwin(2000, 1000)
a = p = None
try:
    a = app(f"{S}/bin/explorer", args=(f"{W}/origen",), log="fuera.log", home=W)
    for _ in range(120):
        if "first frame" in open(LOG).read():
            break
        time.sleep(0.05)
    p = Pretend()
    p.move(1500, 900)
    time.sleep(0.5)
    box = black_box(shot(OUT + "/fuera-0.png"))
    X0, Y0 = box[0], box[3] + 1 - APP_H
    print("    ventana", box, "contenido en", (X0, Y0), flush=True)

    key = lambda c, *m: (p.key(c, m), time.sleep(0.15))

    def go(path):
        key(38, CTRL)
        p.write(path)
        key(ENTER)
        time.sleep(0.3)

    def mod(code, on):
        p.send(p.fake, 10, struct.pack("<II", code, 1 if on else 0))

    TOP, SIDE, FAR = 56, 212, 697
    row = lambda n: TOP + 34 + 32 + 30 * n + 15
    row_at = lambda x, n: (X0 + x, Y0 + row(n))
    pane_x = FAR + 200

    def drag(points, ctrl=False, cancel=False):
        p.move(*points[0])
        time.sleep(0.15)
        p.button(0x110, True)
        time.sleep(0.12)
        x1, y1 = points[0]
        for x2, y2 in points[1:]:
            for i in range(1, 13):
                p.move(x1 + (x2 - x1) * i / 12, y1 + (y2 - y1) * i / 12)
                time.sleep(0.03)
            x1, y1 = x2, y2
        time.sleep(0.35)
        if ctrl:
            mod(CTRL, True)
            time.sleep(0.15)
        if cancel:
            key(ESC)
            time.sleep(0.2)
        p.button(0x110, False)
        time.sleep(0.25)
        if ctrl:
            mod(CTRL, False)
            time.sleep(0.1)

    # Two panes: the left keeps /origen, the right shows /destino.
    key(25, CTRL)
    time.sleep(0.2)
    go("~/destino")
    key(TAB)
    go("~/origen")
    assert seeing(f"{W}/origen", 3), shown()[-3:]

    # What is on the clipboard before any drag.
    p.click(*row_at(SIDE + 24, 0))
    time.sleep(0.2)
    key(46, CTRL)
    time.sleep(0.3)
    before = clip()
    print("    portapapeles", before.get("text/uri-list"), flush=True)

    # OUT: out of the window to the GTK window.
    fuera = helper(f"{W}/lista", OUT + "/fuera-fuera.jsonl")
    open(f"{W}/lista", "w").write(f"{W}/origen/a.txt\n")
    at = middle(p)
    check("la ventana de fuera aparece", at is not None, at)
    at = shift(p, at) if at else None
    check("y se pone fuera de la ventana", at is not None and (at[0] > X0 + APP_W - 20), at)
    drag([row_at(SIDE + 24, 0), at])
    got = wait(lambda: len(drops(OUT + "/fuera-fuera.jsonl")) == 1)
    first = (drops(OUT + "/fuera-fuera.jsonl") or [[]])[0]
    check("sale a otra ventana", got, open(OUT + "/gtk.log").read()[-400:])
    check("y lleva las direcciones", any(u.endswith("/origen/a.txt") for u in first), first)
    check("el archivo sigue donde estaba", os.path.exists(f"{W}/origen/a.txt"), names(f"{W}/origen"))
    check("el portapapeles no cambia", clip() == before, (clip(), before))
    fuera.terminate()
    fuera.wait(3)
    time.sleep(0.4)

    # IN: from the GTK window it moves by default.
    set_files(f"{W}/fuera", "inmueble.txt")
    dentro = helper(f"{W}/lista", OUT + "/fuera-dentro.jsonl")
    open(f"{W}/lista", "w").write(f"{W}/fuera/inmueble.txt\n")
    at = middle(p)
    check("la ventana de fuera vuelve", at is not None, at)
    at = shift(p, at) if at else None
    drag([at, row_at(pane_x, 8)])
    check("entra y se mueve", wait(lambda: names(f"{W}/destino") == ["inmueble.txt"] and names(f"{W}/fuera") == []),
          (names(f"{W}/destino"), names(f"{W}/fuera")))

    # IN with Ctrl: it copies.
    set_files(f"{W}/destino")
    set_files(f"{W}/fuera", "copiable.txt")
    open(f"{W}/lista", "w").write(f"{W}/fuera/copiable.txt\n")
    time.sleep(0.3)
    drag([middle(p), row_at(pane_x, 8)], ctrl=True)
    check("con ctrl se copia", wait(lambda: names(f"{W}/destino") == ["copiable.txt"] and names(f"{W}/fuera") == ["copiable.txt"]),
          (names(f"{W}/destino"), names(f"{W}/fuera")))
    dentro.terminate()
    dentro.wait(3)
    time.sleep(0.4)

    # A source that only copies is a copy.
    set_files(f"{W}/destino")
    set_files(f"{W}/fuera", "solo.txt")
    solo = helper(f"{W}/lista", OUT + "/fuera-solo.jsonl", actions="copy")
    open(f"{W}/lista", "w").write(f"{W}/fuera/solo.txt\n")
    at = shift(p, middle(p)) if middle(p) else None
    drag([at, row_at(pane_x, 8)])
    check("un origen que solo copia copia", wait(lambda: names(f"{W}/destino") == ["solo.txt"] and names(f"{W}/fuera") == ["solo.txt"]),
          (names(f"{W}/destino"), names(f"{W}/fuera")))
    solo.terminate()
    solo.wait(3)
    time.sleep(0.4)

    # Out and back in to the other pane: Blodo moves it, once, and nobody else takes it.
    set_files(f"{W}/destino")
    set_files(f"{W}/origen", "vuelve.txt")
    vuelta = helper(f"{W}/lista", OUT + "/fuera-vuelta.jsonl")
    open(f"{W}/lista", "w").write(f"{W}/origen/vuelve.txt\n")
    time.sleep(0.8)
    at = shift(p, middle(p)) if middle(p) else None
    drag([row_at(SIDE + 24, 0), at, row_at(pane_x, 8)])
    check("vuelve al otro panel y se mueve una vez",
          wait(lambda: names(f"{W}/destino") == ["vuelve.txt"] and names(f"{W}/origen") == []),
          (names(f"{W}/destino"), names(f"{W}/origen")))
    check("y la otra ventana no recibe nada", drops(OUT + "/fuera-vuelta.jsonl") == [])

    # Escape cancels, and a later drag works.
    set_files(f"{W}/destino")
    set_files(f"{W}/origen", "escapa.txt")
    open(f"{W}/lista", "w").write(f"{W}/origen/escapa.txt\n")
    time.sleep(0.8)
    at = shift(p, middle(p)) if middle(p) else None
    drag([row_at(SIDE + 24, 0), at], cancel=True)
    time.sleep(0.5)
    check("esc no suelta nada fuera", drops(OUT + "/fuera-vuelta.jsonl") == [] and names(f"{W}/origen") == ["escapa.txt"],
          (drops(OUT + "/fuera-vuelta.jsonl"), names(f"{W}/origen")))
    check("ni dentro", names(f"{W}/destino") == [], names(f"{W}/destino"))
    # The same window still drags out afterwards.
    drag([row_at(SIDE + 24, 0), middle(p)])
    check("y luego se vuelve a arrastrar", wait(lambda: len(drops(OUT + "/fuera-vuelta.jsonl")) == 1),
          open(OUT + "/gtk.log").read()[-400:])
    vuelta.terminate()
    vuelta.wait(3)

    # None of it broke the window.
    log = open(LOG).read()
    check("sin errores de protocolo", "protocol error" not in log and a.poll() is None, log[-400:])
finally:
    if a:
        a.terminate()
        a.wait(3)
    k.terminate()
    k.wait(5)
    shutil.rmtree(W, ignore_errors=True)
print("TODO BIEN" if not bad else f"{bad} FALLOS")
sys.exit(bad > 0)
