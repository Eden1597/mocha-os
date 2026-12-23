"""Mocha OS: le poche regolazioni che si vedono subito. Tutto il resto sta in «Opzioni avanzate» del gruppo."""
ESSENZIALI = set("""
accent.mode accent.color accent.icons accent.apps wall.rotate wall.minutes
lock.clock.visible lock.clock.font lock.clock.size lock.clock.minutesMode
lock.sep.style lock.sep.blink lock.clock.glow lock.clock.anim lock.clock.anchor
lock.date.visible lock.date.format lock.date.pill lock.sec.style lock.avatar.visible
lock.pw.radius lock.pw.placeholder lock.btn.visible lock.btn.shape lock.actions.visible lock.footer.visible
lock.aurora.visible lock.aurora.style lock.aurora.speed lock.particles.visible lock.bg.dim logout.useLockClock
top.height top.floating top.hiding top.bgMode top.bgAlpha top.radius top.islands
dock.height dock.floating dock.hiding dock.align dock.bgMode dock.bgAlpha dock.radius
dock.iconSizePx dock.taskHoverEffect dock.iconZoomFactor dock.indicatorsEnabled dock.indicatorStyle dock.indicatorColor
dock.showBadges dock.showToolTips
qt.width qt.showTitle qt.columns qt.tileRadius qt.showSubtitle qt.useSystemAccent qt.activeStyle qt.openFx
qt.showWifi qt.showBluetooth qt.showDnd qt.showNight qt.showDay qt.showModes qt.showVpn qt.showProfile
qt.showCaffeine qt.showMic qt.showPause qt.showVolume qt.showBrightness qt.showPhone qt.showActions
menu.width menu.columns menu.iconSize menu.openFx spot.width spot.fontSize spot.openFx
theme.dialogRadius theme.dialogOpacity kwin.blur kwin.blurStrength kwin.animSpeed kwin.openEffect kwin.wobbly
kwin.dimInactive kwin.cornerRadius kwin.shadowSize kwin.blurTitle kwin.transparentDolphin kwin.tabboxHighlight
kwin.corner.tl kwin.corner.tr kwin.corner.bl kwin.corner.br kwin.focus
wid.calendar.consigli wid.calendar.avviso wid.system.consigli wid.screentime.consigli wid.screentime.pausa
wid.battery.consigli wid.battery.soglia wid.photos.consigli wid.photos.cartella wid.focus.consigli wid.focus.minuti
wid.games.consigli wid.notes.consigli wid.reminders.consigli wid.music.consigli wid.net.consigli
wid.countdown.consigli wid.countdown.feste
wid.music.app wid.grid wid.city wid.units wid.stile wid.trasparenza wid.angoli wid.ombra
isola.show.notifiche isola.show.musica isola.show.timer isola.show.download isola.show.privacy
isola.idle.stile isola.idle.meteo isola.idle.impegno isola.look.opacita isola.look.apriPassando
icone.adatta icone.forma
clock.tipo clock.digitale clock.analogico clock.anima
clock.font clock.size clock.format clock.seconds clock.colorMode
clock.date.visible clock.date.format clock.align clock.glow clock.pill
""".split())
# gruppi interi semplici (interruttori uno per voce): sempre tutto visibile
GRUPPI_INTERI = ("mode.", "wid.show.", "isola.schede.")


def avanzata(pid):
    return pid not in ESSENZIALI and not pid.startswith(GRUPPI_INTERI)
