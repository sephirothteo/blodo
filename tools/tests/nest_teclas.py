"""F1 and the button in the foot, in a wide window and a narrow one."""
import os, tempfile, time
from nest import Pretend, app, kwin, shot, ESC

out = os.environ["NEST"]
k = kwin()
try:
    with tempfile.TemporaryDirectory() as home:
        a = app(os.environ["PRUEBAS"] + "/bin/explorer", args=(home,), home=home, LC_ALL=os.environ.get("TEST_LANG", "es_ES.UTF-8"))
        try:
            time.sleep(0.8)
            p = Pretend()
            def snap(name):
                time.sleep(0.25)
                return shot(f"{out}/teclas-{name}.png").crop((380, 210, 900, 650)).tobytes()
            p.move(100, 200)
            before = snap("lista")
            p.key(59)
            opened = snap("f1")
            assert opened != before
            p.key(59)
            assert snap("cerrada") == before
            p.click(1164, 809)
            assert snap("boton") == opened
            p.key(ESC)
            assert snap("esc") == before
            p.key(59)
            time.sleep(0.15)
            p.click(1020, 110)
            assert snap("cruz") == before
            p.key(59)
            time.sleep(0.15)
            p.click(100, 200)
            assert snap("fuera") == before
            p.move(1231, 825)
            p.button(0x110, True)
            for i in range(1, 41):
                p.move(1231 - i * 12, 825 - i * 8)
                time.sleep(0.01)
            p.button(0x110, False)
            time.sleep(0.3)
            p.key(59)
            p.move(400, 310)
            top = snap("estrecha")
            p.wheel(480)
            assert snap("rueda") != top
            assert a.poll() is None
        finally:
            a.terminate()
            a.wait(3)
finally:
    k.terminate()
    k.wait(5)
