"""Two panes in a real window: they open and close with ctrl p, the keyboard goes with tab and with the mouse, the wheel
turns the one under the pointer, things go from one to the other with the keys and from the menu, two huge folders side
by side, closing the last tab of one, and that both come back the next time."""
import os, re, shutil, sys, time
sys.path.insert(0, os.path.dirname(__file__))
from nest import *
S = os.environ.get("PRUEBAS", "/tmp/explorer-pruebas"); OUT = os.environ["NEST"]; W = f"/dev/shm/prueba-paneles{os.environ.get('N', '')}"
MANY = 20_000
bad = 0
def check(what, ok, more=""):
    global bad; bad += not ok; print("  ", "bien" if ok else "MAL ", what, "" if ok else more, flush=True)
shutil.rmtree(W, ignore_errors=True)
for d in ("a uno", "b dos", "c tres/grande 1", "c tres/grande 2", ".config/explorer"): os.makedirs(f"{W}/{d}")
for d, names in (("a uno", ("pera", "piña", "uva")), ("b dos", ("lunes", "martes"))):
    for n in names: open(f"{W}/{d}/{n}.txt", "w").write(n)
for k in (1, 2):
    for n in range(MANY): open(f"{W}/c tres/grande {k}/f{n}", "w").close()
LOG = OUT + "/paneles.log"
def shown(): return re.findall(r"to show \d+ items of (.*?)(?:, remembered)?$", open(LOG).read(), re.M)
def looked(): return re.findall(r"to look at (.*?): ", open(LOG).read())
def wait(test, end=4.0):
    until = time.time() + end
    while time.time() < until:
        if test(): return True
        time.sleep(0.05)
    return False
X0, Y0, SIDE, WIDE, FAR, TOP = 50, 64, 212, 483, 697, 56
# The rows start under the tabs, the bar and the names of the columns.
row = lambda n: TOP + 34 + 32 + 30 * n + 15
def view(name="paneles"): return shot(f"{OUT}/{name}.png")
half = lambda im, x: im.crop((X0 + x, Y0 + TOP + 66, X0 + x + WIDE, Y0 + 729)).tobytes()
def focus():
    """Which side has the red line on its tab, with how many panes."""
    im = view(); red = [im.getpixel((X0 + x + 60, Y0))[0] > 150 for x in (SIDE, FAR)]
    two = im.getpixel((X0 + FAR - 1, Y0 + 700)) != im.getpixel((X0 + FAR - 40, Y0 + 700))
    return (2 if two else 1), (red.index(True) if red.count(True) == 1 else None)
files = lambda d: sorted(os.listdir(f"{W}/{d}"))
k = kwin()
def start(*args):
    a = app(f"{S}/bin/explorer", args=args, log="paneles.log", home=W); time.sleep(0.7); return a
