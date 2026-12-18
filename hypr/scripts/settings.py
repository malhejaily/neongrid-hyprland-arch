#!/usr/bin/env python3
"""Local settings, live hardware readings and guarded NEON//GRID recovery."""
from pathlib import Path
from collections import deque
import hashlib, json, os, re, runpy, shutil, subprocess as sp, sys, time
import gi
gi.require_version('Gtk','3.0')
gi.require_version('Gdk','3.0')
from gi.repository import Gdk, Gtk, GLib

here=Path(__file__).resolve().parent
repo=here.parent.parent
grid=runpy.run_path(str(here/'grid.py'),run_name='grid_helpers')
read,get,spawn,flag,state=[grid[k] for k in ('read','get','spawn','flag','state')]
def action(name):
    spawn(*grid['command'],name)

def number(path):
    try: return int(read(path))
    except ValueError: return None

class Sensors:
    def __init__(self):
        cards=[p for p in Path('/sys/class/drm').glob('card[0-9]*/device') if (p/'mem_info_vram_total').exists()]
        self.gpu=max(cards,key=lambda p:number(p/'mem_info_vram_total') or 0,default=Path('/dev/null'))
        self.hw=next(self.gpu.glob('hwmon/hwmon*'),Path('/dev/null'))
        self.prev=None
    def sample(self):
        raw=read(Path('/proc/stat')).splitlines()
        cpu=list(map(int,raw[0].split()[1:9])) if raw else [0]*8
        ram=dict(re.findall(r'^(MemAvailable|MemTotal):\s+(\d+)',read(Path('/proc/meminfo')),re.M))
        net=[]
        for row in read(Path('/proc/net/dev')).splitlines()[2:]:
            iface,_,data=row.partition(':')
            if iface.strip()!='lo' and len(data.split())>=9: net.append([int(data.split()[i]) for i in [0,8]])
        now=(time.monotonic(),sum(cpu),sum(cpu[3:5]),sum(r[0] for r in net),sum(r[1] for r in net))
        load=rx=tx=None
        if self.prev:
            secs,total,idle,down,up=[a-b for a,b in zip(now,self.prev)]
            if total>0: load=max(0,min(100,100*(1-idle/total)))
            if secs>0 and net: rx,tx=[max(0,n/1048576/secs) for n in (down,up)]
        self.prev=now
        def scaled(p,d):
            v=number(p)
            return None if v is None else v/d
        mem=int(ram.get('MemTotal',0))
        return {'CPU':load,'GPU':number(self.gpu/'gpu_busy_percent'),
          'RAM':100*(1-int(ram['MemAvailable'])/mem) if mem and 'MemAvailable' in ram else None,
          'VRAM':scaled(self.gpu/'mem_info_vram_used',1073741824),
          'Download':rx,'Upload':tx,'GPU edge':scaled(self.hw/'temp1_input',1000),
          'GPU power':scaled(self.hw/'power1_average',1000000),'Fan':number(self.hw/'fan1_input')}

def health():
    items=[]
    for name in ['foot','wofi','waybar','hyprlock','swaync-client','pamixer','wl-paste','cliphist','nmtui','playerctl']:
        if not shutil.which(name): items.append('Missing command • '+name)
    cfg=read(repo/'hypr/hyprland.lua')
    keys=re.findall(r'hl.bind\(M \.\. " \+ ([^"]+)"',cfg)
    for key in sorted(set(keys)):
        if not key.endswith(' + ') and keys.count(key)>1: items.append('Repeated key • SUPER + '+key)
    for f in set(re.findall(r'SCRIPTS \.\. "/([\w.-]+)',cfg)):
        if not (here/f).is_file(): items.append('Missing script • '+f)
        elif f.endswith('.sh') and not os.access(here/f,os.X_OK): items.append('Not executable • '+f)
    if not items: items.append('Core tools and direct shortcut targets found')
    items.append('Optional host tools • '+(', '.join(n for n in ('gamemoded','ddcutil','mangohud') if not shutil.which(n)) or 'found'))
    items.append('Clipboard watcher • '+('running' if grid['watcher_ready']() else 'not verified'))
    items.append('Profile watcher • '+('running' if grid['profile_ready']() else 'not verified'))
    try:
        errors=sp.check_output(['hyprctl','configerrors'],text=True,stderr=sp.STDOUT,timeout=2).strip()
        items.append('Hyprland • '+(errors[:250] or 'no configuration errors reported'))
    except (OSError,sp.SubprocessError): items.append('Hyprland IPC unavailable')
    return '\n'.join(items)

