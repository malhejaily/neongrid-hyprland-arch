"""NEON//GRID Phase 4. All runtime preferences stay outside the checkout."""
from pathlib import Path
import ast, datetime, hashlib, json, math, operator, os, re, shutil, subprocess as sp, sys, tempfile, time
import runpy
from contextlib import suppress
home=Path.home()
here=Path(__file__).resolve().parent
repo=here.parent.parent
state=Path(os.getenv('XDG_STATE_HOME',home/'.local/state'))/'neongrid'
cache=Path(os.getenv('XDG_CACHE_HOME',home/'.cache'))/'neongrid'
prefs=state/'studio.json'
limits={'gap':(6,0,24),'outer':(14,0,44),'radius':(14,0,32),'border':(2,1,7),
        'opacity':(92,60,100),'blur':(8,0,15),'brightness':(100,45,100),
        'warmth':(0,0,55),'height':(38,34,60)}
defaults={k:v[0] for k,v in limits.items()}
defaults.update(motion=True,bottom=False,widget='Off',accent='00e5ff',custom=False)
def read(path):
    try: return path.read_text().strip()
    except (OSError,UnicodeError): return ''
def load(path,fallback):
    try: return json.loads(read(path))
    except ValueError:return fallback
def write(path,text):
    path.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile('w',dir=path.parent,delete=False) as tmp:
        tmp.write(text)
    os.replace(tmp.name,path)
def options():
    d=defaults.copy()
    raw=load(prefs,{})
    for k,v in (raw if isinstance(raw,dict) else {}).items():
        if k in limits and type(v)==int and limits[k][1]<=v<=limits[k][2]: d[k]=v
        elif k in ('motion','bottom','custom') and type(v)==bool:d[k]=v
        elif k=='accent' and isinstance(v,str) and re.fullmatch('[a-f0-9]{6}',v):d[k]=v
        elif k=='widget' and v in ('Off','Top left','Top right','Bottom left','Bottom right'):d[k]=v
    return d
def configure(g,d,preview=False):
    playing=g['flag']('playing')
    bright=d['brightness']/100
    warm=max(d['warmth'],31 if g['flag']('night') else 0)/100
    shader='[[EMPTY]]'
    if bright!=1 or warm:
        shader=str(g['run']/('preview.frag' if preview else 'display.frag'))
        text=read(here/'warm.frag').replace('1.0, 0.87, 0.69',f'{bright:.4f}, {bright*(1-.42*warm):.4f}, {bright*(1-warm):.4f}')
        write(Path(shader),text)
    color=d['accent'] if d['custom'] else read(state/'accent')
    if not re.fullmatch('[a-f0-9]{6}',color):color='00e5ff'
    motion=str(d['motion'] and not playing).lower()
    blur=str(d['blur']>0 and not playing).lower()
    code=('hl.config({general={gaps_in=%d,gaps_out=%d,border_size=%d,col={active_border={colors={"rgba(%see)","rgba(8a5cffee)","rgba(ff2bd6ee)"},angle=45}}},'
          'decoration={rounding=%d,inactive_opacity=%.2f,blur={enabled=%s,size=%d},screen_shader=%s},animations={enabled=%s}})'%
          (d['gap'],d['outer'],d['border'],color,d['radius'],d['opacity']/100,blur,max(1,d['blur']),json.dumps(shader),motion))
    g['evaluate'](code)
def bar_config(d):
    text=read(home/'.config/waybar/config.jsonc')
    text=re.sub(r'"position":\s*"(top|bottom)"','"position": "'+('bottom' if d['bottom'] else 'top')+'"',text,count=1)
    text=re.sub(r'"height":\s*\d+','"height": '+str(d['height']),text,count=1)
    if d['bottom']:text=text.replace('"margin-top"','"margin-bottom"',1)
    write(cache/'styles/bar.jsonc',text)
def saved(g,d):
    previous=options()
    write(state/'studio-previous.json',json.dumps(previous))
    write(prefs,json.dumps(d))
    if d['custom']:
        if not previous['custom']:write(state/'prior-palette',read(state/'palette') or 'Neon')
        write(state/'palette','Custom')
    elif read(state/'palette')=='Custom':write(state/'palette',read(state/'prior-palette') or 'Neon')
    bar_config(d)
    g['theme']()
    configure(g,d)
    if any(previous[k]!=d[k] for k in ('bottom','height')):
        g['spawn'](g['bar']/'bar.sh','apply')
    if d['widget']!='Off': g['spawn']('python3','-I',here/'widgets.py',g['run'],state)
