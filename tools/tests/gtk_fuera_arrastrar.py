"""A small GTK 3 window for the drag-and-drop test: it drags a list of files out and writes, one
line each time, what another program gives it. Run with GDK_BACKEND=wayland.

    gtk_fuera_arrastrar.py source=LIST out=FILE [actions=copy-move|copy]

`LIST` is read on every drag, one path a line. `out` gets one JSON list of the addresses of each
drop, in the order they came.
"""
import json
import sys

import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
from gi.repository import Gdk, Gtk


def option(name, default=""):
    for arg in sys.argv[1:]:
        if arg.startswith(name + "="):
            return arg.split("=", 1)[1]
    return default


SOURCE = option("source")
OUT = option("out")
ACTIONS = option("actions", "copy-move")


def addresses():
    paths = [line for line in open(SOURCE).read().splitlines() if line]
    return ["file://" + path for path in paths]


def on_press(_widget, event):
    # The right button moves the window, which a client cannot place by itself on Wayland.
    if event.button == 3:
        win.get_window().begin_move_drag(3, int(event.x_root), int(event.y_root), event.time)
        return True
    return False


def on_data_get(_widget, _context, data, _info, _time):
    data.set_uris(addresses())


def on_drop(_widget, _context, _x, _y, data, _info, time):
    got = data.get_uris() or []
    with open(OUT, "a") as log:
        log.write(json.dumps(got) + "\n")
    Gtk.drag_finish(_context, True, False, time)


win = Gtk.Window()
win.set_title("fuera")
win.set_decorated(False)
win.set_default_size(240, 240)
box = Gtk.EventBox()
box.override_background_color(Gtk.StateType.NORMAL, Gdk.RGBA(0.0, 1.0, 0.0, 1.0))
win.add(box)
targets = [Gtk.TargetEntry.new("text/uri-list", 0, 0), Gtk.TargetEntry.new("text/plain", 0, 1)]
acts = Gdk.DragAction.COPY | (Gdk.DragAction.MOVE if ACTIONS == "copy-move" else 0)
box.drag_source_set(Gdk.ModifierType.BUTTON1_MASK, targets, acts)
box.add_events(Gdk.EventMask.BUTTON_PRESS_MASK)
box.connect("button-press-event", on_press)
box.connect("drag-data-get", on_data_get)
box.drag_dest_set(Gtk.DestDefaults.ALL, targets, Gdk.DragAction.COPY | Gdk.DragAction.MOVE)
box.connect("drag-data-received", on_drop)
win.connect("destroy", Gtk.main_quit)
win.show_all()
Gtk.main()
