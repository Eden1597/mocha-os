#!/usr/bin/env python3
"""Porta il colore d'accento Mocha OS nelle app che non leggono quello di Plasma.
Uso: apps-accent.py "#rrggbb"

- Konsole: cursore e testo "intenso" (grassetto) color accento nello schema Mocha.
- Telegram: tema Catppuccin Mocha (MIT) con l'accento, in telegram/MochaGlass.tdesktop-theme.
- Firefox: userChrome/userContent Catppuccin Mocha con l'accento (barra, schede, campo
  indirizzo, selezioni). Firefox legge questi file all'avvio: il nuovo accento si vede
  alla prossima apertura.
"""
import configparser, json, os, re, subprocess, sys
sys.path.append(os.path.abspath(__file__ + "/../../mochaglass-lingue"))
from lingua import trad  # noqa: E402

HOME = os.path.expanduser("~")
MARK = "/* mochaglass: generato automaticamente da apps-accent.py, non modificare a mano */"

MOCHA = {
    "crust": "#11111b", "mantle": "#181825", "base": "#1e1e2e",
    "surface0": "#313244", "surface1": "#45475a", "surface2": "#585b70",
    "overlay0": "#6c7086", "subtext0": "#a6adc8", "text": "#cdd6f4", "red": "#f38ba8",
}


def rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def set_ini(path, section, key, value):
    """Modifica una chiave lasciando il resto del file com'è (configparser riscriverebbe tutto)."""
    try:
        lines = open(path).read().split("\n")
    except FileNotFoundError:
        lines = []
    out, in_sec, done = [], False, False
    for ln in lines:
        if ln.startswith("["):
            if in_sec and not done:
                blanks = 0
                while out and out[-1] == "":
                    out.pop(); blanks += 1
                out.append("%s=%s" % (key, value)); done = True
                out += [""] * blanks
            in_sec = ln.strip() == "[%s]" % section
        elif in_sec and ln.split("=", 1)[0] == key:
            if not done:
                out.append("%s=%s" % (key, value)); done = True
            continue
        out.append(ln)
    if not done:
        if not in_sec:
            while out and out[-1] == "":
                out.pop()
            out += ["", "[%s]" % section]
        out.append("%s=%s" % (key, value))
    text = "\n".join(out).rstrip("\n") + "\n"
    with open(path + ".tmp", "w") as fh:
        fh.write(text)
    os.replace(path + ".tmp", path)


def konsole(acc):
    d = os.path.join(HOME, ".local/share/konsole")
    prof, scheme = os.path.join(d, "Mocha.profile"), os.path.join(d, "Mocha.colorscheme")
    if not os.path.exists(prof) or not os.path.exists(scheme):
        return
    c = "%d,%d,%d" % rgb(acc)
    set_ini(prof, "Cursor Options", "UseCustomCursorColor", "true")
    set_ini(prof, "Cursor Options", "CustomCursorColor", c)
    set_ini(prof, "Cursor Options", "CustomCursorTextColor", "30,30,46")
    set_ini(scheme, "ForegroundIntense", "Color", c)


GHOSTTY_CONF = os.path.join(HOME, ".config/ghostty/config")
GHOSTTY_PALETTE = ["45475a", "f38ba8", "a6e3a1", "f9e2af", "89b4fa", "f5c2e7", "94e2d5", "bac2de",
                   "585b70", "f38ba8", "a6e3a1", "f9e2af", "89b4fa", "f5c2e7", "94e2d5", "cdd6f4"]


def ghostty_conf(acc):
    """Ghostty con lo stesso aspetto del vecchio profilo Konsole: vetro sfocato, Catppuccin, accento."""
    a = acc.lstrip("#")
    lines = ["# Generato da Mocha OS (apps-accent.py): si riscrive quando cambia l'accento.",
             "# Le tue aggiunte vanno in ~/.config/ghostty/personale (incluso in fondo).",
             "font-family = JetBrains Mono", "font-size = 11", "adjust-cell-height = 10%",
             "background = 1e1e2e", "foreground = cdd6f4",
             "background-opacity = 0.72", "background-blur = true",
             "cursor-color = " + a, "cursor-text = 1e1e2e", "cursor-style = bar",
             "selection-background = " + a, "selection-foreground = 1e1e2e",
             "window-padding-x = 12", "window-padding-y = 10", "window-padding-balance = true",
             "window-decoration = server", "window-theme = ghostty",
             "gtk-tabs-location = bottom", "unfocused-split-opacity = 0.85",
             "copy-on-select = clipboard", "confirm-close-surface = false",
             "shell-integration-features = no-cursor"]
    lines += ["palette = %d=#%s" % (i, c) for i, c in enumerate(GHOSTTY_PALETTE)]
    lines.append("config-file = ?personale")
    return "\n".join(lines) + "\n"


def ghostty(acc, path=GHOSTTY_CONF):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    _write_if_changed(path, ghostty_conf(acc))


KITTY_CONF = os.path.join(HOME, ".config/kitty/kitty.conf")


