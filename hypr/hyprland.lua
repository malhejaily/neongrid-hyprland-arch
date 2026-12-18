-- ╔══════════════════════════════════════════════════════════════╗
-- ║  NEON//GRID — Hyprland config (Lua, Hyprland >= 0.56)        ║
-- ║  Shared by Arch + FreeBSD; OS parts: ~/.config/neongrid/os.  ║
-- ║  Host-specific bits live in                                  ║
-- ║  ~/.config/hypr/session.env (read by hyprland-session).      ║
-- ╚══════════════════════════════════════════════════════════════╝

local HOME    = os.getenv("HOME") or ""
local SCRIPTS = HOME .. "/.config/hypr/scripts"

-- Palette (keep in sync with waybar/wofi/swaync/foot)
local C = {
    cyan    = "rgba(00e5ffee)",
    magenta = "rgba(ff2bd6ee)",
    violet  = "rgba(8a5cffee)",
    dim     = "rgba(1a2a3a99)",
    shadow  = 0xcc00e5ff,
}

local palette = io.open((os.getenv("XDG_STATE_HOME") or HOME .. "/.local/state") .. "/neongrid/accent")
if palette then
    local value = palette:read("*l")
    palette:close()
    if value and #value == 6 and value:match("^%x+$") then
        C.cyan = "rgba(" .. value .. "ee)"
        C.shadow = tonumber("aa" .. value, 16)
    end
end

------------------
---- MONITORS ----
------------------
hl.monitor({ output = "", mode = "preferred", position = "auto", scale = "auto" })

---------------------
---- MY PROGRAMS ----
---------------------
local terminal = SCRIPTS .. "/styled.sh foot"
local menu     = SCRIPTS .. "/styled.sh wofi --show drun"
local files    = terminal .. " -T yazi -e yazi"

-------------------
---- AUTOSTART ----
-------------------
hl.on("hyprland.start", function()
    hl.exec_cmd(SCRIPTS .. "/autostart.sh")
end)

-------------------------------
---- ENVIRONMENT VARIABLES ----
-------------------------------
hl.env("XCURSOR_THEME", "Bibata-Modern-Ice")
hl.env("XCURSOR_SIZE", "24")
hl.env("HYPRCURSOR_SIZE", "24")
hl.env("GTK_THEME", "Adwaita:dark")
hl.env("QT_QPA_PLATFORM", "wayland;xcb")
hl.env("MOZ_ENABLE_WAYLAND", "1")
-- Steam client UI is X11; with xwayland.force_zero_scaling it needs its own scale.
-- Set it per machine in ~/.config/hypr/session.env: export STEAM_FORCE_DESKTOPUI_SCALING=1.5
hl.env("XDG_CURRENT_DESKTOP", "Hyprland")
hl.env("XDG_SESSION_DESKTOP", "Hyprland")

-----------------------
---- LOOK AND FEEL ----
-----------------------
hl.config({
    general = {
        snap = { enabled = true, window_gap = 12, monitor_gap = 16, respect_gaps = true },
        gaps_in     = 6,
        gaps_out    = 14,
        border_size = 2,
        col = {
            active_border   = { colors = { C.cyan, C.violet, C.magenta }, angle = 45 },
            inactive_border = C.dim,
        },
        resize_on_border = true,
        allow_tearing    = false,
        layout           = "dwindle",
    },

    decoration = {
        rounding       = 14,
        rounding_power = 2,
        active_opacity   = 1.0,
        inactive_opacity = 0.92,
        dim_inactive     = true,
        dim_strength     = 0.08,

        shadow = {
            enabled      = true,
            range        = 22,
            render_power = 3,
            color        = C.shadow,
        },

        blur = {
            enabled   = true,
            size      = 8,
            passes    = 3,
            noise     = 0.012,
            contrast  = 1.1,
            vibrancy  = 0.25,
            popups    = true,
        },
    },

    animations = { enabled = true },
})

-- Curves
hl.curve("easeOutQuint", { type = "bezier", points = { {0.23, 1},    {0.32, 1} } })
hl.curve("linear",       { type = "bezier", points = { {0, 0},       {1, 1}    } })
hl.curve("almostLinear", { type = "bezier", points = { {0.5, 0.5},   {0.75, 1} } })
hl.curve("quick",        { type = "bezier", points = { {0.15, 0},    {0.1, 1}  } })
hl.curve("overshot",     { type = "bezier", points = { {0.05, 0.9},  {0.1, 1.08} } })
hl.curve("easy",         { type = "spring", mass = 1, stiffness = 238.1191, dampening = 24.21279333 })

