"""Click-through desktop companion. Starts only for a selected location."""
import gi, fcntl, sys, time, json, runpy
from pathlib import Path
gi.require_version('Gtk','3.0')
gi.require_version('Gdk','3.0')
gi.require_version('GtkLayerShell','0.1')
from gi.repository import Gtk,GLib,Gdk,GtkLayerShell as L
import cairo
run,state=map(Path,sys.argv[1:3])
lock=(run/'widget.lock').open('w')
try: fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
except BlockingIOError:sys.exit()
if not L.is_supported():sys.exit()
g=runpy.run_path(str(Path(__file__).with_name('grid.py')),run_name='widget_grid')
w=Gtk.Window()
w.set_app_paintable(True)
w.set_visual(w.get_screen().get_rgba_visual())
L.init_for_window(w)
L.set_namespace(w,'neongrid-widgets')
L.set_keyboard_mode(w,L.KeyboardMode.NONE)
L.set_layer(w,L.Layer.BOTTOM)
w.connect('realize',lambda win:win.get_window().input_shape_combine_region(cairo.Region(),0,0))
css=Gtk.CssProvider()
css.load_from_data(b'window {background:rgba(6,15,28,0.84);border-radius:18px;} label {padding:20px;color:#8aeee2;font:14px monospace;}')
Gtk.StyleContext.add_provider_for_screen(w.get_screen(),css,600)
label=Gtk.Label()
w.add(label)
def update():
    try: position=json.loads((state/'studio.json').read_text())['widget']
    except (OSError,ValueError,KeyError):position='Off'
    if position=='Off' or not Path(__file__).exists():
        Gtk.main_quit()
        return False
    if any((run/k).exists() for k in ('present','recording','playing')):
        w.hide()
        return True
    for edge,name in [(L.Edge.LEFT,'left'),(L.Edge.RIGHT,'right'),(L.Edge.TOP,'top'),(L.Edge.BOTTOM,'bottom')]:
        L.set_anchor(w,edge,name in position.lower())
        L.set_margin(w,edge,26)
    label.set_text(time.strftime('%H:%M    %a %d %b')+'\n\n'+g['stats']()+'\n'+g['get']('python3','-I',g['here']/'grid.py','lockline'))
    w.show_all()
    return True
GLib.idle_add(lambda:update() and False)
GLib.timeout_add_seconds(5,update)
Gtk.main()