def kitty_conf(acc):
    """Kitty (terminale di Fedora): vetro sfocato, Catppuccin, accento e cursore animato."""
    a = "#" + acc.lstrip("#")
    lines = ["# Generato da Mocha OS (apps-accent.py): si riscrive quando cambia l'accento.",
             "# Le tue aggiunte vanno in ~/.config/kitty/personale.conf (incluso in fondo).",
             "font_family JetBrains Mono", "font_size 11", "modify_font cell_height 110%",
             "background #181825", "foreground #cdd6f4",   # come la barra delle app: insieme sono un vetro solo
             "background_opacity 0.74", "background_blur 40",
             "cursor " + a, "cursor_text_color #1e1e2e", "cursor_shape beam", "cursor_beam_thickness 2",
             # animazioni: il cursore scivola quando scrivi, cancelli o vai a capo, e lampeggia sfumando
             "cursor_trail 1", "cursor_trail_decay 0.08 0.32", "cursor_trail_start_threshold 0",
             "cursor_blink_interval 0.6 ease-in-out", "cursor_stop_blinking_after 20",
             "selection_background " + a, "selection_foreground #1e1e2e",
             "url_color " + a, "active_border_color " + a, "inactive_border_color #45475a",
             "window_padding_width 10 12", "placement_strategy center",
             "hide_window_decorations no", "confirm_os_window_close 0",
             "tab_bar_edge bottom", "tab_bar_style powerline", "tab_powerline_style round",
             "active_tab_background " + a, "active_tab_foreground #1e1e2e",
             "inactive_tab_background #313244", "inactive_tab_foreground #a6adc8", "tab_bar_background #181825",
             "copy_on_select clipboard", "enable_audio_bell no", "visual_bell_duration 0.15",
             "visual_bell_color " + a, "scrollback_lines 10000", "update_check_interval 0",
             "linux_display_server auto"]
    lines += ["color%d #%s" % (i, c) for i, c in enumerate(GHOSTTY_PALETTE)]
    lines.append("globinclude personale*.conf")
    return "\n".join(lines) + "\n"


def kitty(acc, path=KITTY_CONF):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    _write_if_changed(path, kitty_conf(acc))
    # le finestre gia' aperte prendono subito i nuovi colori
    subprocess.run("pgrep -x kitty >/dev/null && pkill -USR1 -x kitty", shell=True)


USERCHROME = """%(mark)s
/* Catppuccin Mocha + accento degli sfondi (%(acc)s) */
:root, :root:-moz-lwtheme {
  --mg-accent: %(acc)s;
  --mg-accent-soft: color-mix(in srgb, %(acc)s 26%%, transparent);
  --mg-accent-line: color-mix(in srgb, %(acc)s 60%%, transparent);

  --color-accent-primary: %(acc)s !important;
  --color-accent-primary-hover: color-mix(in srgb, %(acc)s 85%%, white) !important;
  --color-accent-primary-active: color-mix(in srgb, %(acc)s 70%%, white) !important;
  --focus-outline-color: %(acc)s !important;
  --button-primary-bgcolor: %(acc)s !important;
  --button-primary-color: %(crust)s !important;

  --lwt-accent-color: %(crust)s !important;
  --lwt-text-color: %(text)s !important;
  --toolbar-bgcolor: %(mantle)s !important;
  --toolbar-color: %(text)s !important;
  --toolbarbutton-icon-fill-attention: %(acc)s !important;
  --toolbarbutton-hover-background: color-mix(in srgb, %(text)s 10%%, transparent) !important;
  --toolbarbutton-active-background: var(--mg-accent-soft) !important;
  --toolbar-field-background-color: %(surface0)s !important;
  --toolbar-field-color: %(text)s !important;
  --toolbar-field-focus-background-color: %(base)s !important;
  --toolbar-field-focus-color: %(text)s !important;
  --toolbar-field-focus-border-color: %(acc)s !important;
  --toolbar-field-border-color: transparent !important;
  --urlbar-box-bgcolor: %(base)s !important;
  --urlbarView-highlight-background: var(--mg-accent-soft) !important;
  --urlbarView-highlight-color: %(text)s !important;
  --urlbarView-separator-color: %(surface0)s !important;

  --tab-selected-bgcolor: %(surface0)s !important;
  --tab-selected-textcolor: %(text)s !important;
  --tab-loading-fill: %(acc)s !important;
  --tab-attention-icon-color: %(acc)s !important;
  --tabs-navbar-separator-color: transparent !important;

  --arrowpanel-background: %(base)s !important;
  --arrowpanel-color: %(text)s !important;
  --arrowpanel-border-color: %(surface0)s !important;
  --panel-separator-color: %(surface0)s !important;
  --sidebar-background-color: %(mantle)s !important;
  --sidebar-text-color: %(text)s !important;
  --chrome-content-separator-color: %(crust)s !important;
}

/* barra delle schede e titolo: il colore più scuro, come i pannelli di Plasma */
#navigator-toolbox, #TabsToolbar, #titlebar { background-color: %(crust)s !important; }
#nav-bar, #PersonalToolbar { background-color: %(mantle)s !important; }

/* scheda attiva: pillola chiara con filo color accento */
.tab-background[selected] {
  background: %(surface0)s !important;
  box-shadow: inset 0 0 0 1px var(--mg-accent-line) !important;
}
.tab-background:not([selected]):hover { background: color-mix(in srgb, %(text)s 7%%, transparent) !important; }
.tab-content[selected] .tab-icon-image { filter: drop-shadow(0 0 3px var(--mg-accent-soft)); }

/* campo indirizzo arrotondato come i campi di Plasma */
#urlbar-background { border-radius: 14px !important; }
#urlbar[focused] > #urlbar-background { outline: 2px solid %(acc)s !important; outline-offset: -1px !important; }

/* selezione di testo nell'interfaccia */
::selection { background-color: var(--mg-accent-soft) !important; color: %(text)s !important; }
"""