-- Animations: snappy pop-in windows, slide workspaces, rotating neon border
hl.animation({ leaf = "global",        enabled = true, speed = 10,   bezier = "default" })
hl.animation({ leaf = "border",        enabled = true, speed = 5.39, bezier = "easeOutQuint" })
hl.animation({ leaf = "borderangle",   enabled = true, speed = 60,   bezier = "linear",       style = "loop" })
hl.animation({ leaf = "windows",       enabled = true, speed = 4.79, spring = "easy" })
hl.animation({ leaf = "windowsIn",     enabled = true, speed = 4.1,  spring = "easy",         style = "popin 91%" })
hl.animation({ leaf = "windowsOut",    enabled = true, speed = 1.49, bezier = "linear",       style = "popin 91%" })
hl.animation({ leaf = "fadeIn",        enabled = true, speed = 1.73, bezier = "almostLinear" })
hl.animation({ leaf = "fadeOut",       enabled = true, speed = 1.46, bezier = "almostLinear" })
hl.animation({ leaf = "fade",          enabled = true, speed = 3.03, bezier = "quick" })
hl.animation({ leaf = "layers",        enabled = true, speed = 3.81, bezier = "easeOutQuint" })
hl.animation({ leaf = "layersIn",      enabled = true, speed = 4,    bezier = "easeOutQuint", style = "slide" })
hl.animation({ leaf = "layersOut",     enabled = true, speed = 1.5,  bezier = "linear",       style = "fade" })
hl.animation({ leaf = "workspaces",    enabled = true, speed = 2.3,  bezier = "easeOutQuint",     style = "slide" })
hl.animation({ leaf = "specialWorkspace", enabled = true, speed = 3, bezier = "overshot",     style = "slidevert" })

hl.config({
    dwindle = { preserve_split = true },
    master  = { new_status = "master" },
    misc = {
        force_default_wallpaper = 0,
        disable_hyprland_logo   = true,
        disable_splash_rendering = true,
        vrr = 2,                       -- adaptive sync for fullscreen apps only
    },
    -- On a scaled (e.g. 4K @ 1.5) monitor, let X11 apps (Steam/Proton games,
    -- VLC) render at native resolution instead of being upscaled & blurry.
    -- Their UI size comes from Xft.dpi (autostart.sh) / per-app scaling instead.
    xwayland = { force_zero_scaling = true },
})

---------------
---- INPUT ----
---------------
hl.config({
    input = {
        kb_layout    = "us",
        kb_options   = "",
        numlock_by_default = true,
        follow_mouse = 1,
        sensitivity  = 0,
        touchpad     = { natural_scroll = false },
    },
})

---------------------
---- LAYER RULES ----  (glass blur behind bar, launcher, notifications)
---------------------
for _, ns in ipairs({ "waybar", "wofi", "swaync-control-center", "swaync-notification-window", "logout_dialog" }) do
    hl.layer_rule({
        name         = "glass-" .. ns,
        match        = { namespace = "^" .. ns .. "$" },
        blur         = true,
        ignore_alpha = 0.2,
    })
end

----------------------
---- WINDOW RULES ----
----------------------
hl.window_rule({
    name  = "suppress-maximize-events",
    match = { class = ".*" },
    suppress_event = "maximize",
})

hl.window_rule({
    name  = "fix-xwayland-drags",
    match = { class = "^$", title = "^$", xwayland = true, float = true, fullscreen = false, pin = false },
    no_focus = true,
})

-- Fullscreen video/games: no idle lock, no dimming/transparency
hl.window_rule({
    name  = "fullscreen-media",
    match = { fullscreen = true },
    idle_inhibit = "fullscreen",
    opaque       = true,
    no_dim       = true,
})

-- Steam games (Proton/native): always fullscreen-capable, never dimmed
hl.window_rule({
    name  = "steam-games",
    match = { class = "^(steam_app_.*|gamescope)$" },
    idle_inhibit = "focus",
    opaque       = true,
    no_dim       = true,
})

