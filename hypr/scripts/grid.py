#!/usr/bin/env python3
"""NEON//GRID session tools. Only session flags and generated preferences live outside the checkout."""
import runpy, socket, select
import colorsys, fcntl, json, os, re, shutil, subprocess as sp, sys, time
from pathlib import Path
from contextlib import suppress
os.umask(0o077)
home=Path.home()
here=Path(__file__).resolve().parent
bar=home/'.config/waybar/scripts'
state=Path(os.getenv('XDG_STATE_HOME',home/'.local/state'))/'neongrid'
root=Path(os.getenv('XDG_RUNTIME_DIR',home/'.cache'))
run=root/('grid-'+os.getenv('HYPRLAND_INSTANCE_SIGNATURE','local'))
state.mkdir(mode=0o700,parents=True,exist_ok=True)
try: run.mkdir(mode=0o700,parents=True,exist_ok=True)
except OSError:
    run=home/'.cache'/run.name
    run.mkdir(mode=0o700,parents=True,exist_ok=True)
command=['python3','-I',str(here/'grid.py')]
def get(*args,timeout=2):
    try: return sp.check_output(args,text=True,errors="replace",stderr=sp.DEVNULL,timeout=timeout).strip()
    except (OSError,sp.SubprocessError): return ''
def spawn(*args):
    try: sp.Popen(args,start_new_session=True,stdout=sp.DEVNULL,stderr=sp.DEVNULL)
    except OSError: message('Unavailable • '+str(args[0]))
def message(s): get('notify-send','NEON//GRID',s)
def obj(*args):
    try: return json.loads(get(*args))
    except ValueError: return None
def read(f):
    try: return f.read_text().strip()
    except OSError: return ''
def menu(label,options):
    p=sp.run([here/'styled.sh','wofi','--dmenu','--insensitive','--cache-file','/dev/null','--prompt',label],input='\n'.join(options),capture_output=True,text=True)
    return p.stdout.rstrip('\n') if not p.returncode else ''
def flag(name): return (run/name).exists()
def setflag(name,on):
    if on:
        if not flag(name): (run/name).touch()
    elif flag(name): (run/name).unlink(missing_ok=True)
def toggle(name):
    on=not flag(name)
    setflag(name,on)
    return on
def evaluate(code): return get('hyprctl','eval',code)
def wifi():
    native=home/'.config/neongrid/os/bin/wifi-menu'
    if os.access(native,os.X_OK): spawn(native)
    elif shutil.which('nmtui'): spawn(here/'styled.sh','foot','-T','Wi-Fi','-e','nmtui','connect')
    else: message('NetworkManager TUI is unavailable')
def audio():
    sinks=obj('pactl','-f','json','list','sinks') or []
    options={str(i+1)+'   '+s['description']:s['name'] for i,s in enumerate(sinks)}
    if not options: return message('No audio outputs found')
    name=options.get(menu('Audio output',options))
    if name: get('pactl','set-default-sink',name)
def stats():
    ram=dict(re.findall(r'^(MemTotal|MemAvailable):\s+(\d+)',read(Path('/proc/meminfo')),re.M))
    used=(int(ram.get('MemTotal',0))-int(ram.get('MemAvailable',0)))/1048576
    return 'CPU  '+get(bar/'cputemp.sh','plain')+'     GPU  '+get(bar/'gputemp.sh','plain')+f'     RAM  {used:.1f} GiB'
def studio():
    return runpy.run_path(str(here/'studio.py'),run_name='grid_studio')
def accent():
    mode=read(state/'palette')
    if mode=='Custom': return studio()['options']()['accent']
    if mode=='Wallpaper':
        color=get('magick',home/'.cache/neongrid/current.png','-thumbnail','64x64','-depth','8','txt:-',timeout=6)
        colors=[colorsys.rgb_to_hsv(*[int(v[i:i+2],16)/255 for i in (0,2,4)]) for v in re.findall('#([0-9A-Fa-f]{6})',color)]
        if colors:
            hue=max(colors,key=lambda c:c[1]*c[2])[0]
            return ''.join('%02x'%round(x*255) for x in colorsys.hsv_to_rgb(hue,.66,1))
    if mode=='Day / night': mode='Ice' if 6<=time.localtime().tm_hour<18 else 'Amber'
    return {'Ice':'87ceff','Amber':'ffb569','Orchid':'df96ff'}.get(mode,'00e5ff')