USERCONTENT = """%(mark)s
/* nuova scheda / pagina iniziale nello stile Mocha */
@-moz-document url("about:newtab"), url("about:home"), url("about:blank"), url("about:privatebrowsing") {
  :root {
    --newtab-background-color: %(base)s !important;
    --newtab-background-color-secondary: %(surface0)s !important;
    --newtab-text-primary-color: %(text)s !important;
    --newtab-primary-action-background: %(acc)s !important;
    --in-content-page-background: %(base)s !important;
  }
  body { background-color: %(base)s !important; }
}
@-moz-document url-prefix("about:") {
  :root {
    --color-accent-primary: %(acc)s !important;
    --in-content-primary-button-background: %(acc)s !important;
    --in-content-primary-button-text-color: %(crust)s !important;
    --focus-outline-color: %(acc)s !important;
  }
}
"""


# ---- vetro: il tuo sfondo sfocato (backdrop.jpg) dietro barre, menu e nuova scheda.
# Firefox su Wayland non chiede la sfocatura a KWin: la "dipingiamo" con lo sfondo gia' sfocato.
GLASS_CHROME = """
/* vetro Mocha OS: sfondo sfocato + velo scuro, come i pannelli di Plasma */
#navigator-toolbox {
  background: linear-gradient(rgba(17,17,27,.58), rgba(17,17,27,.74)), url("mg-backdrop.jpg") center top / cover !important;
  border-bottom: 1px solid rgba(255,255,255,.07) !important;
}
#navigator-toolbox #TabsToolbar, #navigator-toolbox #titlebar,
#navigator-toolbox #nav-bar, #navigator-toolbox #PersonalToolbar { background: transparent !important; }
#nav-bar { box-shadow: none !important; border-top: none !important; }
/* schede come pillole di vetro */
.tab-background { border-radius: 10px !important; }
.tab-background[selected] {
  background: rgba(255,255,255,.10) !important;
  box-shadow: inset 0 0 0 1px rgba(255,255,255,.10), inset 0 -2px 0 %(acc)s !important;
}
.tab-background:not([selected]):hover { background: rgba(255,255,255,.06) !important; }
/* campo indirizzo di vetro */
#urlbar-background { background: rgba(17,17,27,.45) !important; border: 1px solid rgba(255,255,255,.08) !important; }
#urlbar[focused] > #urlbar-background, #urlbar[open] > #urlbar-background { background: rgba(30,30,46,.92) !important; }
/* menu e pannelli: vetro scuro con bordo sottile */
menupopup, panel {
  --panel-background: rgba(30,30,46,.96) !important;
  --panel-border-color: rgba(255,255,255,.08) !important;
  --panel-border-radius: 12px !important;
}
#sidebar-box, #sidebar-main { background: rgba(24,24,37,.88) !important; }
"""

GLASS_CONTENT = """
/* nuova scheda di vetro: lo sfondo sfocato del desktop, ricerca e scorciatoie su vetro */
@-moz-document url("about:newtab"), url("about:home"), url("about:privatebrowsing") {
  body {
    background: linear-gradient(rgba(17,17,27,.35), rgba(17,17,27,.6)), url("mg-backdrop.jpg") center / cover fixed !important;
  }
  .search-wrapper .search-handoff-button, .search-wrapper input,
  .top-site-outer .tile, .card-outer, .ds-card {
    background-color: rgba(30,30,46,.55) !important;
    border: 1px solid rgba(255,255,255,.10) !important;
    border-radius: 14px !important;
    box-shadow: 0 6px 24px rgba(0,0,0,.25) !important;
  }
  .top-site-outer:hover .tile { border-color: %(acc)s !important; }
  .top-site-outer .title, .search-wrapper input { color: %(text)s !important; }
}
"""

PREF = 'user_pref("toolkit.legacyUserProfileCustomizations.stylesheets", true);'


def firefox(acc, backdrop=None):
    vals = dict(MOCHA, acc=acc, mark=MARK)
    backdrop = backdrop or os.path.join(HOME, ".local/share/mochaglass-accent/backdrop.jpg")
    glass = os.path.exists(backdrop)
    for root in (os.path.join(HOME, ".config/mozilla/firefox"), os.path.join(HOME, ".mozilla/firefox")):
        ini = os.path.join(root, "profiles.ini")
        if not os.path.exists(ini):
            continue
        cp = configparser.RawConfigParser()
        cp.read(ini)
        for sec in cp.sections():
            if not cp.has_option(sec, "Path"):
                continue
            p = cp.get(sec, "Path")
            prof = os.path.join(root, p) if cp.get(sec, "IsRelative", fallback="1") == "1" else p
            if not os.path.isdir(prof):
                continue
            chrome = os.path.join(prof, "chrome")
            os.makedirs(chrome, exist_ok=True)
            if glass:
                import shutil
                shutil.copyfile(backdrop, os.path.join(chrome, "mg-backdrop.jpg.tmp"))
                os.replace(os.path.join(chrome, "mg-backdrop.jpg.tmp"), os.path.join(chrome, "mg-backdrop.jpg"))
            for name, tpl in (("userChrome.css", USERCHROME + (GLASS_CHROME if glass else "")),
                              ("userContent.css", USERCONTENT + (GLASS_CONTENT if glass else ""))):
                f = os.path.join(chrome, name)
                # non sovrascrivere file scritti a mano dall'utente
                if os.path.exists(f) and MARK not in open(f).read():
                    continue
                with open(f + ".tmp", "w") as fh:
                    fh.write(tpl % vals)
                os.replace(f + ".tmp", f)
            uj = os.path.join(prof, "user.js")
            text = open(uj).read() if os.path.exists(uj) else ""
            if PREF not in text:
                with open(uj, "a") as fh:
                    fh.write(("\n" if text and not text.endswith("\n") else "") + PREF + "\n")