-- Small floating utility windows
for _, cls in ipairs({ "pavucontrol", "org.pulseaudio.pavucontrol", "nwg-look", "imv", "swappy", "hyprland-run", "neongrid-updates", "neongrid-arrange", "neongrid-tour", "neongrid-panel", "neongrid-settings" }) do
    hl.window_rule({
        name  = "float-" .. cls,
        match = { class = "^" .. cls .. "$" },
        float = true,
    })
end

---------------------
---- KEYBINDINGS ----  (see ~/.config/hypr/keybinds.txt, or SUPER + /)
---------------------
local M = "SUPER"

-- Apps
hl.bind(M .. " + Return",      hl.dsp.exec_cmd(terminal))
hl.bind(M .. " + Space",       hl.dsp.exec_cmd(menu))
hl.bind(M .. " + E",           hl.dsp.exec_cmd(files))
hl.bind(M .. " + B",           hl.dsp.exec_cmd(terminal .. " -T btop -e btop"))
hl.bind(M .. " + M",           hl.dsp.exec_cmd(terminal .. " -T cmus -e cmus"))
hl.bind(M .. " + A",           hl.dsp.exec_cmd(terminal .. " -T mixer -e " .. HOME .. "/.config/neongrid/os/bin/mixer"))
hl.bind(M .. " + C",           hl.dsp.exec_cmd(terminal .. " -T calcurse -e calcurse"))
hl.bind(M .. " + R",           hl.dsp.exec_cmd(terminal .. " -T newsboat -e newsboat"))
hl.bind(M .. " + N",           hl.dsp.exec_cmd("swaync-client -t -sw"))
hl.bind(M .. " + V",           hl.dsp.exec_cmd(SCRIPTS .. "/clipboard.sh"))
hl.bind(M .. " + slash",       hl.dsp.exec_cmd(SCRIPTS .. "/keybinds.sh"))
hl.bind(M .. " + F1",          hl.dsp.exec_cmd("python3 -I " .. SCRIPTS .. "/tour.py"))   -- welcome tour
hl.bind(M .. " + I",           hl.dsp.exec_cmd("python3 -I ~/.config/hypr/scripts/grid.py wifi"))
hl.bind(M .. " + W",           hl.dsp.exec_cmd(SCRIPTS .. "/wallpaper.sh"))
hl.bind(M .. " + SHIFT + W",   hl.dsp.exec_cmd(SCRIPTS .. "/wallpaper.sh random"))

-- Session
hl.bind(M .. " + L",           hl.dsp.exec_cmd("pidof hyprlock || hyprlock"))
hl.bind(M .. " + Escape",      hl.dsp.exec_cmd("wlogout -b 4 -p layer-shell"))
hl.bind(M .. " + SHIFT + R",   hl.dsp.exec_cmd("hyprctl reload; " .. HOME .. "/.config/waybar/scripts/bar.sh apply"))
hl.bind(M .. " + SHIFT + E",   hl.dsp.exec_cmd("python3 -I ~/.config/hypr/scripts/grid.py logout"))

-- Window management
hl.bind(M .. " + Q",           hl.dsp.window.close())
hl.bind(M .. " + F",           hl.dsp.window.fullscreen())
hl.bind(M .. " + T",           hl.dsp.window.float({ action = "toggle" }))
hl.bind(M .. " + P",           hl.dsp.window.pseudo())
hl.bind(M .. " + J",           hl.dsp.layout("togglesplit"))

for _, d in ipairs({ "left", "right", "up", "down" }) do
    hl.bind(M .. " + " .. d,             hl.dsp.focus({ direction = d }))
    hl.bind(M .. " + SHIFT + " .. d,     hl.dsp.window.swap({ direction = d }))
end

-- Workspaces
-- Names given with SUPER + F2 (scripts/workspace-name.sh) are saved outside the repo, one
-- "number|name" per line; a rule makes Hyprland use the name whenever it creates that workspace.
do
    local f = io.open((os.getenv("XDG_STATE_HOME") or (HOME .. "/.local/state")) .. "/neongrid/workspace-names")
    if f then
        for line in f:lines() do
            local id, name = line:match("^(%d+)|(.+)$")
            if id then hl.workspace_rule({ workspace = id, default_name = name }) end
        end
        f:close()
    end
