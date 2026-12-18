"""Build a private, offline Linux hardware atlas from selected model fields."""
import argparse
import json
import os
from pathlib import Path
import platform
import subprocess
import tempfile


def read(path):
    try:
        return Path(path).read_text(errors='replace').strip()
    except OSError:
        return ''


def inventory():
    parts = [[] for _ in range(11)]

    def add(index, key, value):
        value = ' '.join(str(value).replace('|', ' ').split())
        if value and value.lower() not in ('default string', 'to be filled by o.e.m.', 'system product name'):
            parts[index].append([key, value])

    add(0, 'Architecture', platform.machine())
    add(0, 'Kernel', platform.system())
    dmi = Path('/sys/class/dmi/id')
    for index, key, field in [(1, 'System', 'product_name'), (1, 'Vendor', 'sys_vendor'),
                              (2, 'Board', 'board_name'), (2, 'Vendor', 'board_vendor'),
                              (2, 'Firmware', 'bios_version')]:
        add(index, key, read(dmi / field))
    for line in read('/proc/cpuinfo').splitlines():
        key, _, value = line.partition(':')
        if key.strip() in ('model name', 'Hardware'):
            add(3, 'CPU', value)
            break
    if os.cpu_count():
        add(3, 'Logical CPUs', os.cpu_count())
    for line in read('/proc/meminfo').splitlines():
        if line.startswith('MemTotal:'):
            add(4, 'OS-visible memory', f'{int(line.split()[1])/1048576:.2f} GiB')

    try:
        pci = subprocess.run(['lspci', '-D'], capture_output=True, text=True, errors='replace',
                             timeout=5, env=dict(os.environ, LC_ALL='C')).stdout.splitlines()
    except (OSError, subprocess.TimeoutExpired):
        pci = []
    amd = {}
    for line in read('/usr/share/libdrm/amdgpu.ids').splitlines():
        fields = line.split(',', 2)
        if len(fields) == 3 and not line.startswith('#'):
            amd[tuple(x.strip().lower().lstrip('0') for x in fields[:2])] = fields[2].strip()
    for dev in sorted(Path('/sys/bus/pci/devices').glob('*')):
        group = read(dev / 'class')[:4]
        if group not in ('0x03', '0x02'):
            continue
        model = next((s.partition(': ')[2] for s in pci if s.startswith(dev.name+' ')), '')
        vendor, chip, rev = [read(dev / field)[2:] for field in ('vendor','device','revision')]
        if group == '0x03' and vendor == '1002':
            model = amd.get((chip.lstrip('0'), rev.lstrip('0')), model)
        add(5 if group == '0x03' else 7, 'Graphics' if group == '0x03' else 'PCI network',
            model or f'PCI {vendor}:{chip}')
        size = read(dev / 'mem_info_vram_total')
        if group == '0x03' and size.isdigit():
            add(5, 'Reported VRAM', f'{int(size)/2**30:.2f} GiB')
    for disk in sorted(Path('/sys/block').glob('*')):
        if not (disk / 'device').exists() or read(disk / 'removable') != '0':
            continue
        size = read(disk / 'size')
        if size.isdigit() and int(size):
            add(6, f'{int(size)/2**21:.1f} GiB', read(disk / 'device/model') or 'Block device')
    for output in sorted(Path('/sys/class/drm').glob('card*-*')):
        if read(output / 'status') != 'connected':
            continue
        try:
            edid = (output / 'edid').read_bytes()
        except OSError:
            edid = b''
        name = next((edid[i+5:i+18].decode('ascii','ignore').strip() for i in range(54,126,18)
                     if edid[i:i+5] == bytes.fromhex('000000fc00')), '')
        add(10, 'Display', name or 'Connected display')
        add(10, 'First advertised mode', read(output / 'modes').partition('\n')[0])
    return parts


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--no-open', action='store_true')
    args = parser.parse_args()
    os.umask(0o077)
    cache = Path.home() / '.cache/neongrid'
    cache.mkdir(parents=True, exist_ok=True)
    target = cache / 'hardware.html'
    template = Path(__file__).with_suffix('.html').read_text()
    payload = json.dumps(inventory()).replace('<', r'\u003c')
    with tempfile.NamedTemporaryFile('w', dir=cache, delete=False) as out:
        out.write(template.replace('/*LOCAL_DATA*/null', payload))
    os.replace(out.name, target)
    if args.no_open:
        print(target)
    else:
        subprocess.run(['xdg-open', target], check=True)


if __name__ == '__main__':
    main()