# Only run the known manager shipped in the local upgrade snapshots.
manager_hash='a273715fa42bc3d483a531e6b8f4ffaccf44528b4fbd890eb7dd52e916317846'
def recovery(folder,operation='status'):
    if operation not in ('status','apply','restore'): raise ValueError('Unknown operation')
    manager=folder/'manage.py'
    if manager.parent.parent.resolve()!=state.resolve(): raise ValueError('Unexpected snapshot location')
    if folder.is_symlink() or manager.is_symlink() or hashlib.sha256(manager.read_bytes()).hexdigest()!=manager_hash:
        raise ValueError('Unrecognized recovery utility')
    expected = "repo=Path.home()/" + repr(str(repo.resolve().relative_to(Path.home())))
    if expected not in manager.read_text().splitlines(): raise ValueError('Open settings from the installed checkout')
    manifest=json.loads((folder/'manifest.json').read_text())
    for name in manifest:
        path=Path(name)
        if path.is_absolute() or '..' in path.parts or path.parts[0] not in ('hypr','waybar','foot') or not (repo/path).resolve().is_relative_to(repo):
            raise ValueError('Unexpected path in snapshot')
    proc=sp.run(['python3','-I',str(manager),operation],capture_output=True,text=True,timeout=10)
    return proc.returncode==0,(proc.stdout+proc.stderr).strip()

def draw_plot(cr,width,height,series,limit):
    cr.set_source_rgb(.047,.088,.14)
    cr.paint()
    for i in range(1,4):
        cr.set_source_rgba(.5,.7,.9,.13)
        cr.move_to(0,i*height/4); cr.line_to(width,i*height/4); cr.stroke()
    points=[(width*(60-len(series)+i)/59,height-3-(height-6)*min(1,max(0,v/limit)))
            for i,v in enumerate(series) if v is not None]
    if not points: return
    cr.set_source_rgb(.35,.93,.86)
    cr.set_line_width(2)
    for x,y in points: cr.line_to(x,y)
    cr.stroke_preserve()
    cr.line_to(points[-1][0],height)
    cr.line_to(points[0][0],height)
    cr.set_source_rgba(.2,.9,.84,.12)
    cr.fill()
    cr.arc(*points[-1],2.5,0,6.284)
    cr.set_source_rgb(.4,1,.9); cr.fill()