end
hl.bind(M .. " + F2",          hl.dsp.exec_cmd(SCRIPTS .. "/workspace-name.sh"))   -- name this workspace
for i = 1, 10 do
    local key = i % 10
    hl.bind(M .. " + " .. key,           hl.dsp.focus({ workspace = i }))
    hl.bind(M .. " + SHIFT + " .. key,   hl.dsp.window.move({ workspace = i }))
end
-- Switching away from fullscreen apps/games
hl.bind("ALT + Tab",           function()           -- cycle windows on this workspace
    hl.dispatch(hl.dsp.window.cycle_next())
    hl.dispatch(hl.dsp.window.bring_to_top())
end)
hl.bind(M .. " + Tab",         hl.dsp.focus({ workspace = "previous" }))  -- jump back & forth
hl.bind(M .. " + S",           hl.dsp.workspace.toggle_special("scratch"))
hl.bind(M .. " + SHIFT + S",   hl.dsp.window.move({ workspace = "special:scratch" }))
hl.bind(M .. " + mouse_down",  hl.dsp.focus({ workspace = "e+1" }))
hl.bind(M .. " + mouse_up",    hl.dsp.focus({ workspace = "e-1" }))
hl.bind(M .. " + mouse:272",   hl.dsp.window.drag(),   { mouse = true })
hl.bind(M .. " + mouse:273",   hl.dsp.window.resize(), { mouse = true })

-- Screenshots
hl.bind("Print",               hl.dsp.exec_cmd(SCRIPTS .. "/screenshot.sh area"))
hl.bind("SHIFT + Print",       hl.dsp.exec_cmd(SCRIPTS .. "/screenshot.sh full"))
hl.bind("CTRL + Print",        hl.dsp.exec_cmd(SCRIPTS .. "/record.sh toggle"))   -- record menu / stop recording

-- Media / volume (pamixer works on PulseAudio and PipeWire-Pulse)
hl.bind("XF86AudioRaiseVolume", hl.dsp.exec_cmd("python3 -I " .. SCRIPTS .. "/surface.py raise"),            { locked = true, repeating = true })
hl.bind("XF86AudioLowerVolume", hl.dsp.exec_cmd("python3 -I " .. SCRIPTS .. "/surface.py lower"),            { locked = true, repeating = true })
hl.bind("XF86AudioMute",        hl.dsp.exec_cmd("python3 -I " .. SCRIPTS .. "/surface.py mute"),              { locked = true })
hl.bind("XF86AudioNext",        hl.dsp.exec_cmd("python3 -I " .. SCRIPTS .. "/surface.py next"),   { locked = true })
hl.bind("XF86AudioPrev",        hl.dsp.exec_cmd("python3 -I " .. SCRIPTS .. "/surface.py previous"), { locked = true })
hl.bind("XF86AudioPlay",        hl.dsp.exec_cmd("python3 -I " .. SCRIPTS .. "/surface.py play"), { locked = true })
hl.bind("XF86AudioPause",       hl.dsp.exec_cmd("python3 -I " .. SCRIPTS .. "/surface.py pause"), { locked = true })

