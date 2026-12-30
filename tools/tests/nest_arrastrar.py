"""Carrying files with the mouse in a real window: from one pane to the other, copying with ctrl,
onto a folder of the other pane, giving it up with Esc, and undoing it all afterwards."""
import os, re, shutil, struct, sys, time
sys.path.insert(0, os.path.dirname(__file__))
from nest import *
S = os.environ.get("PRUEBAS", "/tmp/explorer-pruebas"); OUT = os.environ["NEST"]; W = f"/dev/shm/prueba-arrastrar{os.environ.get('N', '')}"
bad = 0
def check(what, ok, more=""):
    global bad; bad += not ok; print("  ", "bien" if ok else "MAL ", what, "" if ok else more, flush=True)
shutil.rmtree(W, ignore_errors=True)
for d in ("origen", "destino", "otra", ".config/explorer"): os.makedirs(f"{W}/{d}")
for n in ("a.txt", "b.txt", "c.txt"): open(f"{W}/origen/{n}", "w").write(n)
LOG = OUT + "/arrastrar.log"
def shown(): return re.findall(r"to show \d+ items of (.*?)(?:, remembered)?$", open(LOG).read(), re.M)
def wait(test, end=4.0):
    until = time.time() + end
    while time.time() < until:
        if test(): return True
        time.sleep(0.05)
    return False