def main(initial):
    GLib.set_prgname('neongrid-settings')
    arabic=read(state/'language')=='ar'
    translations=runpy.run_path(str(here/'language.py'))['ar'] if arabic else {}
    def tr(text):return translations.get(text,text)
    if arabic:Gtk.Widget.set_default_direction(Gtk.TextDirection.RTL)
    window=Gtk.Window(title='NEON//GRID Settings')
    window.set_default_size(940,700)
    window.set_border_width(18)
    window.connect('destroy',Gtk.main_quit)
    window.connect('key-press-event',lambda w,e:w.destroy() if e.keyval==Gdk.KEY_Escape else False)
    css=Gtk.CssProvider()
    css.load_from_data(b'''
    stacksidebar row {padding:8px 10px;}
    stacksidebar row:selected {background:#174044;color:#91ffea;}
    window {background:#080f1c;color:#e1edff;font:14px sans-serif;}
    button,combobox button {background:#15253a;border:1px solid #28425b;color:#ecf5ff;
      padding:10px 12px;border-radius:9px;box-shadow:none;text-shadow:none;}
    button:hover,button:checked,button.active {background:#123c45;border-color:#5ae4d8;color:#a1fff2;}
    .head {color:#63ebdb;font:bold 17px monospace;}
    .sub {color:#b3cde3;font:13px monospace;}
    .card {background:#0c1624;border:1px solid #21334a;padding:10px;border-radius:10px;}
    entry {background:#142338;color:#e1edff;padding:8px;}
    ''')
    Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(),css,600)
    def box(vertical=True,spacing=10):
        return Gtk.Box(orientation=Gtk.Orientation.VERTICAL if vertical else Gtk.Orientation.HORIZONTAL,spacing=spacing)
    def label(parent,text,style='sub'):
        w=Gtk.Label(label=tr(text),xalign=1 if arabic else 0)
        w.set_line_wrap(True)
        w.set_max_width_chars(78)
        w.get_style_context().add_class(style)
        parent.pack_start(w,False,False,0)
        return w
    def button(name,fn):
        b=Gtk.Button(label=tr(name))
        b.connect('clicked',lambda _:fn())
        return b
    def row(parent,*pairs):
        r=box(False)
        r.set_homogeneous(True)
        for name,fn in pairs:r.add(button(name,fn))
        parent.add(r)
    body=box()
    window.add(body)
    head=box(False)
    body.add(head)
    label(head,'NEON//GRID     /     SETTINGS','head')
    def language():
        (state/'language').write_text('en' if arabic else 'ar')
        spawn('python3','-I',here/'settings.py',stack.get_visible_child_name())
        window.destroy()
    head.pack_end(button('English' if arabic else 'العربية',language),False,False,0)
    head.pack_end(button('Island alerts',lambda:spawn('python3','-I',here/'surface.py','toggle')),False,False,0)
    stack=Gtk.Stack()
    stack.set_transition_type(Gtk.StackTransitionType.CROSSFADE)
    stack.set_transition_duration(140)
    stack.set_hhomogeneous(False)
    stack.set_vhomogeneous(False)
    switch=Gtk.StackSidebar(stack=stack)
    panes=box(False,16)
    panes.pack_start(switch,False,False,0)
    panes.pack_start(stack,True,True,0)
    body.pack_start(panes,True,True,0)
    def page(key,name):
        p=box()
        stack.add_titled(p,key,tr(name))
        return p
    desktop=page('desktop','Desktop')
    label(desktop,'SESSION PROFILES')
    tiles=Gtk.Grid(column_spacing=9,row_spacing=9,column_homogeneous=True)
    desktop.add(tiles)
    buttons={}
    for i,(key,title) in enumerate([('focus','Focus'),('game','Manual gaming'),('auto','Auto gaming'),
        ('night','Warm screen'),('ambient','Ambient light'),('zoom','Magnifier'),
        ('private','Private clipboard'),('present','Presentation'),('palette','Accent palette')]):
        b=button(title,lambda k=key:action(k))
        tiles.attach(b,i%3,i//3,1,1); buttons[key]=b
    info=label(desktop,'')
    row(desktop,('Wallpaper gallery',lambda:spawn(here/'wallpaper.sh')),('Workspace plan',lambda:action('sessions')),
        ('Welcome tour',lambda:spawn('python3','-I',here/'tour.py')))
    label(desktop,'AUDIO AND MEDIA')
    row(desktop,('Audio output',lambda:action('audio')),('Toggle mic mute',lambda:spawn('pamixer','--default-source','--toggle-mute')),('Bluetooth',lambda:spawn('blueman-manager')))
    row(desktop,*[(s,lambda k=k:spawn('playerctl',k)) for s,k in [('Previous','previous'),('Play / pause','play-pause'),('Next','next')]])
    media=label(desktop,'')
    perf=page('performance','Performance')
    graph=Gtk.Grid(column_spacing=9,row_spacing=9,column_homogeneous=True)
    perf.add(graph)
    sensors=Sensors()
    charts={}
    capacity=(number(sensors.gpu/'mem_info_vram_total') or 1073741824)/1073741824
    for i,(name,unit,limit) in enumerate([('CPU','%',100),('GPU','%',100),('RAM','%',100),('VRAM','GiB',capacity),('Download','MiB/s',0),('Upload','MiB/s',0)]):
        card=box(spacing=4)
        card.get_style_context().add_class('card')
        title=label(card,name)
        area=Gtk.DrawingArea()
        area.set_size_request(174,74)
        history=deque(maxlen=60)
        area.connect('draw',lambda w,c,h=history,m=limit:draw_plot(c,w.get_allocated_width(),w.get_allocated_height(),h,m or max([.1]+[v for v in h if v!=None])))
        card.add(area)
        graph.attach(card,i%3,i//3,1,1)
        charts[name]=(unit,title,area,history)
    summary=label(perf,'')
    perf.add(button('Game library and launch options',lambda:stack.set_visible_child_name('games')))
    label(perf,'Last 60 samples   /   Network graphs use independent scales')
    row(perf,('Steam',lambda:spawn('flatpak','run','com.valvesoftware.Steam')),
        ('Faugus',lambda:spawn('flatpak','run','io.github.Faugus.faugus-launcher')),
        ('System monitor',lambda:spawn(here/'styled.sh','foot','-e','btop')))
    row(perf,('Gaming profile',lambda:action('game')),('Hardware details',lambda:action('hardware')))
    shortcuts=page('keys','Shortcuts')
    search=Gtk.SearchEntry()
    search.set_placeholder_text(tr('Search by shortcut or action'))
    shortcuts.add(search)
    def logbox(parent):
        sc=Gtk.ScrolledWindow()
        sc.set_policy(Gtk.PolicyType.AUTOMATIC,Gtk.PolicyType.AUTOMATIC)
        text=Gtk.TextView(editable=False,cursor_visible=False,monospace=True)
        text.set_left_margin(10)
        text.set_top_margin(8)
        sc.add(text)
        parent.pack_start(sc,True,True,0)
        return text.get_buffer()
    results=logbox(shortcuts)
    def lookup(*_):
        words=search.get_text().casefold().split()
        matches=[s for s in read(repo/'hypr/keybinds.txt').splitlines() if all(w in s.casefold() for w in words)]
        results.set_text('\n'.join(matches) or tr('No matching shortcuts'))
    search.connect('search-changed',lookup)
    lookup()
    checks=page('checks','Health')
    label(checks,'LOCAL CONFIGURATION')
    checks_text=logbox(checks)
    def inspect():
        checks_text.set_text(health())
    row(checks,('Check now',inspect),('Open config directory',lambda:spawn('xdg-open',repo/'hypr')))
    recovery_page=page('recovery','Recovery')
    label(recovery_page,'Restore the newest phase first. Reapply the oldest phase first.\nA changed file blocks the operation. Sign out and back in after a change.')
    combo=Gtk.ComboBoxText()
    folders=sorted([p for p in state.iterdir() if p.name.startswith(('upgrade-','phase2-','phase3-','phase4-','phase5-','phase6-','rtl-')) and (p/'manifest.json').is_file()],key=lambda p:p.stat().st_mtime,reverse=True)
    for p in folders: combo.append_text(p.name)
    recovery_page.add(combo)
    report=logbox(recovery_page)
    def review(*_):
        index=combo.get_active()
        if index<0:
            report.set_text('No snapshots found')
            return
        try:
            ok,msg=recovery(folders[index])
        except (OSError,ValueError,sp.SubprocessError) as e: ok,msg=False,str(e)
        report.set_text(msg)
        undo.set_sensitive(ok and 'after ' in msg)
        redo.set_sensitive(ok and 'before ' in msg)
    def confirm(op):
        if combo.get_active()<0: return
        folder=folders[combo.get_active()]
        d=Gtk.MessageDialog(transient_for=window,modal=True,message_type=Gtk.MessageType.WARNING,
            buttons=Gtk.ButtonsType.CANCEL,text=op.title()+' '+folder.name+'?')
        d.format_secondary_text('This replaces only the listed configuration files. The current session stays open. Sign out and back in afterward.')
        d.add_button(op.title(),Gtk.ResponseType.OK)
        d.set_default_response(Gtk.ResponseType.CANCEL)
        answer=d.run()
        d.destroy()
        if answer!=Gtk.ResponseType.OK: return
        try: ok,msg=recovery(folder,op)
        except (OSError,ValueError,sp.SubprocessError) as e: ok,msg=False,str(e)
        review()
        report.set_text(msg)
    controls=box(False)
    undo=button('Restore previous files',lambda:confirm('restore'))
    redo=button('Reapply phase',lambda:confirm('apply'))
    for b in (undo,redo):
        controls.add(b)
        b.set_sensitive(False)
    controls.add(button('Open snapshots',lambda:spawn('xdg-open',state)))
    recovery_page.add(controls)
    combo.connect('changed',lambda *_:review() if stack.get_visible_child_name()=='recovery' else None)
    if folders: combo.set_active(0)
    else: review()
    def changed(*_):
        key=stack.get_visible_child_name()
        if key=='checks':inspect()
        if key=='recovery':review()
        if key=='keys':search.grab_focus()
    stack.connect('notify::visible-child-name',changed)
    def tick():
        key=stack.get_visible_child_name()
        if key not in ('desktop','center','performance'):return True
        if key=='desktop':
            for k,b in buttons.items():
                enabled=not (state/'manual-only').exists() if k=='auto' else flag(k)
                style=b.get_style_context()
                if enabled: style.add_class('active')
                else: style.remove_class('active')
            info.set_text('Accent  '+(read(state/'palette') or 'Neon')+'    /    Gaming  '+('on' if flag('playing') else 'off'))
            return True
        sample=sensors.sample()
        for name,(unit,title,area,hist) in charts.items():
            v=sample[name]
            hist.append(v)
            title.set_text(tr(name)+'   '+('—' if v is None else f'{v:.2f} {unit}' if unit=='MiB/s' else f'{v:.1f} {unit}'))
            area.queue_draw()
        summary.set_text('     '.join(k+'  '+('—' if sample[k] is None else f'{sample[k]:.0f} {unit}') for k,unit in [('GPU edge','°C'),('GPU power','W'),('Fan','RPM')]))
        return True
    def music():
        if stack.get_visible_child_name()=='desktop':
            song=get('playerctl','metadata','--format','{{artist}}  ·  {{title}}',timeout=.4)
            mic=get('pamixer','--default-source','--get-mute',timeout=.4)
            media.set_text('Mic '+{'true':'muted','false':'unmuted'}.get(mic,'—')+'    /    '+(song[:56] or 'No active player'))
        return True
    studio=runpy.run_path(str(here/'studio.py'),run_name='settings_studio')
    studio['attach']({**globals(),**locals()})
    window.show_all()
    stack.set_visible_child_name(initial if stack.get_child_by_name(initial) else 'desktop')
    tick()
    GLib.idle_add(lambda:music() and False)
    GLib.timeout_add_seconds(1,tick)
    GLib.timeout_add_seconds(4,music)
    Gtk.main()
if __name__=='__main__': main(sys.argv[1] if len(sys.argv)>1 else 'desktop')
