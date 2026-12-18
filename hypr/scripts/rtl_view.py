"""Unicode-aware viewer for Foot's pipe actions and the Waybar weather report."""
import datetime as dt
import json,os,sys,subprocess,threading
from pathlib import Path
import gi
gi.require_version('Gtk','3.0')
gi.require_version('Gdk','3.0')
from gi.repository import Gtk,Gdk,GLib,Pango

home=Path.home()
state=Path(os.getenv('XDG_STATE_HOME',home/'.local/state'))/'neongrid'
cache=Path(os.getenv('XDG_RUNTIME_DIR','/tmp'))/f'waybar-weather-{os.getuid()}.json'
ar=(state/'language').exists() and (state/'language').read_text().strip()=='ar'
def tr(en,arabic):return arabic if ar else en
def isolate(text):return '\u2068'+str(text)+'\u2069'
def value(d,key):
    rows=d.get(key) or []
    return str(rows[0].get('value','')).strip() if rows else ''
def condition(row):
    return (value(row,'lang_ar') if ar else '') or value(row,'weatherDesc')
def forecast(d):
    place=d['nearest_area'][0]
    names=list(dict.fromkeys(value(place,k) for k in ('areaName','region','country') if value(place,k)))
    current=d['current_condition'][0]
    info=[(tr('Feels like','المحسوسة'),current['FeelsLikeC']+' °C'),
          (tr('Humidity','الرطوبة'),current['humidity']+'%'),
          (tr('Wind','الرياح'),current['windspeedKmph']+tr(' km/h',' كم/س'))]
    days=[]
    for day in d['weather']:
        times=[]
        for entry in day['hourly']:
            hh,mm=divmod(int(entry['time']),100)
            times.append((f'{hh:02}:{mm:02}',condition(entry),entry['tempC']+' °C',entry.get('chanceofrain','–')+'%'))
        days.append((day['date'],day['mintempC']+'°  –  '+day['maxtempC']+' °C',times))
    return names,current['temp_C']+' °C',condition(current),info,days

def label(text,style='',align=0):
    l=Gtk.Label(label=str(text),xalign=align,selectable=True)
    l.set_line_wrap(True)
    l.set_line_wrap_mode(Pango.WrapMode.WORD_CHAR)
    l.set_max_width_chars(58)
    if style:l.get_style_context().add_class(style)
    return l

def vertical():return Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=12)
def weather(body):
    if ar:Gtk.Widget.set_default_direction(Gtk.TextDirection.RTL)
    top=Gtk.Box(spacing=14)
    stamp=label('', 'muted')
    top.pack_start(stamp,True,True,0)
    refresh=Gtk.Button(label=tr('Refresh','تحديث'))
    top.add(refresh)
    body.add(top)
    report=vertical()
    body.pack_start(report,True,True,0)
    def display(failed=False):
        refresh.set_sensitive(True)
        try:
            names,temp,desc,info,days=forecast(json.loads(cache.read_text()))
            updated=dt.datetime.fromtimestamp(cache.stat().st_mtime).strftime('%Y-%m-%d  %H:%M')
        except (OSError,ValueError,TypeError,IndexError,AttributeError,KeyError):
            stamp.set_text(tr('No forecast available. Try Refresh.','التوقعات غير متوفرة. حاول التحديث.'))
            return False
        for c in report.get_children():c.destroy()
        stamp.set_text((tr('Offline • saved forecast','دون اتصال • توقعات محفوظة') if failed else tr('Last updated','آخر تحديث'))+'   '+isolate(updated))
        if names:report.add(label(names[0],'location',.5))
        if len(names)>1:report.add(label(tr('  ·  ','  •  ').join(map(isolate,names[1:])),'muted',.5))
        report.add(label(temp,'temperature',.5))
        report.add(label(desc,'description',.5))
        stats=Gtk.Box(spacing=10,homogeneous=True)
        for key,v in info:
            cell=vertical()
            cell.get_style_context().add_class('metric')
            cell.add(label(key,'muted',.5))
            cell.add(label(isolate(v),'',.5))
            stats.add(cell)
        report.add(stats)
        tabs=Gtk.Notebook()
        for date,rng,times in days:
            tab=vertical()
            tab.set_border_width(12)
            tab.add(label(isolate(rng),'description',.5))
            grid=Gtk.Grid(column_spacing=18,row_spacing=7)
            for j,fields in enumerate([(tr('Time','الوقت'),tr('Conditions','الحالة'),tr('Temp','الحرارة'),tr('Rain','المطر'))]+times):
                for i,txt in enumerate(fields):
                    cell=label(txt,'muted' if not j else '',.5)
                    if i==1:cell.set_hexpand(True)
                    grid.attach(cell,i,j,1,1)
            tab.add(grid);tabs.append_page(tab,Gtk.Label(label=date))
        report.add(tabs)
        report.show_all()
        return False
    def update(*_):
        refresh.set_sensitive(False)
        stamp.set_text(tr('Updating…','جارٍ التحديث…'))
        def fetch():
            try:
                p=subprocess.run([home/'.config/waybar/scripts/weather.sh','refresh'],capture_output=True,timeout=14)
                failed=p.returncode!=0
            except (OSError,subprocess.SubprocessError):failed=True
            GLib.idle_add(display,failed)
        threading.Thread(target=fetch,daemon=True).start()
    refresh.connect('clicked',update)
    display()
    if not cache.exists() or dt.datetime.now().timestamp()-cache.stat().st_mtime>900:update()