try:
    a = start(W); p = Pretend(); p.move(300, 700); time.sleep(0.1)
    click = lambda x, y, **m: (p.click(X0 + x, Y0 + y, **m), time.sleep(0.15))
    key = lambda c, *m: (p.key(c, m), time.sleep(0.15))
    go = lambda path: (key(38, CTRL), p.write(path), key(ENTER), time.sleep(0.2))
    P, F5, F6, F10, SPACE, Z, WW, T = 25, 63, 64, 68, 57, 44, 17, 20
    key(P, CTRL); check("ctrl p abre otro, y tiene el foco", focus() == (2, 1), focus())
    key(DOWN); key(ENTER); check("se entra en una carpeta en ese", shown()[-1] == W + "/a uno", shown()[-2:])
    was = view("paneles-1"); key(TAB); check("tab va al otro", focus() == (2, 0) and shown()[-1] == W, (focus(), shown()[-1:]))
    key(DOWN); key(DOWN); key(ENTER); check("y se entra en otra", shown()[-1] == W + "/b dos", shown()[-1:])
    # The one that rests keeps its list, in quieter colours.
    key(TAB); p.move(X0 + 600, Y0 - 14); time.sleep(0.2); check("cada uno sigue como estaba", half(view(), FAR) == half(was, FAR) and focus() == (2, 1), focus())
    # With the mouse, and the keyboard is for that list right after.
    click(SIDE + 100, row(0)); check("pulsar en uno le da el foco", focus() == (2, 0), focus())
    n = len(looked()); key(SPACE); check("y el teclado", wait(lambda: looked()[n:] == [W + "/b dos/lunes.txt"]), looked()[n:]); key(ESC)
    # From one to the other.
    key(F5, SHIFT); check("mayúsculas f5 copia al otro", wait(lambda: "lunes.txt" in files("a uno")) and "lunes.txt" in files("b dos"), (files("a uno"), files("b dos")))
    key(DOWN); key(F6, SHIFT); check("mayúsculas f6 mueve", wait(lambda: "martes.txt" in files("a uno") and files("b dos") == ["lunes.txt"]), (files("a uno"), files("b dos")))
    key(Z, CTRL); check("y se deshace", wait(lambda: files("b dos") == ["lunes.txt", "martes.txt"]), files("b dos"))
    click(FAR + 100, row(1)); key(F10); [key(DOWN) for _ in range(5)]; view("paneles-menu"); key(ENTER)
    check("desde el menú", wait(lambda: len(files("b dos")) == 3), files("b dos")); check("y el foco se queda", focus() == (2, 1), focus())
    # The wheel is for the one under the pointer.
    go("~/c tres/grande 1"); key(TAB); go("~/c tres/grande 2"); p.move(X0 + FAR + 200, Y0 + 400); time.sleep(0.4); before = view()
    for _ in range(6): p.wheel(15)
    time.sleep(0.6); after = view("paneles-2"); check("la rueda mueve el de debajo", half(before, FAR) != half(after, FAR) and half(before, SIDE) == half(after, SIDE) and focus() == (2, 0), focus())
    for x in (SIDE, FAR) * 20:
        p.move(X0 + x + 200, Y0 + 400); [p.wheel(15) for _ in range(5)]; time.sleep(0.03)
    # Closing, and what was in the one that is closed.
    key(TAB); key(WW, CTRL); check("ctrl w en la última pestaña cierra ese lado", focus()[0] == 1 and a.poll() is None and shown()[-1] == W + "/c tres/grande 2", (focus(), shown()[-1:]))
    key(T, CTRL, SHIFT); check("y ctrl mayúsculas t la trae aquí", shown()[-1] == W + "/c tres/grande 1", shown()[-1:]); key(WW, CTRL)
    key(P, CTRL); key(P, CTRL); check("ctrl p otra vez lo cierra", focus()[0] == 1 and a.poll() is None, focus())
    p.click(X0 + 1166, Y0 - 14); time.sleep(0.6); print("    ", "; ".join(re.findall(r"^\d+ frames.*", open(LOG).read(), re.M)))
    # The next time.
    open(f"{W}/.config/explorer/settings.conf", "w").write("start = last\n")
    a = start(); go("~/a uno"); key(P, CTRL); go("~/b dos"); p.move(X0 + 600, Y0 - 14); time.sleep(0.3); left = view(); p.click(X0 + 1166, Y0 - 14); time.sleep(0.6)
    kept = open(f"{W}/.config/explorer/settings.conf").read(); check("se escriben los dos", "beside = file://" in kept and "a%20uno" in kept and "b%20dos" in kept, kept); print("    ", kept.replace("\n", " · "))
    a = start(); p.move(X0 + 600, Y0 - 14); time.sleep(0.4); check("y vuelven los dos, con el foco en el primero", focus() == (2, 0) and shown()[-1] == W + "/a uno", (focus(), shown()))
    key(TAB); check("el segundo con lo suyo", half(view("paneles-3"), FAR) == half(left, FAR) and shown()[-1] == W + "/b dos", shown()[-1:])
    # The line between them is dragged, and a double click puts it back.
    conf = lambda: open(f"{W}/.config/explorer/settings.conf").read()
    p.move(X0 + FAR - 1, Y0 + 400); time.sleep(0.1); p.button(0x110, True)
    for i in range(1, 11): p.move(X0 + FAR - 1 - i * 15, Y0 + 400); time.sleep(0.02)
    p.button(0x110, False); check("la línea se arrastra y queda en el archivo", wait(lambda: re.search(r"^split = 3[34]\d$", conf(), re.M)), conf()); view("paneles-4")
    time.sleep(0.6); p.click(X0 + FAR - 151, Y0 + 400, times=2); check("y con dos clics vuelve", wait(lambda: "split = 500\n" in conf()), conf())
    # The commands, and what is typed picks one.
    key(P, CTRL, SHIFT); p.write("sort by size"); time.sleep(0.2); view("paneles-5"); key(ENTER); a.terminate(); a.wait(3)
    check("un comando hace lo suyo", "sort = size" in conf(), conf())
    a = start(W + "/a uno"); check("con una carpeta dada, solo esa", focus()[0] == 1 and shown()[-1] == W + "/a uno", (focus(), shown())); a.terminate(); a.wait(3)
finally:
    k.terminate(); k.wait(5); shutil.rmtree(W)
print("TODO BIEN" if not bad else f"{bad} FALLOS"); sys.exit(bad > 0)
