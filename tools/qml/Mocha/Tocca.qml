import QtQuick

// Una zona che si preme, col mouse e da tastiera: Tab ci arriva, Invio e Spazio premono, un bordo dice dove sei.
// Prende il posto di MouseArea. Da tastiera `clicked` arriva senza dettagli (m è null): chi guarda m.button lo controlli.
MouseArea {
    id: t
    property string nome                 // per chi usa la lettura dello schermo; vuoto = le scritte che ci sono sopra
    property bool pieno: false           // sopra un colore d'accento il bordo è chiaro
    property real raggio: parent && parent.radius !== undefined ? parent.radius : Math.min(12, height / 2)
    readonly property bool acceso: containsMouse || activeFocus
    hoverEnabled: true; cursorShape: Qt.PointingHandCursor
    activeFocusOnTab: true
    Accessible.role: Accessible.Button; Accessible.name: nome !== "" ? nome : activeFocus ? scritte(parent) : ""
    Accessible.onPressAction: t.clicked(null)
    function scritte(o) {
        if (!o || !o.visible) return ""
        let s = o.text !== undefined && o !== t ? String(o.text) : ""
        for (const f of o.children || []) { const x = scritte(f); if (x) s += (s ? ", " : "") + x }
        return s
    }
    // chi scorre con Tab vede sempre dove si trova
    onActiveFocusChanged: if (activeFocus) for (let p = parent; p; p = p.parent) if (p.contentY !== undefined && p.contentItem && p.flick) {
        const q = t.mapToItem(p.contentItem, 0, 0)
        if (p.contentHeight > p.height) {
            if (q.y - 8 < p.contentY) p.contentY = Math.max(p.originY, q.y - 8)
            else if (q.y + height + 8 > p.contentY + p.height) p.contentY = Math.min(p.originY + p.contentHeight - p.height, q.y + height + 8 - p.height)
        }
        if (p.contentWidth > p.width) {
            if (q.x - 8 < p.contentX) p.contentX = Math.max(p.originX, q.x - 8)
            else if (q.x + width + 8 > p.contentX + p.width) p.contentX = Math.min(p.originX + p.contentWidth - p.width, q.x + width + 8 - p.width)
        }
    }
    // Invio e Spazio premono questa voce, anche dove la finestra li usa come scorciatoia
    Keys.onShortcutOverride: e => e.accepted = e.key === Qt.Key_Return || e.key === Qt.Key_Enter || e.key === Qt.Key_Space
    Keys.onReturnPressed: e => { if (!e.isAutoRepeat) t.clicked(null) }
    Keys.onEnterPressed: e => { if (!e.isAutoRepeat) t.clicked(null) }
    Keys.onSpacePressed: e => { if (!e.isAutoRepeat) t.clicked(null) }
    Rectangle { visible: t.activeFocus; anchors.fill: parent; radius: t.raggio; color: "transparent"; border.width: 2; border.color: t.pieno ? Theme.text : Theme.accent }
}
