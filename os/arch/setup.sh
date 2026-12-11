#!/bin/sh
# NEON//GRID — Arch system setup (run once as root: sudo sh os/arch/setup.sh)
# ly login screen (offers to disable another login manager), NetworkManager, Bluetooth.
set -e
ask() { printf "%s [Y/n] " "$1"; read -r a </dev/tty || a=n; case "$a" in [nN]*) return 1 ;; esac; }

OTHER=$(systemctl is-enabled display-manager.service >/dev/null 2>&1 &&
        basename "$(readlink -f /etc/systemd/system/display-manager.service)" || true)
if [ -n "$OTHER" ] && [ "$OTHER" != "ly.service" ]; then
  ask "Another login manager ($OTHER) is enabled. Disable it so ly is used?" && systemctl disable "$OTHER"
fi
if systemctl list-unit-files 'ly@.service' >/dev/null 2>&1; then
  systemctl disable getty@tty2.service 2>/dev/null || true
  systemctl enable ly@tty2.service
else
  systemctl enable ly.service
fi
for s in NetworkManager bluetooth; do
  systemctl list-unit-files "$s.service" >/dev/null 2>&1 && systemctl enable "$s.service"
done
# USB guard icon: let the user who ran sudo list devices (read-only; trusting a device still asks
# for a password). Only when usbguard is installed — the package is optional.
if command -v usbguard >/dev/null 2>&1 && [ -n "$SUDO_USER" ] && [ "$SUDO_USER" != root ]; then
  usbguard add-user "$SUDO_USER" --devices list,listen &&
    { systemctl is-active --quiet usbguard.service && systemctl restart usbguard.service || true; }
fi
# Sleep is left ON here (it's only disabled on FreeBSD, where amdgpu can't resume).
exit 0