TG_DIR = os.path.join(HOME, ".local/share/mochaglass-accent/telegram")
TG_BACKDROP = os.path.join(HOME, ".local/share/mochaglass-accent/backdrop.jpg")


def telegram(acc, tdir=TG_DIR, backdrop=TG_BACKDROP):
    """Tema Telegram Desktop: Catppuccin Mocha (MIT) ricolorato con l'accento, piu' lo
    sfondo sfocato di Mocha OS per le chat. Scrive tdir/MochaGlass.tdesktop-theme.
    Telegram non lo ricarica da solo: va riaperto una volta dal file (Impostazioni > Chat)."""
    import subprocess, tempfile, zipfile
    tpl = os.path.join(tdir, "catppuccin-mocha.palette")
    if not os.path.exists(tpl):
        return None
    out = []
    for line in open(tpl).read().split("\n"):
        if line.startswith("wallpaper:"):
            continue
        if line.startswith("name:"):
            line = "name: Mocha OS"
        elif line.startswith("shortname:"):
            line = "shortname: mochaglass"
        elif line.startswith("ctpAccent:"):
            line = "ctpAccent: %s;" % acc
        elif line.startswith(("trayCounterBg:", "trayCounterBgMacInvert:")):
            line = line.replace("ctpGreen", "ctpAccent", 1)
        out.append(line)
    palette = "\n".join(out)
    dest = os.path.join(tdir, "MochaGlass.tdesktop-theme")
    with tempfile.TemporaryDirectory() as tmp:
        bg = None
        if backdrop and os.path.exists(backdrop):
            bg = os.path.join(tmp, "background.jpg")
            # piu' scuro, per leggere bene le bolle dei messaggi
            r = subprocess.run(["magick", backdrop, "-resize", "1920x1080>", "-modulate", "55,90",
                                "-quality", "85", bg], capture_output=True)
            if r.returncode != 0 or not os.path.exists(bg):
                bg = None
        with zipfile.ZipFile(dest + ".tmp", "w", zipfile.ZIP_DEFLATED) as z:
            z.writestr("colors.tdesktop-theme", palette)
            if bg:
                z.write(bg, "background.jpg")
    os.replace(dest + ".tmp", dest)
    return dest


def tg_content(path):
    """Impronta del contenuto del tema (palette + sfondo), indipendente dalle date nello zip."""
    import hashlib, zipfile
    if not path or not os.path.exists(path):
        return None
    h = hashlib.sha256()
    try:
        with zipfile.ZipFile(path) as z:
            for n in sorted(z.namelist()):
                h.update(n.encode() + b"\0" + z.read(n))
    except zipfile.BadZipFile:
        return None
    return h.hexdigest()


def tg_installed():
    import subprocess
    try:
        return subprocess.run(["flatpak", "info", "org.telegram.desktop"], capture_output=True).returncode == 0
    except FileNotFoundError:
        return False


def notify_telegram(path, runner=None):
    """Avviso di sistema con due pulsanti. Lanciato come unita' systemd a parte, perche'
    resta in attesa del clic e il servizio dell'accento nel frattempo finisce.
    Chiude gli avvisi precedenti ancora aperti e aspetta 20 s: provando piu' sfondi di
    fila arriva un solo avviso, alla fine."""
    import subprocess, shlex
    if runner is None:
        runner = lambda cmd: subprocess.run(cmd, capture_output=True)
    q = shlex.quote(path)
    script = (
        "sleep 20; a=$(notify-send -a 'Mocha OS' -i org.telegram.desktop "
        "-A copy=" + shlex.quote(trad("Copia percorso")) + " -A open=" + shlex.quote(trad("Apri Telegram")) + " "
        + shlex.quote(trad("Tema Telegram aggiornato")) + " "
        + shlex.quote(trad("Il tema Mocha OS ha il nuovo accento. In Telegram: Impostazioni > Impostazioni chat > menu ⋮ > Scegli da file, poi Applica.")) + "); "
        "case \"$a\" in copy) printf %s " + q + " | exec wl-copy --foreground;; "
        "open) exec flatpak run org.telegram.desktop >/dev/null 2>&1;; esac")
    runner(["systemctl", "--user", "stop", "mochaglass-telegram-notify-*"])
    runner(["systemd-run", "--user", "--quiet", "--collect", "--unit",
            "mochaglass-telegram-notify-%d" % os.getpid(), "bash", "-c", script])


def telegram_update(acc, tdir=TG_DIR, backdrop=TG_BACKDROP, installed=None):
    dest = os.path.join(tdir, "MochaGlass.tdesktop-theme")
    before = tg_content(dest)
    out = telegram(acc, tdir=tdir, backdrop=backdrop)
    after = tg_content(out)
    if installed is None:
        installed = tg_installed()
    if out and after != before and installed:
        notify_telegram(out)
    return out


STARSHIP_MARK = "# mochaglass: generato da apps-accent.py con l'accento degli sfondi (si rigenera da solo)"


