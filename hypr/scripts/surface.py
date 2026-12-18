"""User-triggered snap guide, window picker and event-driven status capsule."""
from pathlib import Path
import fcntl, json, os, re, runpy, subprocess as sp, sys, time
from contextlib import suppress
here=Path(__file__).resolve().parent
g=runpy.run_path(str(here/'grid.py'),run_name='surface_grid')
get,obj,run,state=[g[name] for name in ('get','obj','run','state')]
def arabic():return g['read'](state/'language')=='ar'
def t(en,ar):return ar if arabic() else en
def allowed():
    return not any(g['flag'](x) for x in ('present','recording','focus','playing','private'))
def monitors():
    return obj('hyprctl','-j','monitors') or []
def bounds(m):
    w,h=m['width'],m['height']
    if m.get('transform',0)%2:w,h=h,w
    l,top,r,b=m.get('reserved',[0,0,0,0])
    return m['x']+l,m['y']+top,round(w/m['scale'])-l-r,round(h/m['scale'])-top-b
zones={'left':(0,0,1,2),'right':(1,0,1,2),'up':(0,0,2,1),'down':(0,1,2,1),
       'nw':(0,0,1,1),'ne':(1,0,1,1),'sw':(0,1,1,1),'se':(1,1,1,1),'full':(0,0,2,2)}
def target(m,zone):
    x,y,w,h=bounds(m)
    i,j,a,b=zones[zone]
    return x+i*w//2+9,y+j*h//2+9,max(1,a*w//2-18),max(1,b*h//2-18)
def selector(client):
    address=client.get('address','')
    if not re.fullmatch('0x[0-9a-fA-F]+',address):raise ValueError('Invalid window')
    return '"address:'+address+'"'
def place(client,m,zone):
    if client.get('fullscreen'):return g['message'](t('Leave fullscreen before snapping','اخرج من وضع ملء الشاشة أولاً'))
    w=selector(client)
    x,y,width,height=target(m,zone)
    steps=[]
    if not client.get('floating'):steps.append('hl.dsp.window.float({action="toggle",window='+w+'})')
    steps.extend(['hl.dsp.window.resize({x=%d,y=%d,relative=false,window=%s})'%(width,height,w),
                  'hl.dsp.window.move({x=%d,y=%d,relative=false,window=%s})'%(x,y,w)])
    g['evaluate'](';'.join('hl.dispatch('+s+')' for s in steps))
def gui():
    import gi
    for lib,v in [('Gtk','3.0'),('Gdk','3.0'),('GtkLayerShell','0.1')]:gi.require_version(lib,v)
    global Gtk,Gdk,GLib,L,Gio,GdkPixbuf
    from gi.repository import Gtk,Gdk,GLib,GtkLayerShell as L,Gio,GdkPixbuf
    GLib.set_prgname('neongrid-surface')
    css=Gtk.CssProvider()
    css.load_from_data(b'''
    window {background:transparent;color:#f2fcff;font:14px sans-serif;}
    .body {background:rgba(7,15,28,.97);border:1px solid #477987;border-radius:19px;padding:15px;}
    .pill {background:rgba(4,9,18,.97);border:1px solid #43dec6;border-radius:24px;padding:10px 22px;}
    button {background:#112537;border:1px solid #30485c;border-radius:10px;color:#e6f5ff;padding:10px;box-shadow:none;text-shadow:none;}
    button:hover,button:focus {background:#145055;border-color:#6ce6d6;}
    .heading {color:#70f0d9;font:bold 15px monospace;padding:4px;}
    progressbar trough {background:#263344;min-height:4px;}
    progressbar progress {background:#61efde;min-height:4px;}
    ''')
    Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(),css,600)
def surface(interactive=True,monitor=None):
    w=Gtk.Window()
    w.set_visual(w.get_screen().get_rgba_visual())
    L.init_for_window(w)
    L.set_namespace(w,'neongrid-picker' if interactive else 'neongrid-osd')
    L.set_layer(w,L.Layer.OVERLAY)
    L.set_keyboard_mode(w,L.KeyboardMode.EXCLUSIVE if interactive else L.KeyboardMode.NONE)
    if monitor:
        display=Gdk.Display.get_default()
        for i in range(display.get_n_monitors()):
            mon=display.get_monitor(i)
            rect=mon.get_geometry()
            if (rect.x,rect.y)==(monitor['x'],monitor['y']):L.set_monitor(w,mon);break
    if interactive:
        w.connect('destroy',Gtk.main_quit)
        w.connect('key-press-event',lambda window,e:window.destroy() if e.keyval==Gdk.KEY_Escape else False)
    else:
        import cairo
        L.set_anchor(w,L.Edge.TOP,True)
        L.set_margin(w,L.Edge.TOP,14)
        w.connect('realize',lambda win:win.get_window().input_shape_combine_region(cairo.Region(),0,0))
    return w
