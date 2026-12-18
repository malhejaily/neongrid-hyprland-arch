"""An optional, input-transparent layer above the wallpaper. No screen capture."""
import fcntl
import math
import os
import time
from pathlib import Path
import gi
gi.require_version('Gtk','3.0')
gi.require_version('Gdk','3.0')
gi.require_version('GtkLayerShell','0.1')
from gi.repository import Gtk, Gdk, GLib, GtkLayerShell as Layer
import cairo

def start(run,state):
    lock=(run/'ambient.lock').open('w')
    try: fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    except BlockingIOError: return
    display=Gdk.Display.get_default()
    if not display or not Layer.is_supported(): return
    screens=[]
    color=[.10,.8,1]
    def draw(w,cr):
        width,height=w.get_allocated_width(),w.get_allocated_height()
        t=time.monotonic()*.13
        cr.set_operator(cairo.OPERATOR_SOURCE)
        cr.set_source_rgba(0,0,0,0)
        cr.paint()
        cr.set_operator(cairo.OPERATOR_OVER)
        cr.scale(width,height)
        for i in range(3):
            x=.5+.45*math.sin(t*.53+i*2.2)
            y=.6+.3*math.cos(t*.6+i*1.8)
            glow=cairo.RadialGradient(x,y,0,x,y,.48)
            hue=color if i!=1 else [.54,.28,1]
            glow.add_color_stop_rgba(0,*hue,.16)
            glow.add_color_stop_rgba(1,*hue,0)
            cr.set_source(glow)
            cr.paint()
        for i in range(46):
            x=(i*.618+.012*math.sin(t+i))%1
            y=(i*.372-t*(.017+.007*(i%3)))%1
            cr.set_source_rgba(*color,.28+.2*math.cos(i+2*t))
            cr.arc(x,y,.0011,0,math.tau)
            cr.fill()
    def build(*_):
        for w in screens: w.destroy()
        screens.clear()
        for i in range(display.get_n_monitors()):
            w=Gtk.Window()
            w.set_app_paintable(True)
            w.set_visual(w.get_screen().get_rgba_visual())
            Layer.init_for_window(w)
            Layer.set_monitor(w,display.get_monitor(i))
            Layer.set_namespace(w,'neongrid-ambient')
            Layer.set_layer(w,Layer.Layer.BOTTOM)
            Layer.set_keyboard_mode(w,Layer.KeyboardMode.NONE)
            Layer.set_exclusive_zone(w,-1)
            for edge in (Layer.Edge.TOP,Layer.Edge.LEFT,Layer.Edge.BOTTOM,Layer.Edge.RIGHT):
                Layer.set_anchor(w,edge,True)
            w.connect('realize',lambda win:win.get_window().input_shape_combine_region(cairo.Region(),0,0))
            w.connect('draw',draw)
            screens.append(w)
    def tick():
        if not Path(__file__).exists() or not (run/'ambient').exists():
            Gtk.main_quit()
            return False
        paused=any((run/f).exists() for f in ('playing','present','recording','focus'))
        if not paused:
            try:
                h=(state/'accent').read_text().strip()
                color[:]=[int(h[i:i+2],16)/255 for i in (0,2,4)]
            except (OSError,ValueError): pass
        for w in screens:
            if paused: w.hide()
            else:
                if not w.get_visible(): w.show_all()
                w.queue_draw()
        GLib.timeout_add(1000 if paused else 100,tick)
        return False
    build()
    for event in ('monitor-added','monitor-removed'): display.connect(event,build)
    GLib.idle_add(tick)
    Gtk.main()

if __name__=='__main__':
    import sys
    start(Path(sys.argv[1]),Path(sys.argv[2]))