def starship_toml(acc):
    """Prompt Mocha: pillole arrotondate. Utente nell'accento, cartella su superficie chiara,
    ramo git nell'accento, durata e ora tenui; il simbolo finale e' accento (rosso se il comando fallisce)."""
    m = MOCHA
    return STARSHIP_MARK + """
# Struttura ispirata ai preset di Starship (https://starship.rs), ISC License, Copyright (c) Starship Contributors.
"$schema" = "https://starship.rs/config-schema.json"

format = \"\"\"
[](fg:{acc})\\
$os\\
$username\\
[](fg:{acc} bg:{s1})\\
$directory\\
[](fg:{s1} bg:{s0})\\
$git_branch\\
$git_status\\
[](fg:{s0} bg:{mantle})\\
$cmd_duration\\
$time\\
[](fg:{mantle})\\
$line_break$character\"\"\"

[os]
disabled = false
style = "bg:{acc} fg:{crust}"

[username]
show_always = true
style_user = "bold bg:{acc} fg:{crust}"
style_root = "bold bg:{red} fg:{crust}"
format = "[ $user ]($style)"

[directory]
style = "bg:{s1} fg:{text}"
format = "[  $path ]($style)"
truncation_length = 3
truncation_symbol = "…/"

[git_branch]
symbol = ""
style = "bg:{s0}"
format = "[[ $symbol $branch ](fg:{acc} bg:{s0})]($style)"

[git_status]
style = "bg:{s0}"
format = "[[($all_status$ahead_behind )](fg:{acc} bg:{s0})]($style)"

[cmd_duration]
min_time = 2000
format = "[[ \U000f13ab $duration ](fg:{sub} bg:{mantle})]($style)"

[time]
disabled = false
time_format = "%R"
style = "bg:{mantle}"
format = "[[  $time ](fg:{ov} bg:{mantle})]($style)"

[character]
success_symbol = "[❯](bold fg:{acc})"
error_symbol = "[❯](bold fg:{red})"
""".format(acc=acc, s1=m["surface1"], s0=m["surface0"], mantle=m["mantle"], crust=m["crust"],
           text=m["text"], red=m["red"], sub=m["subtext0"], ov=m["overlay0"])


def starship(acc, path=None):
    """Scrive il prompt solo se il file manca, e' nostro o e' quello generato da Plasmify."""
    path = path or os.path.join(HOME, ".config/starship.toml")
    try:
        cur = open(path, encoding="utf-8").read()
    except FileNotFoundError:
        cur = ""
    if cur and STARSHIP_MARK not in cur and "Generated by Plasmify" not in cur:
        return False
    new = starship_toml(acc)
    if new != cur:
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            f.write(new)
        os.replace(tmp, path)
    return True


def bash_prompt_sh(acc):
    """Prompt bash Mocha senza programmi esterni: utente nell'accento, cartella, ramo git;
    a capo, il simbolo nell'accento (rosso se l'ultimo comando e' fallito)."""
    def fg(h):
        return "\\[\\e[38;2;%d;%d;%dm\\]" % rgb(h)

    def bg(h):
        return "\\[\\e[48;2;%d;%d;%dm\\]" % rgb(h)
    m = MOCHA
    R = "\\[\\e[0m\\]"
    L, Rr, ARW = "", "", ""
    return r"""# mochaglass: generato da apps-accent.py con l'accento degli sfondi (si rigenera da solo)
# Prompt Mocha OS per bash. Si carica da ~/.bashrc.d/mochaglass-prompt.sh (se starship non c'e').
__mg_prompt() {{
    local st=$? b dir
    b=$(git symbolic-ref --short HEAD 2>/dev/null || git rev-parse --short HEAD 2>/dev/null)
    dir=${{PWD/#$HOME/\~}}
    local IFS=/; local parts=($dir); local n=${{#parts[@]}}
    (( n > 4 )) && dir="…/${{parts[n-3]}}/${{parts[n-2]}}/${{parts[n-1]}}"
    unset IFS
    PS1="\n{facc}{L}{bacc}{fcrust}\[\e[1m\] \u \[\e[22m\]{fs1_on_acc}{ARW}{fs1bg}{ftext}  ${{dir}} "
    if [ -n "$b" ]; then
        PS1+="{fs1}{bs0}{ARW}{facc_s0}  ${{b}} {R}{fs0}{Rr}{R}"
    else
        PS1+="{R}{fs1}{Rr}{R}"
    fi
    if [ $st -eq 0 ]; then PS1+="\n{facc}\[\e[1m\]❯{R} "; else PS1+="\n{fred}\[\e[1m\]❯{R} "; fi
}}
case "$(declare -p PROMPT_COMMAND 2>/dev/null)" in
    "declare -a"*) PROMPT_COMMAND=(__mg_prompt "${{PROMPT_COMMAND[@]}}") ;;
    *) PROMPT_COMMAND="__mg_prompt${{PROMPT_COMMAND:+; $PROMPT_COMMAND}}" ;;
esac
""".format(facc=fg(acc), bacc=bg(acc), fcrust=fg(m["crust"]), fs1_on_acc=fg(acc) + bg(m["surface1"]),
           fs1bg=bg(m["surface1"]), ftext=fg(m["text"]), fs1=fg(m["surface1"]), bs0=bg(m["surface0"]),
           facc_s0=fg(acc), fs0=fg(m["surface0"]), fred=fg(m["red"]), R=R, L=L, Rr=Rr, ARW=ARW)


def bash_prompt(acc, path=None):
    path = path or os.path.join(HOME, ".config/mochaglass/prompt.sh")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    new = bash_prompt_sh(acc)
    try:
        if open(path, encoding="utf-8").read() == new:
            return
    except FileNotFoundError:
        pass
    with open(path + ".tmp", "w", encoding="utf-8") as f:
        f.write(new)
    os.replace(path + ".tmp", path)


ZZ_BASE = os.path.join(HOME, ".var/app/com.rtosta.zapzap")