def vbox(style='body'):
    b=Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=9)
    b.get_style_context().add_class(style)
    return b
def snap(zone):
    client=obj('hyprctl','-j','activewindow') or {}
    m=next((m for m in monitors() if m['id']==client.get('monitor')),None)
    if not m or not client.get('address'):return g['message'](t('Focus a window first','اختر نافذة أولاً'))
    if zone in zones:return place(client,m,zone)
    gui()
    w=surface(monitor=m)
    for edge in (L.Edge.TOP,L.Edge.BOTTOM,L.Edge.LEFT,L.Edge.RIGHT):L.set_anchor(w,edge,True)
    overlay=Gtk.Overlay()
    w.add(overlay)
    canvas=Gtk.DrawingArea()
    overlay.add(canvas)
    active=['left']
    def draw(area,cr):
        cr.set_source_rgba(.01,.025,.06,.25);cr.paint()
        x,y,a,b=target(m,active[0])
        ox,oy,_,_=bounds(m)
        cr.rectangle(x-ox,y-oy,a,b)
        cr.set_source_rgba(.17,.83,.75,.16);cr.fill_preserve()
        cr.set_source_rgba(.39,1,.89,.95);cr.set_line_width(3);cr.stroke()
    canvas.connect('draw',draw)
    panel=vbox()
    panel.set_halign(Gtk.Align.CENTER);panel.set_valign(Gtk.Align.CENTER)
    overlay.add_overlay(panel)
    panel.add(Gtk.Label(label=t('SNAP   /   Hover to preview · Click to place','تثبيت النافذة   /   مرر للمعاينة واضغط للتطبيق')))
    grid=Gtk.Grid(column_spacing=6,row_spacing=6,column_homogeneous=True)
    panel.add(grid)
    def highlight(k):active[0]=k;canvas.queue_draw();return False
    def pick(k):
        w.hide()
        place(client,m,k)
        w.destroy()
    for i,(k,s) in enumerate(zip(('nw','up','ne','left','full','right','sw','down','se'),'↖↑↗←□→↙↓↘')):
        b=Gtk.Button(label=s)
        b.connect('enter-notify-event',lambda a,e,k=k:highlight(k))
        b.connect('clicked',lambda a,k=k:pick(k))
        grid.attach(b,i%3,i//3,1,1)
    panel.add(Gtk.Label(label=t('Esc cancels   ·   SUPER + T returns to tiling','Esc للإلغاء   ·   SUPER + T للعودة إلى التبليط')))
    w.show_all();Gtk.main()

def switcher():
    clients=sorted((c for c in obj('hyprctl','-j','clients') or [] if c.get('mapped') and not c.get('hidden') and c['workspace']['id']>0),
                   key=lambda c:c.get('focusHistoryID',999) if c.get('focusHistoryID',-1)>=0 else 999)
    if not clients:return
    displays=monitors()
    visible={m['activeWorkspace']['id'] for m in displays}
    gui()
    w=surface(monitor=next((m for m in displays if m.get('focused')),None))
    panel=vbox();w.add(panel)
    panel.add(Gtk.Label(label=t('WINDOWS   /   Tab or arrows · Enter to focus · Esc to close','النوافذ   /   الأسهم للتنقل · Enter للفتح · Esc للإغلاق')))
    scroll=Gtk.ScrolledWindow()
    scroll.set_size_request(670,min(470,170*((len(clients)+2)//3)))
    panel.add(scroll)
    cards=Gtk.Grid(column_spacing=9,row_spacing=9,column_homogeneous=True)
    scroll.add(cards)
    buttons=[]
    previews=[]
    def focus(c):
        w.hide();get('hyprctl','dispatch','hl.dsp.focus({window='+selector(c)+'})');w.destroy()
    for i,c in enumerate(clients):
        b=Gtk.Button()
        card=vbox('card')
        b.add(card)
        m=next((m for m in displays if m['id']==c['monitor']),None)
        drawing=Gtk.DrawingArea();drawing.set_size_request(170,78)
        def layout(a,cr,c=c,m=m):
            cr.set_source_rgb(.03,.06,.11);cr.paint()
            if not m:return
            x,y,ww,hh=bounds(m)
            sx,sy=a.get_allocated_width()/max(ww,1),a.get_allocated_height()/max(hh,1)
            for other in clients:
                if other['workspace']['id']!=c['workspace']['id']:continue
                cr.rectangle((other['at'][0]-x)*sx,(other['at'][1]-y)*sy,other['size'][0]*sx,other['size'][1]*sy)
                cr.set_source_rgba(.24,.87,.8,.8 if c==other else .14);cr.fill()
        drawing.connect('draw',layout)
        card.add(drawing)
        photo=Gtk.Image()
        photo.set_no_show_all(True)
        card.add(photo)
        if m and c['workspace']['id'] in visible:previews.append((c,m,drawing,photo))
        card.add(Gtk.Label(label=f"{c['workspace']['id']:02}    "+c.get('class','')[:20]))
        title=Gtk.Label(label=c.get('title','')[:80] if allowed() else '•••')
        title.set_max_width_chars(23);title.set_ellipsize(3);card.add(title)
        b.connect('clicked',lambda _,c=c:focus(c))
        cards.attach(b,i%3,i//3,1,1);buttons.append(b)
    panel.add(Gtk.Label(label=t('Highlighted rectangles show the location of each window','المستطيل المضيء يوضح موضع النافذة')))
    def capture(_):
        if not allowed():return
        w.hide()
        def take():
            if not allowed():w.show_all();return False
            # Capture the visible desktop once, before remapping the picker.
            try:
                frame=sp.check_output(['grim','-s','0.30','-t','png','-'],timeout=3,stderr=sp.DEVNULL)
                loader=GdkPixbuf.PixbufLoader.new_with_type('png')
                loader.write(frame);loader.close()
                screen=loader.get_pixbuf()
                ox=min(m['x'] for m in displays);oy=min(m['y'] for m in displays)
                for client,m,diagram,photo in previews:
                    left,top=client['at'];width,height=client['size']
                    x=max(0,round((left-ox)*.30));y=max(0,round((top-oy)*.30))
                    a=min(screen.get_width(),round((left+width-ox)*.30))-x
                    b=min(screen.get_height(),round((top+height-oy)*.30))-y
                    if a<=0 or b<=0 or not allowed():continue
                    factor=min(172/a,78/b)
                    pic=screen.new_subpixbuf(x,y,a,b).scale_simple(max(1,int(a*factor)),max(1,int(b*factor)),GdkPixbuf.InterpType.BILINEAR)
                    photo.set_from_pixbuf(pic);photo.show()
                    diagram.set_no_show_all(True);diagram.hide()
            except (GLib.Error,sp.SubprocessError,OSError,ValueError):
                g['message'](t('Screen preview unavailable','معاينة الشاشة غير متاحة'))
            finally:w.show_all()
            return False
        GLib.timeout_add(180,take)
    if allowed():
        btn=Gtk.Button(label=t('Preview visible screen areas • includes overlapping windows','معاينة المناطق الظاهرة بما فيها النوافذ المتداخلة'))
        btn.connect('clicked',capture);panel.add(btn)
    def protect():
        if not allowed():w.destroy();return False
        return True
    if allowed():GLib.timeout_add(400,protect)
    w.show_all();buttons[min(1,len(buttons)-1)].grab_focus();Gtk.main()

def osd(key):
    if key in ('lighter','darker'):
        ext=g['studio']()
        d=ext['options']()
        d['brightness']=min(100,max(45,d['brightness']+(5 if key=='lighter' else -5)))
        ext['write'](ext['prefs'],json.dumps(d))
        ext['configure'](g,d)
        label=t('Screen light','سطوع الشاشة')
        value=d['brightness']
    elif key in ('next','previous','play','pause'):
        if not get('playerctl','status',timeout=.4):
            get('cmus-remote',{'next':'-n','previous':'-r','play':'-u','pause':'-u'}[key])
        else:get('playerctl',{'play':'play-pause','pause':'play-pause'}.get(key,key))
        label=t('Media','الوسائط')+'  ·  '+key
        value=None
    else:
        prefix=['pamixer']+(['--default-source'] if key=='mic' else [])
        get(*prefix,*{'raise':['-i','5'],'lower':['-d','5'],'mute':['-t'],'mic':['-t']}[key])
        value=get(*prefix,'--get-volume')
        if not value.isdigit():return
        value=int(value)
        label=t('Microphone','الميكروفون') if key=='mic' else t('Volume','الصوت')
        if get(*prefix,'--get-mute')=='true':
            label+='  ·  '+t('Muted','مكتوم');value=None
    if (state/'capsule-off').exists():return
    path=run/'capsule-event'
    temp=run/('event-'+str(os.getpid()))
    temp.write_text(json.dumps([label,value]));temp.replace(path)
    with (run/'capsule.lock').open('a') as f:
        try:fcntl.flock(f,fcntl.LOCK_SH|fcntl.LOCK_NB)
        except BlockingIOError:return
    g['spawn']('python3','-I',here/'surface.py','listen')

def listen():
    lock=(run/'capsule.lock').open('a')
    try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    except BlockingIOError:return
    gui()
    w=surface(False)
    b=vbox('pill')
    w.add(b)
    title=Gtk.Label()
    title.get_style_context().add_class('heading')
    title.set_max_width_chars(44);title.set_ellipsize(3)
    b.add(title)
    meter=Gtk.ProgressBar()
    meter.set_size_request(210,4);b.add(meter)
    pending=[0]
    def hide():
        pending[0]=0
        w.hide()
        return False
    def show(text,level=None):
        if (state/'capsule-off').exists() or g['flag']('recording') or g['flag']('present'):return
        title.set_text(text+('    '+str(level)+'%' if level is not None else ''))
        w.show_all()
        if level is not None:meter.set_fraction(max(0,min(1,level/100)))
        else:meter.hide()
        if pending[0]:GLib.source_remove(pending[0])
        pending[0]=GLib.timeout_add(1650,hide)
    last=[0]
    def event(*_):
        if not Path(__file__).exists():Gtk.main_quit();return
        if g['flag']('recording') or g['flag']('present') or g['flag']('private'):w.hide()
        path=run/'capsule-event'
        with suppress(ValueError,OSError,TypeError):
            stamp=path.stat()
            if stamp.st_mtime_ns>last[0] and time.time()-stamp.st_mtime<2:
                last[0]=stamp.st_mtime_ns
                show(*json.loads(path.read_text()))
    monitor=Gio.File.new_for_path(str(run)).monitor_directory(Gio.FileMonitorFlags.NONE,None)
    monitor.connect('changed',event)
    def properties(bus,sender,path,interface,signal,params,*_):
        if not allowed() or (state/'capsule-off').exists():return
        iface,changes,_unused=params.unpack()
        if iface=='org.mpris.MediaPlayer2.Player' and 'Metadata' in changes:
            track=changes['Metadata'].get('xesam:title')
            if track:show('♫    '+str(track)[:55])
        elif iface=='org.freedesktop.UPower.Device' and 'Percentage' in changes:
            amount=int(changes['Percentage'])
            if amount in (5,10,15,20) or amount<=3:show(t('Low battery','البطارية منخفضة'),amount)
    connections=[]
    for kind,iface in [(Gio.BusType.SESSION,'org.mpris.MediaPlayer2.Player'),(Gio.BusType.SYSTEM,'org.freedesktop.UPower.Device')]:
        with suppress(GLib.Error):
            bus=Gio.bus_get_sync(kind,None);connections.append(bus)
            bus.signal_subscribe(None,'org.freedesktop.DBus.Properties','PropertiesChanged',None,iface,Gio.DBusSignalFlags.NONE,properties)
    def notifications(*_):
        if not allowed() or (state/'capsule-off').exists():return
        count=get('swaync-client','-c',timeout=.45)
        if count.isdigit() and int(count):show(t('Notifications','الإشعارات')+'   '+count)
    with suppress(GLib.Error):
        session=Gio.bus_get_sync(Gio.BusType.SESSION,None)
        session.signal_subscribe('org.erikreider.swaync.cc',None,'SubscribeV2','/org/erikreider/swaync/cc',None,Gio.DBusSignalFlags.NONE,notifications)
    low=set()
    def alive():
        if not Path(__file__).exists() or (state/'capsule-off').exists():Gtk.main_quit();return False
        if allowed():
            for path in Path('/sys/class/power_supply').glob('*/capacity'):
                value=g['read'](path)
                if not value.isdigit():continue
                if int(value)>15:low.discard(path)
                elif path not in low:
                    low.add(path)
                    show(t('Low battery','البطارية منخفضة'),int(value))
        return True
    GLib.timeout_add_seconds(30,alive)
    GLib.idle_add(event)
    Gtk.main()

if __name__=='__main__':
    cmd=sys.argv[1]
    if cmd=='listen':listen()
    elif cmd=='switch':switcher()
    elif cmd=='snap':snap(sys.argv[2] if len(sys.argv)>2 else '')
    elif cmd=='toggle':
        p=state/'capsule-off'
        if p.exists():
            p.unlink();g['spawn']('python3','-I',here/'surface.py','listen')
        else:p.touch()
        g['message'](t('Overlay off','تم تعطيل الإشعارات العائمة') if p.exists() else t('Overlay on','تم تفعيل الإشعارات العائمة'))
    else:osd(cmd)