def styles(color):
    """Keep generated files separate from Git-managed templates."""
    if not re.fullmatch('[0-9a-f]{6}',color): color='00e5ff'
    dest=Path(os.getenv('XDG_CACHE_HOME',home/'.cache'))/'neongrid/styles'
    dest.mkdir(parents=True,exist_ok=True)
    rgb=', '.join(str(int(color[i:i+2],16)) for i in (0,2,4))
    for app in ('wofi','waybar','swaync','foot'):
        name='foot.ini' if app=='foot' else 'style.css'
        source=home/'.config'/app/name
        if not source.is_file(): continue
        text=source.read_text().replace('00e5ff',color).replace('0, 229, 255',rgb)
        output=dest/(app+source.suffix)
        tmp=output.with_suffix('.'+str(os.getpid())+'.tmp')
        tmp.write_text(text)
        tmp.replace(output)

def warmth(enabled):
    ext=studio()
    ext['configure'](globals(),ext['options']())

def supported(windows):
    result=set()
    for win in windows:
        n=win.get('workspace',{}).get('id')
        if type(n)!=int or not 1<=n<=10 or win.get('hidden'): continue
        cls=(win.get('class') or '').lower()
        if cls=='foot':
            app={'btop':'Monitor','cmus':'Music','yazi':'Files','Quick notes':'Notes'}.get(win.get('title'),'Terminal')
        elif cls in ('google-chrome','com.google.chrome','google-chrome-stable'): app='Chrome'
        elif cls in ('steam','com.valvesoftware.steam'): app='Steam'
        else: continue
        result.add((n,app))
    return sorted(result)

def sessions():
    path=state/'workspace-plan.json'
    apps={'Terminal':'foot','Monitor':'foot -T btop -e btop','Music':'foot -T cmus -e cmus',
          'Files':'foot -T yazi -e yazi','Notes':'python3 -I ~/.config/hypr/scripts/grid.py notes',
          'Chrome':'flatpak run com.google.Chrome','Steam':'flatpak run com.valvesoftware.Steam'}
    choice=menu('Workspace plan',['Save current apps','Review and reopen'])
    if not choice: return
    clients=obj('hyprctl','-j','clients')
    if not isinstance(clients,list): return message('Cannot read the current workspaces')
    current=supported(clients)
    if choice=='Save current apps':
        if not current: return message('No supported apps to save')
        if path.exists() and menu('Replace saved plan?', ['Cancel','Replace'])!='Replace': return
        path.write_text(json.dumps(current))
        return message(f'Saved {len(current)} app and workspace pairs')
    if choice!='Review and reopen': return
    try:
        plan=json.loads(path.read_text())
        pending=sorted({(n,app) for n,app in plan if type(n)==int and 1<=n<=10
                        and app in apps and (n,app) not in current})
    except (OSError,ValueError,TypeError): return message('Save a workspace plan first')
    if not pending: return message('No missing apps')
    choices={f'{n:02}   {app}':(n,app) for n,app in pending}
    selected=menu('Reopen on saved workspace',['Cancel','Open all listed',*choices])
    if selected in choices: pending=[choices[selected]]
    elif selected!='Open all listed': return
    for n,app in pending:
        # Only fixed launchers may run. No titles, URLs or arbitrary command strings.
        evaluate('hl.exec_cmd('+json.dumps(apps[app])+',{workspace="'+str(n)+' silent"})')

def theme():
    color=accent()
    (state/'accent').write_text(color)
    styles(color)
    get('swaync-client','-rs')
    get('pkill','-USR2','-u',str(os.getuid()),'-x','waybar')
    evaluate('hl.config({general={col={active_border={colors={"rgba('+color+'ee)","rgba(8a5cffee)","rgba(ff2bd6ee)"},angle=45}}}})')
def mode(game):
    # Restore the saved Studio settings when leaving the profile.
    setflag('playing',game)
    ext=studio()
    ext['configure'](globals(),ext['options']())