-- NEON//GRID control center and session tools
hl.bind(M .. " + X", hl.dsp.exec_cmd("python3 -I ~/.config/hypr/scripts/settings.py center"))
hl.bind(M .. " + D", hl.dsp.exec_cmd("python3 -I ~/.config/hypr/scripts/grid.py overview"))
hl.bind(M .. " + G", hl.dsp.exec_cmd("python3 -I ~/.config/hypr/scripts/grid.py game"))
hl.bind(M .. " + Z", hl.dsp.exec_cmd("python3 -I ~/.config/hypr/scripts/grid.py zoom"))
hl.bind(M .. " + F3", hl.dsp.exec_cmd("python3 -I ~/.config/hypr/scripts/grid.py focus"))
hl.bind(M .. " + F4", hl.dsp.exec_cmd("python3 -I ~/.config/hypr/scripts/grid.py present"))
hl.bind(M .. " + F5", hl.dsp.exec_cmd("python3 -I ~/.config/hypr/scripts/grid.py palette"))
hl.bind(M .. " + F6", hl.dsp.exec_cmd("python3 -I ~/.config/hypr/scripts/grid.py hardware"))
hl.bind(M .. " + F7", hl.dsp.exec_cmd("python3 -I ~/.config/hypr/scripts/grid.py audio"))
hl.bind(M .. " + F8", hl.dsp.exec_cmd("python3 -I ~/.config/hypr/scripts/grid.py notes"))
hl.bind(M .. " + SHIFT + V", hl.dsp.exec_cmd("python3 -I ~/.config/hypr/scripts/grid.py private"))
hl.bind(M .. " + CTRL + V", hl.dsp.exec_cmd("python3 -I ~/.config/hypr/scripts/grid.py wipe"))
hl.bind(M .. " + SHIFT + P", hl.dsp.window.pin())
hl.bind(M .. " + CTRL + Space", hl.dsp.exec_cmd("hyprctl switchxkblayout all next"))
hl.on("config.reloaded", function()
    hl.exec_cmd("python3 -I " .. SCRIPTS .. "/grid.py reload")
end)
hl.bind(M .. " + F9", hl.dsp.exec_cmd("python3 -I " .. SCRIPTS .. "/grid.py night"))
hl.bind(M .. " + F10", hl.dsp.exec_cmd("python3 -I " .. SCRIPTS .. "/grid.py ambient"))
hl.bind(M .. " + F11", hl.dsp.exec_cmd("python3 -I " .. SCRIPTS .. "/grid.py sessions"))
hl.bind(M .. " + F12", hl.dsp.exec_cmd("python3 -I " .. SCRIPTS .. "/settings.py"))
hl.bind(M .. " + SHIFT + G", hl.dsp.exec_cmd("python3 -I " .. SCRIPTS .. "/settings.py performance"))
hl.bind(M .. " + SHIFT + Space", hl.dsp.exec_cmd("python3 -I " .. SCRIPTS .. "/settings.py find"))
hl.bind(M .. " + CTRL + S", hl.dsp.exec_cmd("python3 -I " .. SCRIPTS .. "/settings.py security"))
hl.bind(M .. " + SHIFT + F5", hl.dsp.exec_cmd("python3 -I " .. SCRIPTS .. "/settings.py style"))
hl.bind(M .. " + CTRL + G", hl.dsp.exec_cmd("python3 -I " .. SCRIPTS .. "/settings.py games"))
hl.bind(M .. " + ALT + V", hl.dsp.exec_cmd("python3 -I " .. SCRIPTS .. "/settings.py clipboard"))
hl.bind(M .. " + CTRL + W", hl.dsp.exec_cmd("python3 -I " .. SCRIPTS .. "/settings.py gallery"))

-- NEON//GRID floating window zones and session status
hl.bind(M .. " + Y", hl.dsp.exec_cmd("python3 -I " .. SCRIPTS .. "/surface.py snap"))
hl.bind(M .. " + grave", hl.dsp.exec_cmd("python3 -I " .. SCRIPTS .. "/surface.py switch"))
hl.bind(M .. " + CTRL + R", hl.dsp.exec_cmd("python3 -I " .. SCRIPTS .. "/settings.py recorder"))
hl.bind(M .. " + SHIFT + I", hl.dsp.exec_cmd("python3 -I " .. SCRIPTS .. "/surface.py toggle"))
hl.bind(M .. " + CTRL + M", hl.dsp.exec_cmd("python3 -I " .. SCRIPTS .. "/surface.py mic"))
hl.bind(M .. " + CTRL + left", hl.dsp.exec_cmd("python3 -I " .. SCRIPTS .. "/surface.py snap left"))
hl.bind(M .. " + CTRL + right", hl.dsp.exec_cmd("python3 -I " .. SCRIPTS .. "/surface.py snap right"))
hl.bind(M .. " + CTRL + up", hl.dsp.exec_cmd("python3 -I " .. SCRIPTS .. "/surface.py snap up"))
hl.bind(M .. " + CTRL + down", hl.dsp.exec_cmd("python3 -I " .. SCRIPTS .. "/surface.py snap down"))
hl.bind("XF86AudioMicMute", hl.dsp.exec_cmd("python3 -I " .. SCRIPTS .. "/surface.py mic"))
hl.bind("XF86MonBrightnessUp", hl.dsp.exec_cmd("python3 -I " .. SCRIPTS .. "/surface.py lighter"))
hl.bind("XF86MonBrightnessDown", hl.dsp.exec_cmd("python3 -I " .. SCRIPTS .. "/surface.py darker"))