def zapzap_css(acc):
    r, g, b = rgb(acc)
    return """/* mochaglass: generato da apps-accent.py con l'accento degli sfondi (si rigenera da solo) */
/* Solo ritocchi prudenti: se WhatsApp cambia grafica, le regole che non trovano niente non fanno nulla. */
:root, .dark {{
  --teal: {acc} !important;
  --teal-lighter: {acc} !important;
  --primary-strong: {acc} !important;
  --unread-marker-background: {acc} !important;
  --checkbox-background: {acc} !important;
  --button-primary-background: {acc} !important;
}}
::selection {{ background: rgba({r},{g},{b},0.45) !important; color: #cdd6f4 !important; }}
::-webkit-scrollbar-thumb {{ background: rgba({r},{g},{b},0.35) !important; border-radius: 8px !important; }}
::-webkit-scrollbar-thumb:hover {{ background: rgba({r},{g},{b},0.6) !important; }}
:focus-visible {{ outline-color: {acc} !important; }}
""".format(acc=acc, r=r, g=g, b=b)


def zapzap(acc, base=ZZ_BASE):
    """Scrive il CSS globale di ZapZap e lo attiva nelle sue impostazioni (solo se ZapZap c'e')."""
    if not os.path.isdir(base):
        return False
    d = os.path.join(base, "data/ZapZap/ZapZap/customizations/global/css")
    os.makedirs(d, exist_ok=True)
    path = os.path.join(d, "mochaglass.css")
    new = zapzap_css(acc)
    try:
        same = open(path, encoding="utf-8").read() == new
    except FileNotFoundError:
        same = False
    if not same:
        with open(path + ".tmp", "w", encoding="utf-8") as f:
            f.write(new)
        os.replace(path + ".tmp", path)
    conf = os.path.join(base, "config/ZapZap/ZapZap.conf")
    if os.path.exists(conf):
        set_ini(conf, "custom", "global\\css\\enabled", "true")
    return True


STEAM_THEME = os.path.join(HOME, ".steam/steam/millennium/themes/MochaGlass")
STEAM_SRC = os.path.join(HOME, ".local/share/mochaglass-accent/steam")
MILLENNIUM_CONF = os.path.join(HOME, ".config/millennium/config.json")

# Tutte le finestre: ricolorazione automatica (recolor.js) + strato Mocha OS (mocha-os.css).
# Pagine web (negozio, comunita'): in piu' mocha-web.css con le classi storiche, che non si possono leggere.
STEAM_SKIN = {
    "name": "Mocha OS",
    "author": "Mocha OS",
    "description": trad("Mocha OS per Steam: palette Catppuccin Mocha su tutte le pagine, accento dagli sfondi, "
                        "pulsanti a pillola e animazioni morbide (si aggiorna da solo)."),
    "version": "2.0.0",
    "header_image": "header.png",
    "splash_image": "header.png",
    "github": {"owner": "mochaglass", "repo_name": "steam"},
    "RootColors": "colors.css",
    "Steam-WebKit": "mocha-web.css",
    "Patches": [
        {"MatchRegexString": ".*", "TargetCss": "mocha-os.css", "TargetJs": "recolor.js"},
    ],
}


def steam_colors(acc):
    r, g, b = rgb(acc)
    m = MOCHA
    return """:root {{
  /* @name Accento @description Colore d'accento (Mocha OS lo aggiorna con gli sfondi) */
  --mg-accent: {acc};
  --mg-accent-rgb: {r}, {g}, {b};
  --mg-base: {base};
  --mg-mantle: {mantle};
  --mg-crust: {crust};
  --mg-text: {text};
}}
""".format(acc=acc, r=r, g=g, b=b, base=m["base"], mantle=m["mantle"], crust=m["crust"], text=m["text"])


def _write_if_changed(path, text):
    try:
        if open(path, encoding="utf-8").read() == text:
            return
    except FileNotFoundError:
        pass
    with open(path + ".tmp", "w", encoding="utf-8") as f:
        f.write(text)
    os.replace(path + ".tmp", path)


def millennium_colors(acc, conf=MILLENNIUM_CONF):
    """Millennium si salva i colori del tema: senza questo resterebbe l'accento vecchio."""
    import json
    try:
        data = json.load(open(conf, encoding="utf-8"))
    except (FileNotFoundError, ValueError):
        return False
    r, g, b = rgb(acc)
    cols = data.setdefault("themes", {}).setdefault("themeColors", {}).setdefault("MochaGlass", {})
    want = {"--mg-accent": acc, "--mg-accent-rgb": "%d, %d, %d" % (r, g, b)}
    if all(cols.get(k) == v for k, v in want.items()):
        return True
    cols.update(want)
    _write_if_changed(conf, json.dumps(data, indent=2, ensure_ascii=False) + "\n")
    return True


def steam(acc, theme=STEAM_THEME, src=STEAM_SRC, conf=MILLENNIUM_CONF):
    """Tema Millennium per Steam: solo se Steam c'e' (cartella ~/.steam/steam)."""
    if not os.path.isdir(os.path.dirname(os.path.dirname(os.path.dirname(theme)))):
        return False
    import json, shutil
    os.makedirs(theme, exist_ok=True)
    colors = steam_colors(acc)
    _write_if_changed(os.path.join(theme, "skin.json"), json.dumps(STEAM_SKIN, indent=2, ensure_ascii=False) + "\n")
    _write_if_changed(os.path.join(theme, "colors.css"), colors)
    if os.path.isdir(src):
        _write_if_changed(os.path.join(theme, "mocha-os.css"), open(os.path.join(src, "mocha-os.css"), encoding="utf-8").read())
        _write_if_changed(os.path.join(theme, "recolor.js"),
                          open(os.path.join(src, "recolor.js"), encoding="utf-8").read().replace("__MG_ACCENT__", acc))
        # le pagine web non ricevono colors.css: le variabili vanno anche qui
        _write_if_changed(os.path.join(theme, "mocha-web.css"),
                          "/* Mocha OS */\n" + colors + open(os.path.join(src, "mocha-web.css"), encoding="utf-8").read())
    for old in ("libraryroot", "friends", "bigpicture"):          # file della versione 1
        for ext in (".custom.css", ".custom.js"):
            f = os.path.join(theme, old + ext)
            if os.path.exists(f):
                os.remove(f)
    head = os.path.join(theme, "header.png")
    prev = os.path.join(HOME, ".local/share/mochaglass-fixes/boot/build/preview-plymouth.png")
    if not os.path.exists(head) and os.path.exists(prev):
        shutil.copyfile(prev, head)
    millennium_colors(acc, conf)
    return True