def sync():
    with (run/'profiles.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        _sync_locked()

def _sync_locked():
    game=flag('game') or flag('auto-game')
    if game!=flag('playing'): mode(game)
    quiet=game or flag('focus') or flag('present') or flag('recording')
    if quiet!=flag('inhibited'):
        try:
            sp.run(['swaync-client','-Ia' if quiet else '-Ir','neongrid-profiles'],timeout=2,check=True,stdout=sp.DEVNULL,stderr=sp.DEVNULL)
            setflag('inhibited',quiet)
        except (OSError,sp.SubprocessError): pass
class SessionEvents:
    """Use compositor events, with periodic reconciliation and a polling fallback."""
    def __init__(self):
        self.sock=None
        self.pending=b''
        self.retry=0
        self.endpoint=root/'hypr'/os.getenv('HYPRLAND_INSTANCE_SIGNATURE','local')/'.socket2.sock'
    def close(self):
        if self.sock is not None:self.sock.close()
        self.sock=None
        self.pending=b''
    def wait(self,auto):
        if self.sock is None and time.monotonic()>=self.retry:
            self.retry=time.monotonic()+30
            try:
                self.sock=socket.socket(socket.AF_UNIX,socket.SOCK_STREAM)
                self.sock.settimeout(.5)
                self.sock.connect(str(self.endpoint))
            except OSError:self.close()
        if self.sock is None:
            time.sleep(2 if auto else 4)
            return
        deadline=time.monotonic()+15
        try:
            while (remaining:=deadline-time.monotonic())>0:
                if not select.select([self.sock],[],[],remaining)[0]:return
                batch=self.sock.recv(65536)
                if not batch:
                    self.close()
                    return
                *lines,self.pending=(self.pending+batch).split(b'\n')
                if len(self.pending)>65536:self.pending=b''
                if auto and any(line.partition(b'>>')[0] in
                        (b'openwindow',b'closewindow',b'activewindowv2',b'fullscreen',b'workspacev2',b'focusedmon',b'configreloaded')
                        for line in lines):
                    time.sleep(.08)
                    return
        except OSError:self.close()

def gaming_rules():
    try: rules=json.loads(read(state/'gaming-apps.json'))
    except (ValueError,UnicodeError): rules={}
    if not isinstance(rules,dict): rules={}
    classes=rules.get('classes',[])
    if not isinstance(classes,list): classes=[]
    return {c for c in classes if isinstance(c,str) and c.strip()}, rules.get('fullscreen',True) is not False

def auto_profile(window):
    if (state/'manual-only').exists():
        setflag('auto-game',False)
        return
    classes,fullscreen=gaming_rules()
    if classes:
        clients=obj('hyprctl','-j','clients')
        if not isinstance(clients,list):return
        for client in clients:
            if isinstance(client,dict) and any(client.get(k) in classes for k in ('class','initialClass')):
                setflag('auto-game',True)
                return
    if not fullscreen:
        setflag('auto-game',False)
        return
    if not isinstance(window,dict):return
    game=bool(re.fullmatch('steam_app_[0-9]+|gamescope',window.get('class') or '')) and bool(window.get('fullscreen'))
    setflag('auto-game',game)

def watch():
    lock=(run/'watch.lock').open('w')
    try: fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    except BlockingIOError: return
    failures=0
    events=SessionEvents()
    hour=-1
    ext=studio()
    if ext['prefs'].exists():
        ext['configure'](globals(),ext['options']())
        if ext['options']()['widget']!='Off': spawn('python3','-I',here/'widgets.py',run,state)
    due=0
    try:
        while Path(__file__).exists() and not flag('stop'):
            if not (here/'studio.py').is_file():break
            if os.getenv('HYPRLAND_INSTANCE_SIGNATURE') and not (root/'hypr'/os.environ['HYPRLAND_INSTANCE_SIGNATURE']).is_dir():break
            if time.monotonic()>=due:
                due=time.monotonic()+900
                with suppress(OSError,ValueError,sp.SubprocessError):
                    ext['archive']()
                    if (state/'expiry').exists():ext['clips'](globals(),True)
            auto=not (state/'manual-only').exists()
            w=obj('hyprctl','-j','activewindow') if auto else {}
            failures=failures+1 if w is None else 0
            if failures>=4: break
            auto_profile(w)
            if not flag('starting-record'):
                active=(root/'neongrid-record').exists() and bool(get('pgrep','-u',str(os.getuid()),'-x','wf-recorder'))
                setflag('recording',active)
            else:
                with suppress(FileNotFoundError):
                    if time.time()-(run/'starting-record').stat().st_mtime>10:setflag('starting-record',False)
            sync()
            now=time.localtime().tm_hour
            if hour!=now and read(state/'palette')=='Day / night': theme()
            hour=now
            events.wait(auto)
    finally:
        events.close()
        for f in ('game','focus','present','recording','starting-record','auto-game'): setflag(f,False)
        if (here/'studio.py').is_file():sync()
        elif flag('inhibited'):get('swaync-client','-Ir','neongrid-profiles')
def profile_ready():
    path=run/'watch.lock'
    try:
        with path.open('r') as lock:fcntl.flock(lock,fcntl.LOCK_SH|fcntl.LOCK_NB)
    except BlockingIOError:return True
    except OSError:pass
    return False

def watcher_ready():
    pid=read(run/'watcher')
    return pid.isdigit() and get('ps','-p',pid,'-o','comm=').split('/')[-1]=='wl-paste'
def privacy():
    return flag('private') or flag('present')
def status():
    labels=[]
    if privacy(): labels.append('PRIVATE' if watcher_ready() else 'LOGIN NEEDED')
    if flag('playing'): labels.append('GAME')
    if flag('focus'): labels.append('FOCUS')
    if flag('present'): labels.append('PRESENT')
    sources=obj('pactl','-f','json','list','source-outputs') or []
    if any(s.get('corked',False) in (False,'no') for s in sources): labels.append('AUDIO IN')
    if any(get('fuser',p) for p in Path('/dev').glob('video*')): labels.append('CAM')
    print(json.dumps({'text':' · '.join(labels) or '◈','tooltip':'Control center • SUPER + X\nAudio and camera activity is best effort.'}))
def action(a):
    if a in ('record-start','record-live','record-end'):
        setflag('starting-record',a=='record-start')
        setflag('recording',a!='record-end')
        sync()
        return
    if a=='styles':
        ext=studio()
        ext['bar_config'](ext['options']())
        return styles(read(state/'accent'))
    if a=='sessions': return sessions()
    if a=='night':
        enabled=toggle('night')
        warmth(enabled)
        return
    if a=='ambient':
        if toggle('ambient'):
            spawn('python3','-I',here/'ambient.py',run,state)
        return
    if a=='reload':
        if (state/'studio.json').exists() or flag('playing') or flag('night'): mode(flag('playing'))
        if flag('zoom'): evaluate('hl.config({cursor={zoom_factor=1.65}})')
        return
    if a=='watch': return watch()
    if a=='clipboard':
        (run/'watcher').write_text(str(os.getpid()))
        os.execlp('wl-paste','wl-paste','--watch',*command,'store')
    if a=='wifi': return wifi()
    if a=='audio': return audio()
    if a=='status': return status()
    if a=='stats': return print(stats())
    if a=='theme': return theme()
    if a=='store':
        if not privacy() and os.getenv('CLIPBOARD_STATE') not in ('sensitive','clear','nil'):
            os.execlp('cliphist','cliphist','store')
        return
    if a=='logout':
        if menu('End this session?', ['Cancel','Log out'])=='Log out': get('hyprctl','dispatch','hl.dsp.exit()')
    elif a=='wipe':
        if menu('Delete clipboard history?', ['Cancel','Clear history'])=='Clear history':
            if sp.run(['cliphist','wipe']).returncode==0: message('History cleared')
    elif a in ('game','focus','present','private'):
        toggle(a)
        sync()
        if flag(a) and a!='private' and not profile_ready(): spawn(*command,'watch')
        if privacy() and not watcher_ready():
            message('Sign out and back in before relying on clipboard privacy')
        elif a=='private': message('Clipboard history paused' if privacy() else 'Clipboard history resumed')
    elif a in ('auto','gaming-refresh'):
        f=state/'manual-only'
        if a=='auto':
            if f.exists(): f.unlink()
            else: f.touch()
        auto_profile(obj('hyprctl','-j','activewindow'))
        sync()
        if not profile_ready(): spawn(*command,'watch')
    elif a=='palette':
        selected=menu('Desktop accent',['Neon','Wallpaper','Ice','Amber','Orchid','Day / night'])
        if selected:
            ext=studio()
            if ext['prefs'].exists():
                prefs=ext['options']()
                prefs['custom']=False
                ext['write'](ext['prefs'],json.dumps(prefs))
            (state/'palette').write_text(selected)
            theme()
            if selected=='Day / night' and not profile_ready(): spawn(*command,'watch')
    elif a=='zoom':
        evaluate('hl.config({cursor={zoom_factor='+('1.65' if toggle('zoom') else '1')+'}})')
    elif a=='notes':
        spawn(here/'styled.sh','foot','-T','Quick notes','-e','nano',state/'notes.txt')
    elif a in ('panel','overview','hardware'): panel(a)
def panel(view):
    import gi
    gi.require_version('Gtk','3.0')
    gi.require_version('Gdk','3.0')
    from gi.repository import Gtk,Gdk,GLib
    GLib.set_prgname('neongrid-panel')
    win=Gtk.Window(title='NEON//GRID')
    win.set_border_width(22)
    win.connect('destroy',Gtk.main_quit)
    win.connect('key-press-event',lambda w,e: w.destroy() if e.keyval==Gdk.KEY_Escape else False)
    color=read(state/'accent')
    if not re.fullmatch('[0-9a-f]{6}',color): color='00e5ff'
    css=Gtk.CssProvider()
    css.load_from_data(('''
    window { background:#0a101c; color:#daecff; font:14px sans-serif; }
    button {background:#131f31; color:#e1ebfb; border:1px solid #293e58;
      border-radius:12px; padding:13px; box-shadow:none; text-shadow:none; }
    button:hover, button.enabled {background:#193048; color:ACC; border-color:ACC;}
    .title {font:bold 18px monospace; color:ACC;}
    .meta {font:13px monospace; color:#b3c6dc;}
    ''').replace('ACC','#'+color).encode())
    Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(),css,600)
    container=Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=14)
    win.add(container)
    def label(s,style='meta'):
        l=Gtk.Label(label=s,xalign=0)
        l.get_style_context().add_class(style)
        container.pack_start(l,False,False,0)
        return l
    label('NEON//GRID    /    '+{'panel':'CONTROL CENTER','hardware':'HARDWARE','overview':'WORKSPACES'}[view],'title')
    line=label('')
    grid=Gtk.Grid(column_spacing=8,row_spacing=8,column_homogeneous=True)
    container.add(grid)
    def add(i,name,fn,enabled=False):
        b=Gtk.Button(label=name)
        if enabled: b.get_style_context().add_class('enabled')
        def click(*_):
            win.hide()
            while Gtk.events_pending(): Gtk.main_iteration_do(False)
            fn()
            win.destroy()
        b.connect('clicked',click)
        grid.attach(b,i%3,i//3,1,1)
        return b
    if view=='overview':
        line.set_text('Select a workspace  /  current workspace highlighted')
        active=(obj('hyprctl','-j','activeworkspace') or {}).get('id')
        clients=obj('hyprctl','-j','clients') or []
        spaces={s['id']:s['name'] for s in obj('hyprctl','-j','workspaces') or [] if s['id']>0}
        for i,n in enumerate(sorted(set(range(1,11))|spaces.keys())):
            apps=[w['class'][:19] for w in clients if w['workspace']['id']==n and not w.get('hidden')]
            name=spaces.get(n,str(n))[:20]
            title=f'{n:02}   '+(name if name!=str(n) else 'Workspace')
            button=add(i,title+'\n'+(' · '.join(apps)[:24] or 'Empty'),lambda n=n:get('hyprctl','dispatch','hl.dsp.focus({workspace = '+str(n)+'})'),active==n)
            # Draw window geometry without taking screenshots or exposing titles.
            windows=[w for w in clients if w['workspace']['id']==n and not w.get('hidden')]
            drawing=Gtk.DrawingArea()
            drawing.set_size_request(148,52)
            def layout(area,cr,items=windows):
                width,height=area.get_allocated_width(),area.get_allocated_height()
                cr.set_source_rgb(.035,.06,.10)
                cr.paint()
                if not items: return
                low=[min(w['at'][d] for w in items) for d in (0,1)]
                span=[max(1,max(w['at'][d]+w['size'][d] for w in items)-low[d]) for d in (0,1)]
                scale=min((width-4)/span[0],(height-4)/span[1])
                for w in items:
                    x,y=[(w['at'][d]-low[d])*scale for d in (0,1)]
                    cr.rectangle(x+(width-span[0]*scale)/2,y+(height-span[1]*scale)/2,
                                 max(1,w['size'][0]*scale-1),max(1,w['size'][1]*scale-1))
                    cr.set_source_rgba(.18,.52,.68,.65)
                    cr.fill_preserve()
                    cr.set_source_rgb(.44,.9,.95)
                    cr.set_line_width(1)
                    cr.stroke()
            drawing.connect('draw',layout)
            button.set_image(drawing)
            button.set_image_position(Gtk.PositionType.TOP)
            button.set_always_show_image(True)
    else:
        def update():
            line.set_text(stats())
            return True
        update()
        GLib.timeout_add_seconds(4,update)
        if view=='hardware':
            label(get('uname','-sr'))
            label(read(Path('/sys/class/dmi/id/board_name'))+'    /    BIOS '+read(Path('/sys/class/dmi/id/bios_version')))
            label(next((s.split(':')[-1].strip() for s in read(Path('/proc/cpuinfo')).splitlines() if s.startswith('model name')),''))
            for s in get('lspci').splitlines():
                if 'VGA compatible' in s: label(s.split('controller:')[-1].strip()[:78])
            label(get('lsblk','-dn','-o','MODEL,SIZE'))
            add(0,'Live monitor',lambda:spawn(here/'styled.sh','foot','-e','btop'))
            if sys.platform.startswith('linux'): add(1,'3D anatomy',lambda:spawn('python3','-I',here/'hardware.py'))
        else:
            entries=[
              ('Wi-Fi','wifi'),('Bluetooth',['blueman-manager']),('Output','audio'),
              ('Focus','focus'),('Manual gaming','game'),('Presentation','present'),
              ('Private clipboard','private'),('Clear history','wipe'),('Quick notes','notes'),
              ('Workspaces','overview'),('Hardware','hardware'),('Accent','palette'),
              ('Wallpaper',[here/'wallpaper.sh']),('Notifications',['swaync-client','-t']),('Record',[here/'record.sh','toggle']),
              ('Warm screen','night'),('Ambient light','ambient'),('App plan','sessions'),
              ('Settings',['python3','-I',here/'settings.py']),('Performance',['python3','-I',here/'settings.py','performance']),('Recovery',['python3','-I',here/'settings.py','recovery']),
              ('Auto gaming','auto'),('Lock',['hyprlock']),('Power',['wlogout','-b','4','-p','layer-shell'])]
            for i,(name,key) in enumerate(entries):
                enabled=(not (state/'manual-only').exists() if key=='auto' else isinstance(key,str) and flag(key))
                add(i,name,lambda k=key:spawn(*command,k) if isinstance(k,str) else spawn(*k),enabled)
            volume=Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL,0,100,1)
            volume.set_value(float(get('pamixer','--get-volume') or 0))
            volume.connect('value-changed',lambda s:get('pamixer','--set-volume',str(int(s.get_value()))))
            label('OUTPUT VOLUME   /   %')
            container.add(volume)
            label('Esc closes   ·   Highlighted profiles are enabled')
    win.show_all()
    Gtk.main()
def lockline():
    lines=get(bar/'prayer.sh','times').splitlines()[1:]
    now=time.strftime('%H:%M')
    times=[s.split() for s in lines if re.fullmatch(r'[A-Za-z]+\s+\d\d:\d\d',s) and 'Sunrise' not in s]
    text=''
    for prayer,hm in times:
        if hm>now:
            minutes=int(hm[:2])*60+int(hm[3:])-int(now[:2])*60-int(now[3:])
            text=f'{prayer} {hm}  ({minutes//60}h {minutes%60:02}m)'
            break
    weather=root/('waybar-weather-'+str(os.getuid())+'.json')
    with suppress(OSError,ValueError,KeyError,IndexError,TypeError):
        if time.time()-weather.stat().st_mtime<7200:
            temp=int(json.loads(read(weather))['current_condition'][0]['temp_C'])
            text+=f'     {temp}°C'
    print(text.strip())
if __name__=='__main__':
    if sys.argv[1:]==['lockline']: lockline()
    else: action(sys.argv[1] if len(sys.argv)>1 else 'panel')