def reader(body,content):
    body.add(label(tr('Terminal text   /   Arabic & English','نص الطرفية   /   العربية والإنجليزية'),'description'))
    view=Gtk.TextView(editable=False,cursor_visible=True,wrap_mode=Gtk.WrapMode.WORD_CHAR)
    view.set_pixels_above_lines(3)
    view.set_pixels_below_lines(3)
    view.set_left_margin(16);view.set_right_margin(16)
    buf=view.get_buffer()
    buf.set_text(content.replace('\x00',''))
    scroll=Gtk.ScrolledWindow()
    scroll.add(view)
    body.pack_start(scroll,True,True,0)
    body.add(label(tr('Select and copy with Ctrl+C   ·   Esc closes','حدد النص وانسخه باستخدام Ctrl+C   ·   Esc للإغلاق'),'muted'))
def main():
    is_weather=sys.argv[1:]==['weather']
    content='' if is_weather else sys.stdin.buffer.read().decode('utf8','replace')
    GLib.set_prgname('neongrid-reader')
    if ar:Gtk.Widget.set_default_direction(Gtk.TextDirection.RTL)
    title=tr('Weather','الطقس') if is_weather else tr('Terminal reader','قارئ الطرفية')
    win=Gtk.Window(title=title)
    win.set_default_size(630 if is_weather else 825,710 if is_weather else 520)
    win.set_border_width(18)
    win.connect('destroy',Gtk.main_quit)
    win.connect('key-press-event',lambda w,e:w.destroy() if e.keyval==Gdk.KEY_Escape else False)
    css=Gtk.CssProvider()
    css.load_from_data(b'''
    window, notebook, textview, textview text {background:#0b1420;color:#e9f5ff;}
    * {font-family:"Noto Sans Arabic","DejaVu Sans",sans-serif;font-size:16px;}
    textview text {font-size:19px;}
    .muted {color:#a9bed3;font-size:14px;}
    .location {font-weight:bold;font-size:25px;}
    .temperature {color:#68f4dc;font-size:34px;font-weight:bold;}
    .description {color:#98f4eb;font-weight:bold;font-size:17px;}
    .metric,button {background:#172d40;color:#e4f6ff;border:1px solid #255166;border-radius:10px;padding:7px 12px;}
    notebook header {background:#102434;color:#d5edff;}
    notebook tab:checked {color:#68f4dc;}
    ''')
    Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(),css,600)
    body=vertical()
    if is_weather:
        sc=Gtk.ScrolledWindow()
        sc.set_policy(Gtk.PolicyType.NEVER,Gtk.PolicyType.AUTOMATIC)
        sc.add(body);win.add(sc);weather(body)
    else:win.add(body);reader(body,content)
    win.show_all()
    Gtk.main()
if __name__=='__main__':main()
