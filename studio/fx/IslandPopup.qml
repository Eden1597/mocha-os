import QtQuick
import org.kde.kirigami as Kirigami
import QtQuick.Window
import org.kde.layershell as LayerShell

// Mocha OS: pannello a comparsa che si apre come la Mocha Island.
// La capsula del pannello stesso diventa il pannello: una finestra trasparente sopra tutto
// (anche sopra la barra) mostra una forma che parte identica alla capsula, con dentro la foto
// della capsula com'era, e si allarga fino alla misura piena; poi il contenuto sfuma dentro.
// Alla chiusura fa il contrario e torna esattamente capsula. Niente sovrapposizioni con la barra.
// Uso:  IslandPopup { anchorItem: <pulsante nel pannello>; fromRight: true; fullW: …; fullH: …; open: root.aperto; <contenuto> }
// Copia condivisa da Mocha Studio (fx/IslandPopup.qml): non modificare le copie nei widget.
Window {
    id: pop
    property bool open: false
    property Item anchorItem
    property bool fromRight: false
    property real fullW: 420
    property real fullH: 420
    property real capsulaH: 34        // altezza della capsula del pannello (Studio › Pannelli › Altezza)
    property color fill: Qt.rgba(0.024, 0.024, 0.039, 0.97)
    property color edge: Qt.rgba(1, 1, 1, 0.12)
    property bool cresce: false        // il contenuto può allungarsi mentre è aperto: la finestra è alta quanto lo schermo
    property bool hold: false          // solo per le prove: non si chiude se perde il fuoco
    default property alias content: holder.data
    signal closed()
    property real closedAt: 0
    onClosed: closedAt = Date.now()    // per non riaprirlo col clic che lo ha appena chiuso

    // capsula, in coordinate di questa finestra
    property real cx: 0
    property real cy: 0
    property real cw: 120
    property real ch: 34
    property real m: 8
    property url snap: ""
    property real shownAt: 0

    color: "transparent"
    flags: Qt.FramelessWindowHint
    visible: false
    LayerShell.Window.scope: "mochaglass-popup"
    LayerShell.Window.layer: LayerShell.Window.LayerOverlay
    // la finestra copre solo la zona del menu (prima: tutto lo schermo, 2560x1440 da preparare a ogni
    // apertura = fino a ~400 ms di ritardo). Il clic fuori chiude comunque: la finestra perde il fuoco.
    LayerShell.Window.anchors: LayerShell.Window.AnchorTop | LayerShell.Window.AnchorLeft
    LayerShell.Window.margins.left: pop.ox
    LayerShell.Window.margins.top: 0
    property real ox: 0
    LayerShell.Window.exclusionZone: -1
    LayerShell.Window.keyboardInteractivity: LayerShell.Window.KeyboardInteractivityOnDemand
    LayerShell.Window.activateOnShow: true

    function misura() {
        const w = anchorItem ? anchorItem.Window.window : null
        if (!w) return false
        // lo schermo del pannello (per nome) e la sua origine nello spazio globale
        const vx = anchorItem.Screen.virtualX, vy = anchorItem.Screen.virtualY
        const scr = Qt.application.screens.find(x => x.virtualX === vx && x.virtualY === vy)
        if (!scr) return false
        const g = { x: anchorItem.Screen.virtualX, y: anchorItem.Screen.virtualY }
        pop.screen = scr
        m = Math.max(0, Math.round((w.height - capsulaH) / 2))
        const sx = w.x + m - g.x                      // capsula, in coordinate dello schermo
        cy = w.y + m - g.y
        cw = Math.max(capsulaH, w.width - 2 * m)
        ch = Math.min(capsulaH, w.height)
        const pad = 12
        const W = Math.max(fullW, cw) + 2 * pad
        ox = Math.max(0, Math.min(scr.width - W, fromRight ? sx + cw + pad - W : sx - pad))
        cx = sx - ox                                   // da qui in poi: coordinate di questa finestra
        pop.x = scr.virtualX + ox; pop.y = scr.virtualY
        pop.width = W
        pop.height = cresce ? scr.height : Math.min(scr.height, cy + Math.max(fullH, ch) + pad)
        return true
    }
    property bool _avviato: false
    function avvia() {
        if (_avviato || !open) return
        _avviato = true
        attesa.stop()
        shrink.stop()
        shape.width = cw; shape.height = ch
        holder.opacity = 0; foto.opacity = 1
        shownAt = Date.now()
        pop.screen = Qt.application.screens.find(x => x.virtualX === pop.x && x.virtualY === pop.y) || pop.screen
        visible = true
        grow.restart()
        requestActivate()
    }
    onOpenChanged: {
        if (open) {
            if (!misura()) return
            _avviato = false
            // la foto della capsula: se ce n'e' gia' una si parte subito (prima si aspettava
            // la foto nuova, fino a 90 ms di ritardo a ogni apertura); poi si aggiorna per la prossima
            if (pop.snap.toString() !== "") avvia()   // la foto nuova la scatta rifoto dopo la chiusura, non durante l'animazione
            else if (!fotografa(true)) avvia()
            else attesa.restart()
        } else if (visible) { grow.stop(); segue.stop(); shrink.restart() }
    }
    onVisibleChanged: if (!visible && open) closed()
    onActiveChanged: if (!active && visible && open && !hold && Date.now() - shownAt > 400) closed()
    Timer { id: attesa; interval: 90; onTriggered: pop.avvia() }
    function fotografa(eApri) {
        const w = anchorItem ? anchorItem.Window.window : null
        if (!w || !w.contentItem) return false
        return w.contentItem.grabToImage(r => { pop.snap = r.url; if (eApri) pop.avvia() })
    }
    // dopo la chiusura la capsula torna com'era: nuova foto per la prossima apertura
    Timer { id: rifoto; interval: 600; onTriggered: if (!pop.open) pop.fotografa(false) }
    Component.onCompleted: rifoto.restart()

    Shortcut { sequences: ["Escape"]; enabled: pop.visible; onActivated: pop.closed() }

    // clic fuori dalla forma: chiude
    MouseArea {
        anchors.fill: parent
        enabled: pop.open
        onPressed: if (!pop.hold) pop.closed()
    }

    Rectangle {
        id: shape
        x: pop.fromRight ? pop.cx + pop.cw - width : pop.cx
        y: pop.cy
        width: pop.cw; height: pop.ch
        radius: Math.min(pop.ch / 2 + (height - pop.ch) / 30, height / 2, 26)
        color: pop.fill
        border.width: 1; border.color: pop.edge
        clip: true
        // assorbe i clic dentro la forma
        MouseArea { anchors.fill: parent; acceptedButtons: Qt.AllButtons }
        // la capsula com'era (icone comprese): sfuma mentre la forma cresce, come la faccia dell'isola
        Image {
            id: foto
            source: pop.snap
            x: pop.cx - pop.m - shape.x
            y: -pop.m
            cache: false
            smooth: false
        }
        Item {
            id: holder
            x: pop.fromRight ? shape.width - pop.fullW : 0
            width: pop.fullW; height: pop.fullH
            opacity: 0
        }
    }

    // cambiata pagina il contenuto è più alto o più basso: la forma lo segue
    onFullHChanged: if (open && visible) { if (!grow.running) { segue.to = fullH; segue.restart() } }
    NumberAnimation { id: segue; target: shape; property: "height"; duration: 240 * Kirigami.Units.longDuration / 250; easing.type: Easing.OutCubic }

    // apertura: stessi tempi dell'isola, senza rimbalzo
    ParallelAnimation {
        id: grow
        onFinished: if (pop.open && Math.abs(shape.height - pop.fullH) > 1) { segue.to = pop.fullH; segue.restart() }
        NumberAnimation { target: shape; property: "width"; to: pop.fullW; duration: 460 * Kirigami.Units.longDuration / 250; easing.type: Easing.OutQuint }
        NumberAnimation { target: shape; property: "height"; to: pop.fullH; duration: 420 * Kirigami.Units.longDuration / 250; easing.type: Easing.OutQuint }
        NumberAnimation { target: foto; property: "opacity"; to: 0; duration: 120 * Kirigami.Units.longDuration / 250; easing.type: Easing.OutQuad }
        SequentialAnimation {
            PauseAnimation { duration: 120 * Kirigami.Units.longDuration / 250 }
            NumberAnimation { target: holder; property: "opacity"; to: 1; duration: 240 * Kirigami.Units.longDuration / 250; easing.type: Easing.OutCubic }
        }
    }
    // chiusura: il contenuto sparisce, la forma torna capsula (con le sue icone) e poi si nasconde
    SequentialAnimation {
        id: shrink
        NumberAnimation { target: holder; property: "opacity"; to: 0; duration: 120 * Kirigami.Units.longDuration / 250 }
        ParallelAnimation {
            NumberAnimation { target: shape; property: "width"; to: pop.cw; duration: 300 * Kirigami.Units.longDuration / 250; easing.type: Easing.InOutCubic }
            NumberAnimation { target: shape; property: "height"; to: pop.ch; duration: 240 * Kirigami.Units.longDuration / 250; easing.type: Easing.InOutCubic }
            SequentialAnimation {
                PauseAnimation { duration: 160 * Kirigami.Units.longDuration / 250 }
                NumberAnimation { target: foto; property: "opacity"; to: 1; duration: 120 * Kirigami.Units.longDuration / 250 }
            }
        }
        ScriptAction { script: { pop.visible = false; rifoto.restart() } }
    }
}