X0, Y0, SIDE, FAR, TOP = 50, 64, 212, 697, 56
# The rows start under the tabs, the bar and the names of the columns.
row = lambda n: TOP + 34 + 32 + 30 * n + 15
names = lambda p: [n for n in sorted(os.listdir(p)) if not n.startswith(".")]
files = lambda d: names(f"{W}/{d}")
def view(name): return shot(f"{OUT}/{name}.png")
k = kwin()
a = p = None
try:
    a = app(f"{S}/bin/explorer", args=(W,), log="arrastrar.log", home=W); time.sleep(0.8)
    p = Pretend(); p.move(300, 750); time.sleep(0.1)
    key = lambda c, *m: (p.key(c, m), time.sleep(0.15))
    go = lambda path: (key(38, CTRL), p.write(path), key(ENTER), time.sleep(0.25))
    def mod(code, on): p.send(p.fake, 10, struct.pack("<II", code, 1 if on else 0))
    def drag(x1, y1, x2, y2, ctrl=False, cancel=False, snap=None):
        """Presses the icon of a row and takes it to another place, as a hand would."""
        p.move(X0 + x1, Y0 + y1); time.sleep(0.1)
        p.button(0x110, True); time.sleep(0.1)
        for i in range(1, 11):
            p.move(X0 + x1 + (x2 - x1) * i / 10, Y0 + y1 + (y2 - y1) * i / 10); time.sleep(0.02)
        time.sleep(0.2)
        if ctrl: mod(CTRL, True); time.sleep(0.1)
        im = view(snap) if snap else None
        if cancel: key(ESC); time.sleep(0.15)
        p.button(0x110, False); time.sleep(0.1)
        if ctrl: mod(CTRL, False); time.sleep(0.1)
        return im
    key(25, CTRL); time.sleep(0.2)                      # ctrl p: two panes
    go("~/destino")                                     # the one with the focus
    key(TAB); go("~/origen")
    check("uno se queda en origen y el otro en destino", shown()[-1] == W + "/origen" and files("destino") == [], (shown()[-1:], files("destino")))
    # From one pane to the folder the other one shows.
    drag(SIDE + 24, row(0), FAR + 200, row(6))
    check("arrastrar de un panel al otro lo mueve", wait(lambda: files("destino") == ["a.txt"] and files("origen") == ["b.txt", "c.txt"]), (files("origen"), files("destino")))
    key(44, CTRL); check("y ctrl z lo deshace", wait(lambda: files("origen") == ["a.txt", "b.txt", "c.txt"] and files("destino") == []), (files("origen"), files("destino")))
    # With ctrl held, it copies.
    drag(SIDE + 24, row(0), FAR + 200, row(6), ctrl=True)
    check("con ctrl se copia", wait(lambda: files("destino") == ["a.txt"] and files("origen") == ["a.txt", "b.txt", "c.txt"]), (files("origen"), files("destino")))
    key(44, CTRL); check("y se deshace la copia", wait(lambda: files("destino") == [] and len(files("origen")) == 3), (files("origen"), files("destino")))
    # Onto a folder of the other pane: the one on the right shows what is in the home folder.
    p.click(X0 + FAR + 200, Y0 + row(3)); time.sleep(0.2)
    go("~/")
    check("el otro panel muestra lo de casa", wait(lambda: shown()[-1] == W), shown()[-1:])
    target = names(W).index("otra")
    im = drag(SIDE + 24, row(0), FAR + 200, row(target), snap="arrastrar")
    # What is carried says so: the outline of the folder it would go into is red.
    red = im.getpixel((X0 + FAR + 2, Y0 + row(target)))
    check("la carpeta se marca mientras se lleva", red[0] > 120 and red[1] < 90, red)
    check("soltarlo sobre una carpeta lo mete ahí", wait(lambda: files("otra") == ["a.txt"] and files("origen") == ["b.txt", "c.txt"]), (files("origen"), files("otra")))
    key(44, CTRL); check("y se deshace", wait(lambda: files("origen") == ["a.txt", "b.txt", "c.txt"] and files("otra") == []), (files("origen"), files("otra")))
    # Escape gives it up, and nothing is moved when the button comes up.
    drag(SIDE + 24, row(1), FAR + 200, row(target), cancel=True)
    time.sleep(0.5)
    check("esc no deja que se suelte nada", files("origen") == ["a.txt", "b.txt", "c.txt"] and files("otra") == [] and files("destino") == [], (files("origen"), files("otra"), files("destino")))
    # The selection stays the only one, and the folder keeps its place.
    check("y no se movió de carpeta", shown()[-1] == W + "/origen", shown()[-1:])
    p.click(X0 + 1166, Y0 - 14); time.sleep(0.6); print("    ", "; ".join(re.findall(r"^\d+ frames.*", open(LOG).read(), re.M)))
    # A side bar taller than the window, turned with the wheel: what is under the pointer is what takes it.
    a.wait(5); conf = f"{W}/.config/explorer/settings.conf"
    favs = [f"{W}/fav/f{n:02}" for n in range(30)]; [os.makedirs(d) for d in favs]
    kept = [l for l in open(conf).read().splitlines() if not l.startswith(("places", "tabs", "beside"))] if os.path.exists(conf) else []
    open(conf, "w").write("\n".join(kept + ["places = " + " ".join("file://" + d for d in favs)]) + "\n")
    a = app(f"{S}/bin/explorer", args=(W + "/origen",), log="arrastrar.log", home=W); time.sleep(0.8)
    p.move(X0 + 60, Y0 + 400); time.sleep(0.1); was = view("barra-1").crop((X0, Y0 + 60, X0 + SIDE, Y0 + 720)).tobytes()
    for _ in range(4): p.wheel(15); time.sleep(0.05)
    time.sleep(0.4); check("la rueda mueve la barra", view("barra-2").crop((X0, Y0 + 60, X0 + SIDE, Y0 + 720)).tobytes() != was)
    y = 56 + 10 + 32 + 8 + 32 * 9 + 16
    im = drag(SIDE + 24, 88 + 15, 100, y, snap="barra-3"); red = im.getpixel((X0 + 3, Y0 + y))
    check("se marca la fila que hay bajo el ratón", red[0] > 120 and red[1] < 90, red)
    check("y va a esa y no a otra", wait(lambda: files("fav/f09") == ["a.txt"]), [d for d in favs if os.listdir(d)])
finally:
    if a: a.terminate(); a.wait(3)
    k.terminate(); k.wait(5); shutil.rmtree(W)
print("TODO BIEN" if not bad else f"{bad} FALLOS"); sys.exit(bad > 0)
