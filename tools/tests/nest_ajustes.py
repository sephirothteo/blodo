"""The settings in a real window: they show at once, also in the title bar, they are remembered, and the
window follows the colours of the desktop. So are the last folder, the order and the hidden files."""
import os, shutil, sys, time
sys.path.insert(0, os.path.dirname(__file__))
from nest import *
S = os.environ.get("PRUEBAS", "/tmp/explorer-pruebas"); OUT = os.environ["NEST"]; W = "/dev/shm/prueba-ajustes"
X0, Y0, w, h = 50, 64, 1180, 760
CARD_W, ROWS, TOP, ROW = 460, 5, 66, 42
card = lambda x, y: (X0 + (w - CARD_W) / 2 + x, Y0 + (h - (TOP + ROWS * ROW + 14)) / 2 + y)
FILE = W + "/.config/explorer/settings.conf"; KDE = W + "/.config/kdeglobals"
shutil.rmtree(W, ignore_errors=True); os.makedirs(W + "/carpeta"); os.makedirs(W + "/.config")
open(W + "/nota.txt", "w").write("nota")
for n, name in enumerate(["b", ".oculto", "a", "c"]): open(f"{W}/carpeta/{name}.txt", "w").write("x" * 1000 * (n + 1))
DARK, LIGHT = ((19, 18, 17), (10, 10, 10)), ((246, 244, 242), (255, 255, 255))
bad = 0
def check(what, ok, more=""):
    global bad; bad += not ok; print("  ", "bien" if ok else "MAL ", what, "" if ok else more, flush=True)
def colours(name):
    im = shot(f"{OUT}/ajustes-{name}.png")
    return im.getpixel((300, 45)), im.getpixel((700, 700))     # the title bar and the list
def until(what, want, name):
    end = time.time() + 3
    while time.time() < end:
        got = want()
        if got: break
        time.sleep(0.05)
    check(what, got, name() if callable(name) else name)
text = lambda: open(FILE).read() if os.path.exists(FILE) else None
def desktop(rgb):      # as KDE does it: another file takes its place
    open(KDE + ".new", "w").write(f"[Colors:Window]\nBackgroundNormal={rgb}\n"); os.rename(KDE + ".new", KDE)
k = kwin()
try:
    start = lambda: app(f"{S}/bin/explorer", args=(W,), log="ajustes.log", home=W, dark=False)
    a = start(); time.sleep(0.8); check("si nadie pide oscuro empieza clara", colours("13") == LIGHT, colours("13")); a.terminate(); a.wait(3)
    desktop("32,35,38")
    a = start(); time.sleep(0.8); p = Pretend(); p.move(700, 600)
    check("empieza oscura, como el escritorio", colours("0") == DARK, colours("0"))
    p.key(51, (CTRL,)); time.sleep(0.2); shot(f"{OUT}/ajustes-1.png")
    p.click(*card(146 + 60 + 8 + 30, TOP + 15)); p.key(ESC)
    until("blanca al momento, con su título", lambda: colours("2") == LIGHT, lambda: colours("2"))
    until("queda en el archivo", lambda: text() == "theme = light\n", text)
    # The last picture of the foot opens it too. Down and right: Spanish.
    p.click(X0 + w - 40, Y0 + h - 15); time.sleep(0.15); p.key(DOWN); p.key(RIGHT); time.sleep(0.15); shot(f"{OUT}/ajustes-3.png")
    # Closed with the last change still warm.
    p.key(LEFT); p.key(RIGHT); p.click(1216, 50)
    a.wait(3); check("se cierra bien", a.returncode == 0, a.returncode)
    check("nada se pierde al cerrar", text() == "theme = light\nlanguage = es\n", text())
    a = start(); time.sleep(0.8)
    check("vuelve blanca", colours("4") == LIGHT, colours("4"))
    # The desktop is dark and the window says it follows it. Then the desktop turns light, and dark again.
    desktop("32,35,38"); p.click(700, 700); p.key(51, (CTRL,)); time.sleep(0.15); p.click(*card(146 + 78 + 8 + 78 + 8 + 30, TOP + 15)); p.key(ESC)
    until("sigue al escritorio oscuro", lambda: colours("5") == DARK, lambda: colours("5"))
    desktop("239,240,241"); until("y al claro, sin tocarla", lambda: colours("6") == LIGHT, lambda: colours("6"))
    desktop("32,35,38"); until("y otra vez al oscuro", lambda: colours("7") == DARK, lambda: colours("7"))
    until("queda en el archivo", lambda: text() == "theme = system\nlanguage = es\n", text)
    a.terminate(); a.wait(3); desktop("239,240,241"); a = start(); time.sleep(0.8)
    check("al abrir ya sabe cómo está el escritorio", colours("8") == LIGHT, colours("8"))
    check("sigue viva", a.poll() is None); a.terminate(); a.wait(3)
    # The folder, the order and the hidden files are as they were left, and one click opens.
    opened = lambda: [line.split(" items of ")[1].strip() for line in open(OUT + "/ajustes.log") if " items of " in line]
    rows = lambda name: shot(f"{OUT}/ajustes-{name}.png").crop((X0 + 212, Y0 + 88, X0 + w, Y0 + 400))
    begin = lambda: app(f"{S}/bin/explorer", log="ajustes.log", home=W, dark=False)
    a = begin(); time.sleep(0.8); check("sin decir nada empieza en casa", opened() == [W], opened())
    p.click(700, 700); p.key(51, (CTRL,)); p.key(DOWN); p.key(DOWN); p.key(RIGHT); p.key(DOWN); p.key(RIGHT); p.key(DOWN); p.key(RIGHT)
    time.sleep(0.15); shot(f"{OUT}/ajustes-10.png"); p.key(ESC)
    until("los tres quedan en el archivo", lambda: "start = last\nclick = single\nhidden = yes\n" in text(), text)
    # Above the folder are .cache, which the program makes, and .config. In it, the biggest first.
    p.click(700, Y0 + 88 + 30 * 2 + 15); time.sleep(0.3); p.click(X0 + 974, Y0 + 72); p.move(400, 780); time.sleep(0.2)
    left = rows("11"); p.click(1216, 50); a.wait(3); check("se cierra bien", a.returncode == 0, a.returncode)
    check("un clic abre la carpeta", f"folder = file://{W}/carpeta\n" in text(), text())
    check("el orden queda en el archivo", "sort = size down\n" in text(), text())
    a = begin(); time.sleep(0.8); p.move(400, 780); time.sleep(0.2)
    check("vuelve a la última carpeta", opened() == [W + "/carpeta"], opened())
    check("igual que se dejó", rows("12").tobytes() == left.tobytes(), "mira ajustes-11 y -12")
    p.click(1216, 50); a.wait(3); os.rename(W + "/carpeta", W + "/otra"); a = begin(); time.sleep(0.8)
    check("si ya no está, empieza en casa", opened() == [W], opened()); a.terminate(); a.wait(3)
    # Nothing it finds in the file stops it from starting.
    os.unlink(KDE); open(FILE, "wb").write(b"\xff\xfe\x00= [\ntheme = blue\nlanguage\n" * 1000); a = start(); time.sleep(0.8)
    check("un archivo estropeado no molesta", a.poll() is None and colours("9") == LIGHT, colours("9")); a.terminate(); a.wait(3)
finally:
    k.terminate(); k.wait(5); shutil.rmtree(W)
print("TODO BIEN" if not bad else f"{bad} FALLOS"); print(open(OUT + "/ajustes.log").read()[-300:])
sys.exit(bad > 0)
