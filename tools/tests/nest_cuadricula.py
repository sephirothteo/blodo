"""The grid in a real window: it comes and goes with ctrl g and from the foot, the small pictures are drawn dot by dot
with the scale they are given (1, 1.5, 2), the keys and the mouse go where they should, going through thousands of
photos does not pile up memory, and the next window starts the way this one was left."""
import os, re, shutil, sys, time
sys.path.insert(0, os.path.dirname(__file__))
from nest import *
S = os.environ.get("PRUEBAS", "/tmp/explorer-pruebas"); OUT = os.environ["NEST"]; W = f"/dev/shm/prueba-cuadricula{os.environ.get('N', '')}"
SCALE = float(sys.argv[1]) if len(sys.argv) > 1 else 1.0
MANY = 3_000
bad = 0
def check(what, ok, more=""):
    global bad; bad += not ok; print("  ", "bien" if ok else "MAL ", what, "" if ok else more, flush=True)
shutil.rmtree(W, ignore_errors=True)
for d in ("a", "b muchas", "a/dentro"): os.makedirs(f"{W}/{d}")
INKS = [(200, 30, 60), (30, 160, 80), (40, 70, 210), (230, 180, 30), (150, 60, 200), (20, 170, 190), (240, 120, 40)]
for n, ink in enumerate(INKS): Image.new("RGB", (800, 600), ink).save(f"{W}/a/{n} color.png")
# Stripes one dot wide: anything but dot by dot turns them grey.
stripes = Image.new("RGB", (101, 61)); stripes.putdata([(255, 255, 255) if (x + y) % 2 else (0, 0, 0) for y in range(61) for x in range(101)]); stripes.save(W + "/a/8 rayas.png")
open(W + "/a/9 rota.png", "wb").write(b"\x89PNG\r\n\x1a\nno")
# All are the same photo, with a mark in the middle to find them wherever they are.
MARK = (60, 200, 120)
photo = Image.effect_noise((1200, 900), 40).convert("RGB"); photo.paste(MARK, (500, 350, 700, 550)); photo.save(W + "/b muchas/f0.jpg", quality=85)
for n in range(1, MANY): os.link(f"{W}/b muchas/f0.jpg", f"{W}/b muchas/f{n}.jpg")
k = kwin(scale=SCALE)
LOG = OUT + "/cuadricula.log"
def looked(): return re.findall(r"to look at (.*?): ", open(LOG).read())
def view(name): return shot(f"{OUT}/cuadricula-{name}.png")
X0, Y0, SIDE, LIST = 50, 64, 212, 88
# Six across in a window 1180 wide.
WIDE, TALL, ACROSS = 157, 168, 6
def mid(n): return SIDE + 10 + WIDE * (n % ACROSS) + WIDE / 2, LIST + 10 + TALL * (n // ACROSS) + 10 + 54
def dot(im, x, y): return im.getpixel((int((X0 + x) * SCALE), int((Y0 + y) * SCALE)))
near = lambda a, b, d=6: all(abs(i - j) <= d for i, j in zip(a, b))
def full():
    """Whether there are photos in every column, all the way down. The mark is 24 dots tall there, and three fit whole."""
    im = shot(OUT + "/cuadricula.png"); return all(sum(near(dot(im, mid(c)[0], y), MARK, 12) for y in range(LIST + 4, 724)) > 60 for c in range(ACROSS))
def wait(test, end=4.0):
    until = time.time() + end
    while time.time() < until:
        if test(): return True
        time.sleep(0.05)
    return False
def start(*args):
    a = app(f"{S}/bin/explorer", args=args, log="cuadricula.log", home=W); time.sleep(0.8); return a
try:
    a = start(W + "/a"); p = Pretend(); p.move(700, 800); time.sleep(0.1)
    click = lambda x, y, **m: (p.click(X0 + x, Y0 + y, **m), time.sleep(0.15))
    key = lambda c, *m: (p.key(c, m), time.sleep(0.12))
    G = Pretend.KEYS["g"]
    listed = view("0"); key(G, CTRL)
    # The folder goes first, so the pictures start in the second place.
    inks = lambda: all(near(dot(shot(OUT + "/cuadricula.png"), *mid(n + 1)), ink) for n, ink in enumerate(INKS))
    check("ctrl g enseña las fotos, cada una en su sitio", wait(inks)); im = view("1")
    x, y = mid(8); row = [im.getpixel((int((X0 + x) * SCALE) + i, int((Y0 + y) * SCALE)))[0] for i in range(-30, 30)]
    # With a scale and a half the desktop itself makes the window smaller.
    if SCALE == int(SCALE): check("punto por punto", set(row) == {0, 255} and all(row[i] != row[i + 1] for i in range(len(row) - 1)), sorted(set(row))[:12])
    # The keys go to the sides and from line to line, and the preview says where they are.
    key(HOME); key(RIGHT); key(DOWN); key(57); check("derecha y abajo", wait(lambda: looked()[-1:] == [W + "/a/6 color.png"]), looked()[-1:]); key(ESC)
    click(*mid(3)); key(57); check("con el ratón", wait(lambda: looked()[-1:] == [W + "/a/2 color.png"]), looked()[-1:]); key(ESC)
    click(*mid(0), times=2); check("dos pulsaciones entran en la carpeta", wait(lambda: "0 items of " + W + "/a/dentro" in open(LOG).read())); key(BACK)
    # The first picture of the foot.
    p.move(700, 800); key(ESC); time.sleep(0.2); p.click(X0 + 952, Y0 + 745); p.move(700, 800); time.sleep(0.4)
    check("el dibujo del pie vuelve a la lista", not near(dot(view("2"), *mid(1)), INKS[0]) and dot(view("2"), 1015, 100) == dot(listed, 1015, 100))
    key(G, CTRL); check("y ctrl g a la cuadrícula", wait(inks))
    # Many photos go by.
    memory = lambda: int(re.search(r"VmRSS:\s+(\d+)", open(f"/proc/{a.pid}/status").read()).group(1)) // 1024
    key(38, CTRL); p.write(W + "/b muchas"); key(ENTER)
    t = time.time(); check("salen las de la pantalla", wait(full)); print(f"     en {time.time() - t:.2f} s"); first = memory()
    for turn in range(3):
        for _ in range(MANY // (ACROSS * 2)): p.key(PGDN)
        key(END); check("se ven las últimas", wait(full)); key(HOME); check("y las primeras", wait(full)); print(f"     {memory()} MB")
    check("no acumula memoria", memory() < first + 200, (first, memory()))
    check("sigue viva", a.poll() is None); a.terminate(); a.wait(3)
    check("se escribe en los ajustes", "view = grid" in open(W + "/.config/explorer/settings.conf").read())
    a = start(W + "/a"); check("la siguiente ventana empieza igual", wait(inks)); a.terminate(); a.wait(3)
finally:
    k.terminate(); k.wait(5); shutil.rmtree(W)
print("TODO BIEN" if not bad else f"{bad} FALLOS")
sys.exit(bad > 0)