def archive():
    """Capture changed managed text configs. Excludes histories, notes, account data and environment."""
    dest=state/'config-backups'
    files=['hypr/hyprland.lua','hypr/keybinds.txt','hypr/hyprlock.conf','hypr/hypridle.conf','waybar/config.jsonc','waybar/style.css','wofi/style.css','foot/foot.ini','swaync/style.css']
    files+=['hypr/scripts/'+x for x in ('grid.py','studio.py','settings.py','tour.py','widgets.py','language.py','surface.py','record.sh','autostart.sh','styled.sh','ambient.py','wallpaper.sh')]
    data={f:(repo/f).read_bytes() for f in files if (repo/f).is_file() and not (repo/f).is_symlink()}
    if prefs.exists(): data['studio.json']=prefs.read_bytes()
    signature=hashlib.sha256(b''.join(k.encode()+b'\0'+v for k,v in sorted(data.items()))).hexdigest()
    if read(dest/'last')==signature and any(dest.glob('*-'+signature[:12])): return
    path=dest/(datetime.datetime.now().strftime('%Y%m%d-%H%M%S-%f')+'-'+signature[:12])
    for name,content in data.items():
        p=path/name
        p.parent.mkdir(parents=True,mode=0o700,exist_ok=True)
        p.write_bytes(content)
    write(dest/'last',signature)
def calculate(expr):
    ops={ast.Add:operator.add,ast.Sub:operator.sub,ast.Mult:operator.mul,ast.Div:operator.truediv,
         ast.Mod:operator.mod,ast.FloorDiv:operator.floordiv,ast.Pow:operator.pow}
    def visit(n):
        if isinstance(n,ast.Constant) and type(n.value) in (float,int): v=n.value
        elif isinstance(n,ast.UnaryOp) and type(n.op) in (ast.UAdd,ast.USub):v=visit(n.operand)*(-1 if isinstance(n.op,ast.USub) else 1)
        elif isinstance(n,ast.BinOp) and type(n.op) in ops:
            a,b=visit(n.left),visit(n.right)
            if isinstance(n.op,ast.Pow) and abs(b)>12:raise ValueError
            v=ops[type(n.op)](a,b)
        else:raise ValueError
        if isinstance(v,complex) or not math.isfinite(v) or abs(v)>1e100:raise ValueError
        return v
    if len(expr)>100:raise ValueError
    return str(visit(ast.parse(expr.replace('^','**'),mode='eval').body))
def security(g):
    get=g['get']
    rows=[]
    def log(unit):
        try:return sp.check_output(['journalctl','-b','-u',unit,'--no-pager','-o','cat','-n','1500'],stderr=sp.DEVNULL,text=True,errors='replace',timeout=4).splitlines()
        except (OSError,sp.SubprocessError):return []
    for service in ('ufw','sshd','usbguard','auditd','snapper-timeline.timer'):
        status=get('systemctl','show','-p','ActiveState','--value',service)
        rows.append(f'{service:<27} {status or "unverified"}')
    rows.append('UFW startup preference       '+('enabled' if 'ENABLED=yes' in read(Path('/etc/ufw/ufw.conf')) else 'unverified'))
    block=get('journalctl','-k','-b','-g','UFW BLOCK','-n','1','-o','short-iso','--no-pager')
    rows.append('Last logged firewall block   '+(block.split()[0] if 'UFW BLOCK' in block else 'unavailable'))
    ssh=log('sshd')
    rows.append('\nSSH • current boot, latest 1,500 accessible journal lines')
    if ssh and not ssh[0].startswith('--'):
        success=[s for s in ssh if 'Accepted ' in s]
        failed=sum('Failed password' in s or 'Failed publickey' in s for s in ssh)
        rows.append(f'{len(success)} sign-ins   /   {failed} failed password or key attempts')
        for s in success[-4:]:
            match=re.search(r'Accepted (\w+) for (\S+) from ([0-9a-fA-F:.]+)',s)
            if match:rows.append('  '+ '   '.join(match.groups()))
    else:rows.append('No accessible SSH entries')
    rows.append('\nPackages • local databases only')
    try:
        r=sp.run(['pacman','-Qu'],text=True,capture_output=True,timeout=5)
        rows.append('Pending upgrades   '+(str(len(r.stdout.splitlines())) if not r.stderr else 'unavailable'))
        if r.stdout: rows.extend(r.stdout.splitlines()[:6])
    except (OSError,sp.SubprocessError):rows.append('Upgrade check unavailable')
    feed=home/'arch-security.json'
    if feed.is_file():
        try:
            audit=sp.run(['arch-audit','--source',feed,'-q'],capture_output=True,text=True,timeout=6)
            if audit.returncode==0:
                rows.append('Offline tracker matches • '+str(len(audit.stdout.splitlines())))
                rows.extend(audit.stdout.splitlines()[:20])
            else: rows.append('Offline audit unavailable')
        except (OSError,sp.SubprocessError):rows.append('Offline audit unavailable')
    rows.append('Tracker matches may be stale. No live CVE feed was fetched.')
    backups=sorted((state/'config-backups').glob('20*'))
    rows.append('\nLatest config copy   '+(backups[-1].name if backups else 'none'))
    return '\n'.join(rows)