MANGOHUD_CONF = os.path.expanduser("~/.config/MangoHud/MangoHud.conf")


def mangohud(acc, path=MANGOHUD_CONF):
    """Indicatore prestazioni in gioco: cambia solo i colori d'accento (se il file e' di Mocha OS)."""
    try:
        text = open(path).read()
    except OSError:
        return False
    if "Mocha OS" not in text and "Mocha Glass" not in text:
        return False
    h = acc.lstrip("#").upper()
    new = re.sub(r"(?m)^(cpu_color|gpu_color|engine_color)=.*$", lambda m: m.group(1) + "=" + h, text)
    if new != text:
        _write_if_changed(path, new)
    return True


KATE_THEME = os.path.expanduser("~/.local/share/org.kde.syntax-highlighting/themes/mocha-glass.theme")


def kate_theme(acc):
    """Tema dell'editor KDE (Kate, KWrite, KDevelop, Kile...): Catppuccin Mocha con l'accento."""
    def st(color, **kw):
        d = {"text-color": color}
        d.update({k.replace("_", "-"): v for k, v in kw.items()})
        return d
    a = acc.lower()
    text_styles = {
        "Normal": st("#cdd6f4", selected_text_color="#cdd6f4"),
        "Keyword": st("#cba6f7", bold=True), "ControlFlow": st("#cba6f7", bold=True),
        "Function": st("#89b4fa"), "Variable": st("#f5e0dc"), "Operator": st("#89dceb"),
        "BuiltIn": st("#f38ba8"), "Extension": st("#89b4fa"), "Preprocessor": st("#f5c2e7"),
        "Attribute": st("#f9e2af"), "Char": st("#94e2d5"), "SpecialChar": st("#f2cdcd"),
        "String": st("#a6e3a1"), "VerbatimString": st("#a6e3a1"), "SpecialString": st("#f5c2e7"),
        "Import": st("#a6e3a1"), "DataType": st("#f9e2af"), "DecVal": st("#fab387"), "BaseN": st("#fab387"),
        "Float": st("#fab387"), "Constant": st("#fab387", bold=True), "Comment": st("#7f849c", italic=True),
        "Documentation": st("#9399b2", italic=True), "Annotation": st("#f2cdcd"), "CommentVar": st("#b4befe"),
        "RegionMarker": st(a, background_color="#313244"), "Information": st("#89dceb"),
        "Warning": st("#f9e2af"), "Alert": st("#f38ba8", bold=True, background_color="#45293a"),
        "Error": st("#f38ba8", underline=True), "Others": st("#94e2d5"),
    }
    editor = {
        "BackgroundColor": "#1e1e2e", "CodeFolding": "#313244", "BracketMatching": "#45475a",
        "CurrentLine": "#262637", "IconBorder": "#181825", "IndentationLine": "#313244",
        "LineNumbers": "#585b70", "CurrentLineNumber": a, "MarkBookmark": "#89b4fa",
        "MarkBreakpointActive": "#f38ba8", "MarkBreakpointReached": "#f9e2af", "MarkBreakpointDisabled": "#cba6f7",
        "MarkExecution": "#7f849c", "MarkWarning": "#f9e2af", "MarkError": "#f38ba8", "ModifiedLines": "#f9e2af",
        "ReplaceHighlight": "#5a4a3a", "SavedLines": "#a6e3a1", "SearchHighlight": "#4b4f6b",
        "TextSelection": "#%02x%02x%02x" % tuple(int(0.32 * c + 0.68 * b) for c, b in zip(rgb(acc), (30, 30, 46))),
        "Separator": "#313244", "SpellChecking": "#f38ba8", "TabMarker": "#45475a",
        "TemplateBackground": "#181825", "TemplatePlaceholder": "#313244", "TemplateFocusedPlaceholder": "#45475a",
        "TemplateReadOnlyPlaceholder": "#262637", "WordWrapMarker": "#313244",
    }
    data = {"metadata": {"name": "Mocha OS", "revision": 1, "license": "MIT",
                         "copyright": ["Catppuccin Mocha (MIT), Mocha OS"]},
            "text-styles": text_styles, "editor-colors": editor}
    os.makedirs(os.path.dirname(KATE_THEME), exist_ok=True)
    _write_if_changed(KATE_THEME, json.dumps(data, indent=2) + "\n")
    for rc in ("katerc", "kwriterc"):
        set_ini(os.path.join(HOME, ".config", rc), "KTextEditor Renderer", "Color Theme", "Mocha OS")
    return True


def okular():
    """Okular: intorno alle pagine lo stesso fondo scuro del tema (niente grigio chiaro)."""
    rc = os.path.join(HOME, ".config/okularpartrc")
    set_ini(rc, "General", "UseCustomBackgroundColor", "true")
    set_ini(rc, "General", "BackgroundColor", "17,17,27")


FASTFETCH_DIR = os.path.join(HOME, ".config/fastfetch")
# logo di Mocha OS per il terminale: la "M" nel quadrato arrotondato ($1 = accento, $2 = testo)
FF_LOGO = """$1╭──────────╮
$1│ $2█▄    ▄█$1 │
$1│ $2█ ▀▄▄▀ █$1 │
$1│ $2█      █$1 │
$1│ $2█      █$1 │
$1╰──────────╯"""


def mocha_version():
    """Versione di Mocha OS."""
    try:
        return open(os.path.join(HOME, ".local/share/mochaglass-tools/VERSIONE")).read().strip()
    except OSError:
        return ""


def base_version():
    """Versione di Fedora su cui gira Mocha OS (da /etc/os-release)."""
    try:
        for line in open("/etc/os-release"):
            if line.startswith("VERSION_ID="):
                return line.split("=", 1)[1].strip().strip('"')
    except OSError:
        pass
    return ""


def fastfetch(acc, d=FASTFETCH_DIR, base_version=None):
    """fastfetch (riepilogo del sistema nel terminale) come Mocha OS: logo e colori dall'accento.
    La configurazione che c'era prima (es. Plasmify) resta in config.jsonc.prima-di-mocha-os."""
    ver = base_version if base_version is not None else globals()["base_version"]()
    os.makedirs(d, exist_ok=True)
    cfg_path = os.path.join(d, "config.jsonc")
    try:
        old = open(cfg_path).read()
    except OSError:
        old = ""
    keep = cfg_path + ".prima-di-mocha-os"
    if old and "Mocha OS" not in old and not os.path.exists(keep):
        open(keep, "w").write(old)
    col = lambda h: "38;2;%d;%d;%d" % rgb(h)
    a, txt, sub = col(acc), col(MOCHA["text"]), col(MOCHA["subtext0"])
    logo = os.path.join(d, "mocha-os-logo.txt")
    _write_if_changed(logo, FF_LOGO + "\n")
    m = lambda t, key, **kw: dict({"type": t, "key": key, "keyColor": a}, **kw)
    cfg = {
        "$schema": "https://github.com/fastfetch-cli/fastfetch/raw/dev/doc/json_schema.json",
        "logo": {"type": "file", "source": logo, "color": {"1": a, "2": txt},
                 "padding": {"top": 1, "left": 2, "right": 3}},
        "display": {"separator": "  ", "color": {"keys": a, "title": a}},
        # i segni si scrivono come codici: quelli incollati nel file erano andati persi, lasciando le righe senza icona
        "modules": [
            "break",
            {"type": "title", "color": {"user": a, "at": sub, "host": txt}},
            {"type": "custom", "key": "󰣇 ", "keyColor": a,
             "format": ("Mocha OS " + mocha_version()).strip() + (trad(" · basato su Fedora %s") % ver if ver else "")},
            m("kernel", "\U000f033d "), m("de", "\U000f0379 "), m("wm", "\U000f05af "), m("shell", "\U000f018d "), m("terminal", "\U000f07b7 "),
            m("cpu", "\U000f0ee0 "), m("gpu", "󰍛 "), m("memory", "\U000f061a "), m("disk", "󰋊 "), m("uptime", "󰔟 "),
            "break", {"type": "colors", "symbol": "circle"},
        ],
    }
    _write_if_changed(cfg_path, "// Mocha OS: generato da apps-accent.py (segue il colore d'accento)\n"
                      + json.dumps(cfg, indent=2, ensure_ascii=False) + "\n")
    return True


ABOUT_RC = os.path.join(HOME, ".config/kcm-about-distrorc")
OS_LOGO = os.path.join(HOME, ".local/share/mochaglass-accent/mocha-os-logo.png")


def os_logo(acc, out=OS_LOGO):
    """Logo di Mocha OS (la "M" nel quadrato arrotondato, colore d'accento) per Informazioni sul sistema."""
    import subprocess
    try:
        subprocess.run(["magick", "-size", "512x512", "xc:none",
                        "-fill", "none", "-stroke", acc, "-strokewidth", "34",
                        "-draw", "roundrectangle 40,40 472,472 110,110",
                        "-stroke", "none", "-fill", MOCHA["text"], "-font", "Comfortaa-Bold",
                        "-pointsize", "300", "-gravity", "center", "-annotate", "+0+14", "M", out],
                       check=True, capture_output=True, timeout=30)
        return True
    except (OSError, subprocess.SubprocessError):
        return False


def about_distro(logo=OS_LOGO, rc=ABOUT_RC, base_version=None):
    """Impostazioni > Informazioni sul sistema: nome e logo di Mocha OS."""
    ver = base_version if base_version is not None else globals()["base_version"]()
    try:         # nella ISO os-release porta la versione di Mocha OS: la pagina mostra quella
        nostra = 'VERSION="%s"' % mocha_version() in open("/etc/os-release").read().splitlines()
    except OSError:
        nostra = False
    _write_if_changed(rc, "[General]\nName=Mocha OS\nLogoPath=%s\nVariant=%s\n%s"
                      % (logo, trad("Basato su Fedora Linux %s") % ver, "UseOSReleaseVersion=true\n" if nostra else ""))
    return True


def main():
    acc = sys.argv[1].strip()
    if not re.fullmatch(r"#[0-9a-fA-F]{6}", acc):
        sys.exit(trad("colore non valido: ") + acc)
    acc = acc.lower()
    konsole(acc)
    ghostty(acc)
    kitty(acc)
    starship(acc)
    bash_prompt(acc)
    zapzap(acc)
    steam(acc)
    firefox(acc)
    telegram_update(acc)
    mangohud(acc)
    kate_theme(acc)
    okular()
    fastfetch(acc)
    if os_logo(acc):
        about_distro()
    print("app: accento", acc)


if __name__ == "__main__":
    main()