def games():
    base=home/'.var/app/com.valvesoftware.Steam/data/Steam/steamapps'
    for p in base.glob('appmanifest_*.acf'):
        match=re.fullmatch(r'appmanifest_(\d+).acf',p.name)
        name=re.search(r'"name"\s+"([^"]+)"',read(p))
        if match and name and not name[1].lower().startswith(('proton','steam linux runtime','steamworks')):yield name[1],match[1]
def clips(g,expire=False):
    """Retain hashes only. Favorites stay in cliphist and aren't copied into another store."""
    rows=g['get']('cliphist','list',timeout=5).splitlines()
    records={hashlib.sha256(r.encode()).hexdigest():r for r in rows if re.match(r'^\d+\t',r)}
    if expire and (state/'expiry').exists() and records:
        now=int(time.time())
        since=load(state/'clip-age.json',{})
        fav=load(state/'favorites.json',[])
        for key,line in records.items():
            if (state/'expiry').exists() and key not in fav and now-since.get(key,now)>=86400:
                sp.run(['cliphist','delete'],input=line+'\n',text=True,stdout=sp.DEVNULL,stderr=sp.DEVNULL,timeout=3)
        write(state/'clip-age.json',json.dumps({k:since.get(k,now) for k in records}))
    return records

def attach(ui):
    import gi
    gi.require_version('Gtk','3.0')
    from gi.repository import Gtk,Gdk,GdkPixbuf,GLib,Gio
    from threading import Thread
    g=ui['grid']
    tr=ui['tr']
    stack,window,page,label,row,button,box,logbox=[ui[k] for k in ('stack','window','page','label','row','button','box','logbox')]
    spawn=g['spawn']
    action=lambda key:spawn(*g['command'],key)
    def clear(container):
        for child in container.get_children():child.destroy()
    def scroll(p):
        sc=Gtk.ScrolledWindow()
        sc.set_policy(Gtk.PolicyType.NEVER,Gtk.PolicyType.AUTOMATIC)
        p.pack_start(sc,True,True,0)
        inner=box()
        sc.add(inner)
        return inner
    def confirm(text):
        d=Gtk.MessageDialog(transient_for=window,modal=True,message_type=Gtk.MessageType.QUESTION,buttons=Gtk.ButtonsType.CANCEL,text=tr(text))
        d.add_button(tr('Continue'),Gtk.ResponseType.OK)
        d.set_default_response(Gtk.ResponseType.CANCEL)
        result=d.run()
        d.destroy()
        return result==Gtk.ResponseType.OK
    def combo(items,initial):
        c=Gtk.ComboBoxText()
        for item in items:c.append_text(tr(item))
        c.set_active(items.index(initial))
        return c
    editor=page('style','Appearance')
    label(editor,'DESKTOP STUDIO','head')
    fields={}
    pairs=Gtk.Grid(column_spacing=12,row_spacing=8,column_homogeneous=False)
    editor.add(pairs)
    for i,(name,key) in enumerate(zip(['Inner gaps','Outer gaps','Corners','Border','Inactive opacity %','Blur','Software light %','Warmth','Bar height'],limits)):
        _,lo,hi=limits[key]
        s=Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL,lo,hi,1)
        s.set_hexpand(True)
        s.set_value_pos(Gtk.PositionType.RIGHT)
        pairs.attach(Gtk.Label(label=tr(name),xalign=0),i%2*2,i//2,1,1)
        pairs.attach(s,i%2*2+1,i//2,1,1)
        fields[key]=s
    toggles=box(False)
    editor.add(toggles)
    for key,name in [('motion','Animations'),('bottom','Bottom bar'),('custom','Custom accent')]:
        fields[key]=Gtk.CheckButton(label=tr(name))
        toggles.add(fields[key])
    color=Gtk.ColorButton()
    color.connect('color-set',lambda *_:fields['custom'].set_active(True))
    toggles.add(color)
    presets=box(False)
    editor.add(presets)
    presets.add(Gtk.Label(label=tr('Widgets')))
    places=['Off','Top left','Top right','Bottom left','Bottom right']
    widget=combo(places,'Off')
    presets.add(widget)
    def fill(d):
        for key,w in fields.items():
            if key in limits:w.set_value(d[key])
            else:w.set_active(d[key])
        rgba=Gdk.RGBA()
        rgba.parse('#'+d['accent'])
        color.set_rgba(rgba)
        widget.set_active(places.index(d['widget']))
    def values():
        d={k:int(w.get_value()) if k in limits else w.get_active() for k,w in fields.items()}
        c=color.get_rgba()
        d.update(accent=''.join('%02x'%round(v*255) for v in [c.red,c.green,c.blue]),widget=places[widget.get_active()])
        return d
    for title,changes in [('Neon',{}),('Compact',dict(gap=3,outer=6,radius=6,blur=3)),('Calm',dict(motion=False,opacity=100,blur=0,warmth=15))]:
        presets.add(button(title,lambda c=changes:fill({**defaults,**c})))
    fill(options())
    note=label(editor,'Preview changes the compositor for 15 seconds. Apply saves bar and widget settings too.')
    preview=[None]
    def reset():
        preview[0]=None
        configure(g,options())
        note.set_text('Saved appearance restored.')
        return False
    def cancel():
        if preview[0] is not None:
            GLib.source_remove(preview[0])
            reset()
    def tryout():
        cancel()
        configure(g,values(),True)
        preview[0]=GLib.timeout_add_seconds(15,reset)
        note.set_text('Preview requested. Returns to the saved style in 15 seconds.')
    def apply():
        cancel()
        archive()
        saved(g,values())
        note.set_text('Style saved. The new accent applies to newly launched terminals.')
    def previous():
        prev=load(state/'studio-previous.json',None)
        if prev and prev.keys()==defaults.keys(): fill(prev)
        else:note.set_text('No earlier studio settings saved.')
    window.connect('destroy',lambda *_:cancel())
    row(editor,('Preview',tryout),('Apply',apply),('Revert',lambda:(cancel(),fill(options()))),('Load previous',previous))
    label(editor,'Software dimming changes pixels. It does not adjust monitor power.')
    if shutil.which('ddcutil'):
        def hardware():
            value=int(fields['brightness'].get_value())
            if confirm(f'Set display 1 hardware brightness to {value}%?'):
                spawn('ddcutil','--display','1','setvcp','10',str(value))
        editor.add(button('Use light setting for hardware brightness',hardware))
    else:label(editor,'Hardware brightness unavailable • ddcutil missing')
    gallery=page('gallery','Wallpapers')
    large=Gtk.Image()
    large.set_size_request(280,156)
    gallery.add(large)
    chosen=[None]
    detail=label(gallery,'Select a thumbnail to preview it')
    images=[]
    def load_gallery():
        for folder in [home/'.config/hypr/wallpapers',home/'Pictures/wallpapers']:
            images.extend(sorted(p for p in folder.rglob('*') if p.suffix.lower() in ('.png','.jpg','.jpeg','.webp') and p.is_file()))
    def preview_image(p):
        try:
            large.set_from_pixbuf(GdkPixbuf.Pixbuf.new_from_file_at_scale(str(p),500,172,True))
            chosen[0]=p
            detail.set_text(p.name[:68])
        except GLib.Error:detail.set_text('Unable to read image')
    row(gallery,('Apply wallpaper',lambda:chosen[0] and spawn(here/'wallpaper.sh',chosen[0])),('Random',lambda:spawn(here/'wallpaper.sh','random')))
    thumbs=Gtk.Grid(column_spacing=6,row_spacing=6,column_homogeneous=True)
    scroll(gallery).add(thumbs)
    def addthumb():
        if not images or stack.get_visible_child_name()!='gallery':return False
        i=len(thumbs.get_children())
        p=images.pop(0)
        tiny=home/'.cache/neongrid/thumbs'/(p.stem+'.png')
        try: pix=GdkPixbuf.Pixbuf.new_from_file_at_scale(str(tiny if tiny.exists() else p),142,78,True)
        except GLib.Error:return True
        b=Gtk.Button(image=Gtk.Image.new_from_pixbuf(pix))
        b.set_tooltip_text(p.name)
        b.connect('clicked',lambda *_:preview_image(p))
        thumbs.attach(b,i%4,i//4,1,1)
        b.show_all()
        return True
    center=page('center','Command')
    label(center,'COMMAND CENTER','head')
    signal=label(center,'Reading local sensors…')
    plots=box(False)
    plots.set_homogeneous(True)
    center.add(plots)
    mini=[]
    for metric in ('CPU','GPU','RAM'):
        card=box(spacing=3)
        label(card,metric)
        area=Gtk.DrawingArea()
        area.set_size_request(126,48)
        area.connect('draw',lambda w,c,m=metric:ui['draw_plot'](c,w.get_allocated_width(),w.get_allocated_height(),ui['charts'][m][3],100))
        card.add(area)
        mini.append(area)
        plots.add(card)
    def repaint():
        if stack.get_visible_child_name()=='center':
            for a in mini:a.queue_draw()
        return True
    GLib.timeout_add_seconds(1,repaint)
    media=box(False)
    cover=Gtk.Image()
    cover.set_size_request(64,64)
    media.add(cover)
    now=label(media,'')
    center.add(media)
    row(center,('Previous',lambda:spawn('playerctl','previous')),('Play / pause',lambda:spawn('playerctl','play-pause')),('Next',lambda:spawn('playerctl','next')))
    row(center,('Wi-Fi',lambda:action('wifi')),('Bluetooth',lambda:spawn('blueman-manager')),('Audio device',lambda:action('audio')),('Quick controls',lambda:action('panel')))
    row(center,('Focus',lambda:action('focus')),('Gaming',lambda:action('game')),('Performance',lambda:stack.set_visible_child_name('performance')),('Security',lambda:stack.set_visible_child_name('security')))
    mix=scroll(center)
    def mixer():
        clear(mix)
        streams=g['obj']('pactl','-f','json','list','sink-inputs') or []
        if not streams:label(mix,'No active application audio streams')
        for stream in streams:
            index=str(stream['index'])
            name=stream.get('properties',{}).get('application.name','Audio stream')
            line=box(False)
            label(line,name[:24])
            slider=Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL,0,100,1)
            slider.set_hexpand(True)
            v=next(iter(stream.get('volume',{}).values()),{})
            slider.set_value(min(100,100*v.get('value',0)/65536))
            def volume(s,n=index):
                if getattr(s,'pending',0):GLib.source_remove(s.pending)
                def send():
                    s.pending=0
                    spawn('pactl','set-sink-input-volume',n,str(int(s.get_value()))+'%')
                    return False
                s.pending=GLib.timeout_add(90,send)
            slider.connect('value-changed',volume)
            line.pack_start(slider,True,True,0)
            line.add(button('Mute / unmute',lambda n=index:spawn('pactl','set-sink-input-mute',n,'toggle')))
            mix.add(line)
        mix.show_all()
    row(center,('Refresh mixer',mixer),('Privacy',lambda:stack.set_visible_child_name('clipboard')),('Launcher',lambda:stack.set_visible_child_name('find')))
    media_cache={'lock':'','until':0,'art':None}
    def refresh():
        if stack.get_visible_child_name()=='clipboard' and g['privacy']() and history.get_children():clear(history)
        if stack.get_visible_child_name()=='center':
            signals=[]
            for name in ('CPU','GPU','RAM'):
                hist=ui['charts'][name][3]
                if hist and hist[-1]!=None:signals.append(f'{name} {hist[-1]:.0f}%')
            if time.monotonic()>=media_cache['until']:
                media_cache['lock']=g['get']('python3','-I',here/'grid.py','lockline')
                media_cache['until']=time.monotonic()+60
            signal.set_text('    '.join(signals)+'    '+media_cache['lock']+'\nUpdates cached • '+(read(home/'.cache/neongrid/updates.count') or 'unknown')+'     Gaming • '+('on' if g['flag']('playing') else 'off'))
            title=g['get']('playerctl','metadata','--format','{{artist}}  ·  {{title}}',timeout=.5)
            now.set_text(title[:62] or 'No active player')
            url=g['get']('playerctl','metadata','mpris:artUrl',timeout=.5)
            if media_cache['art']==url:return True
            media_cache['art']=url
            cover.clear()
            if url.startswith('file:///'):
                path=Gio.File.new_for_uri(url).get_path()
                with suppress(GLib.Error,OSError,TypeError):
                    if Path(path).is_file() and Path(path).stat().st_size<12_000_000:
                        cover.set_from_pixbuf(GdkPixbuf.Pixbuf.new_from_file_at_scale(path,64,64,True))
        return True
    GLib.timeout_add_seconds(5,refresh)
    center.add(button('Open recording dashboard',lambda:stack.set_visible_child_name('recorder')))
    sec=page('security','Security')
    label(sec,'SECURITY   /   LOCAL RECORDS','head')
    report=logbox(sec)
    def audit():
        report.set_text('Reading local services and logs…')
        def collect():
            try:text=security(g)
            except Exception as e:text='Could not read local records • '+str(e)
            def display_report():
                if stack.get_visible_child_name()=='security':report.set_text(text)
                return False
            GLib.idle_add(display_report)
        Thread(target=collect,daemon=True).start()
    row(sec,('Refresh',audit),('Config backups',lambda:spawn('xdg-open',state/'config-backups')),('Recovery',lambda:stack.set_visible_child_name('recovery')))
    label(sec,'Service state is separate from active firewall rules. Private log details stay on this machine.')
    library=page('games','Games')
    label(library,'GAME LIBRARY','head')
    row(library,('Steam',lambda:spawn('flatpak','run','com.valvesoftware.Steam')),
        ('Faugus library',lambda:spawn('flatpak','run','io.github.Faugus.faugus-launcher')),
        ('Live graphs',lambda:stack.set_visible_child_name('performance')))
    row(library,('Toggle gaming profile',lambda:action('game')),('Toggle automatic detection',lambda:action('auto')))
    def choose_gaming_apps():
        selected,fullscreen=g['gaming_rules']()
        dialog=Gtk.Dialog(title=tr('Automatic gaming apps'),transient_for=window,modal=True)
        dialog.set_default_size(610,530)
        dialog.add_button(tr('Cancel'),Gtk.ResponseType.CANCEL)
        dialog.add_button(tr('Save'),Gtk.ResponseType.OK)
        content=dialog.get_content_area()
        content.set_border_width(14)
        content.set_spacing(8)
        enabled=Gtk.CheckButton(label=tr('Auto gaming'))
        enabled.set_active(not (state/'manual-only').exists())
        content.add(enabled)
        fallback=Gtk.CheckButton(label=tr('Also activate for any focused fullscreen Steam game or Gamescope'))
        fallback.set_active(fullscreen)
        content.add(fallback)
        label(content,'Selected apps keep gaming on until their last window closes. Open an app first if it is missing.')
        search_apps=Gtk.SearchEntry()
        search_apps.set_placeholder_text(tr('Filter apps or enter an exact window class'))
        entry_row=box(False)
        entry_row.pack_start(search_apps,True,True,0)
        content.add(entry_row)
        choices=scroll(content)
        names={key:key for key in selected}
        for app in Gio.AppInfo.get_all():
            if app.should_show() and hasattr(app,'get_startup_wm_class'):
                key=app.get_startup_wm_class()
                if key:names[key]=app.get_display_name()
        for title,appid in games():names['steam_app_'+appid]=title
        live=set()
        for client in g['obj']('hyprctl','-j','clients') or []:
            for field in ('class','initialClass'):
                key=client.get(field)
                if key:
                    live.add(key)
                    names.setdefault(key,key)
        def changed(check,key):
            if check.get_active():selected.add(key)
            else:selected.discard(key)
        def render(*_):
            clear(choices)
            query=search_apps.get_text().strip().casefold()
            for key in sorted(names,key=lambda k:(k not in selected,k not in live,names[k].casefold())):
                title=names[key] if names[key]==key else names[key]+'  ·  '+key
                if query not in title.casefold():continue
                check=Gtk.CheckButton(label=('●  ' if key in live else '')+title)
                check.set_active(key in selected)
                check.connect('toggled',changed,key)
                choices.add(check)
            choices.show_all()
        def add_class(*_):
            key=search_apps.get_text().strip()
            if key:
                names.setdefault(key,key)
                selected.add(key)
                search_apps.set_text('')
                render()
        entry_row.add(button('Add class',add_class))
        search_apps.connect('activate',add_class)
        search_apps.connect('search-changed',render)
        render()
        dialog.show_all()
        try:
            if dialog.run()==Gtk.ResponseType.OK:
                write(state/'gaming-apps.json',json.dumps(dict(classes=sorted(selected),fullscreen=fallback.get_active())))
                if enabled.get_active():(state/'manual-only').unlink(missing_ok=True)
                else:(state/'manual-only').touch()
                action('gaming-refresh')
        finally:dialog.destroy()
    library.add(button('Automatic gaming apps',choose_gaming_apps))
    mango=bool(list(Path('/var/lib/flatpak/runtime').glob('org.freedesktop.Platform.VulkanLayer.MangoHud*')) or list((home/'.local/share/flatpak/runtime').glob('org.freedesktop.Platform.VulkanLayer.MangoHud*')))
    daemon=bool(shutil.which('gamemoded'))
    hud=Gtk.CheckButton(label=tr('Request MangoHud on a fresh Steam launch' if mango else 'MangoHud Flatpak extension unavailable'))
    hud.set_sensitive(mango)
    library.add(hud)
    gamemode=Gtk.CheckButton(label=tr('Request GameMode for Steam' if daemon else 'GameMode host daemon unavailable'))
    gamemode.set_sensitive(daemon and bool(shutil.which('gamemoderun')))
    library.add(gamemode)
    label(library,'Close Steam before using launch options. Already running clients can ignore them.')
    def launch_game(appid):
        args=['flatpak','run']
        if hud.get_active():args+=['--env=MANGOHUD=1']
        if gamemode.get_active():args.insert(0,'gamemoderun')
        spawn(*args,'com.valvesoftware.Steam','steam://rungameid/'+appid)
    game_list=scroll(library)
    def load_games():
        for name,appid in sorted(games()):game_list.add(button(name,lambda i=appid:launch_game(i)))
        if not game_list.get_children():label(game_list,'Use the Steam or Faugus library above.')
        game_list.show_all()
    clipboard=page('clipboard','Clipboard')
    label(clipboard,'CLIPBOARD   /   LOCAL HISTORY','head')
    label(clipboard,'Load manually. Stars protect entries from this expiration rule only. Clearing history or cliphist eviction can remove favorites.')
    history=scroll(clipboard)
    def display(favorites=False):
        clear(history)
        if g['privacy']():label(history,'History hidden while privacy or presentation is on.')
        else:
            stored=clips(g)
            fav=set(load(state/'favorites.json',[]))
            def star(k):
                if k in fav:fav.discard(k)
                else:fav.add(k)
                write(state/'favorites.json',json.dumps(sorted(fav)))
                display(favorites)
            def copy(k):
                if g['privacy']():return
                current=clips(g).get(k)
                if current:
                    try:
                        data=sp.check_output(['cliphist','decode'],input=(current+'\n').encode(),timeout=5)
                        sp.run(['wl-copy'],input=data,timeout=5)
                    except sp.SubprocessError:pass
            for k,item in list(sorted(stored.items(),key=lambda pair:pair[0] not in fav))[:100]:
                if favorites and k not in fav:continue
                r=box(False)
                r.add(button('★' if k in fav else '☆',lambda key=k:star(key)))
                r.pack_start(button(item.partition('\t')[2][:52],lambda key=k:copy(key)),True,True,0)
                history.add(r)
            if not history.get_children():label(history,'Nothing to show')
        history.show_all()
    expire=Gtk.CheckButton(label=tr('Expire nonfavorites 24 hours after first observation'))
    expire.set_active((state/'expiry').exists())
    def expiry(b):
        if b.get_active():
            if not confirm('Automatically delete nonfavorite history entries after 24 hours?'):
                b.set_active(False)
                return
            write(state/'expiry','yes')
        else:
            (state/'expiry').unlink(missing_ok=True)
            (state/'clip-age.json').unlink(missing_ok=True)
    expire.connect('toggled',expiry)
    clipboard.add(expire)
    row(clipboard,('Load history',display),('Stars',lambda:display(True)),('Hide',lambda:clear(history)),('Pause / resume',lambda:(clear(history),action('private'))))
    finder=page('find','Launcher')
    query=Gtk.SearchEntry()
    query.set_placeholder_text(tr('App name, = (12 + 5) * 3, or / filename'))
    finder.add(query)
    label(finder,'File search checks Documents, Desktop, Downloads and Pictures. Hidden files are excluded.')
    results=scroll(finder)
    apps=[]
    def search(*_):
        q=query.get_text().strip()
        clear(results)
        if q.startswith('='):
            try:
                value=calculate(q[1:].strip())
                results.add(button('Copy   '+value,lambda:sp.run(['wl-copy'],input=value,text=True)))
            except (ValueError,ArithmeticError,SyntaxError,OverflowError):label(results,'Enter a valid arithmetic expression.')
        elif q.startswith('/'):
            pattern=q[1:].strip().casefold()
            if len(pattern)<2:label(results,'Enter at least two characters.')
            else:
                def deliver(matches):
                    if query.get_text().strip()!=q:return False
                    for path in matches:
                        results.add(button(str(path.relative_to(home))[:72],lambda p=path:spawn('xdg-open',p.parent)))
                    if not matches:label(results,'No matching files')
                    results.show_all()
                    return False
                def find():
                    found=[]
                    for directory in ('Documents','Desktop','Downloads','Pictures'):
                        for folder,dirs,files in os.walk(home/directory):
                            dirs[:]=[d for d in dirs if not d.startswith('.')]
                            for file in files:
                                if not file.startswith('.') and pattern in file.casefold():found.append(Path(folder)/file)
                                if len(found)>=40:break
                            if len(found)>=40:break
                        if len(found)>=40:break
                    GLib.idle_add(deliver,found)
                Thread(target=find,daemon=True).start()
        else:
            def openapp(a):
                try:a.launch([],None);window.destroy()
                except GLib.Error:pass
            for app in [a for a in apps if q.casefold() in a.get_display_name().casefold()][:48]:
                results.add(button(app.get_display_name(),lambda a=app:openapp(a)))
        results.show_all()
    query.connect('search-changed',search)
    def launch_first(*_):
        if query.get_text().strip().startswith('/'):return
        search()
        items=results.get_children()
        if items and isinstance(items[0],Gtk.Button):items[0].clicked()
    query.connect('activate',launch_first)
    page_rec=page('recorder','Recording')
    label(page_rec,'Screen recorder','head')
    rec_text=label(page_rec,'Ready')
    label(page_rec,'Audio source')
    sources=Gtk.ComboBoxText()
    page_rec.add(sources)
    script=here/'record.sh'
    def populate_audio():
        sources.remove_all()
        sources.append('none',tr('No audio'))
        sources.append('system',tr('System audio'))
        sources.append('mic',tr('Microphone'))
        for dev in g['obj']('pactl','-f','json','list','sources') or []:
            if re.fullmatch(r'[a-zA-Z0-9._:-]+',dev['name']):
                sources.append('device:'+dev['name'],str(dev.get('description') or dev['name']))
        previous=read(state/'record-audio') or 'none'
        if not sources.set_active_id(previous):sources.set_active(0)
    def save_source():
        selected=sources.get_active_id()
        if selected:write(state/'record-audio',selected+'\n')
        rec_text.set_text(tr('Saved'))
    def record(kind):
        save_source()
        window.hide()
        spawn(script,'start',kind)
        window.destroy()
    def status_rec():
        if stack.get_visible_child_name()=='recorder':
            status=g['obj'](script,'status') or {}
            live=status.get('class')=='recording'
            rec_text.set_text(tr('Recording in progress')+'   '+status.get('text','') if live else tr('Ready'))
            startbuttons.set_sensitive(not live)
            stopbutton.set_sensitive(live)
        return True
    row(page_rec,('Refresh sources',populate_audio),('Save source',save_source))
    label(page_rec,'Recording starts after this window closes. CTRL + Print stops it.')
    startbuttons=box(False)
    startbuttons.set_homogeneous(True)
    startbuttons.add(button('Record region',lambda:record('region')))
    startbuttons.add(button('Record screen',lambda:record('screen')))
    page_rec.add(startbuttons)
    stopbutton=button('Stop recording',lambda:spawn(script,'stop'))
    page_rec.add(stopbutton)
    def recordings():
        folder=Path(os.getenv('XDG_VIDEOS_DIR',home/'Videos'))/'Recordings'
        folder.mkdir(parents=True,exist_ok=True)
        spawn('xdg-open',folder)
    page_rec.add(button('Open recordings',recordings))
    GLib.timeout_add_seconds(1,status_rec)
    def entered(*_):
        key=stack.get_visible_child_name()
        if key!='clipboard':clear(history)
        if key!='security':report.set_text('')
        if key=='gallery':
            if not images and not thumbs.get_children():load_gallery()
            GLib.idle_add(addthumb)
        if key=='games' and not game_list.get_children():load_games()
        if key=='recorder':populate_audio();status_rec()
        if key=='security':audit()
        if key=='center':GLib.idle_add(lambda:(mixer(),refresh(),False)[2])
        if key=='find':
            if not apps:apps.extend(sorted((a for a in Gio.AppInfo.get_all() if a.should_show()),key=lambda a:a.get_display_name().lower()))
            search()
            query.grab_focus()
    stack.connect('notify::visible-child-name',entered)
