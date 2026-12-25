import QtQuick
import org.kde.kirigami as Kirigami

// Testo dei widget: Inter, bianco su superfici scure
Text {
    property real size: 13
    property real alpha: 1
    property bool display: false
    font.family: display ? "Inter Display" : "Inter"
    // Segue la grandezza del testo scelta nelle Impostazioni (10 punti = di serie, fino a 1,3 volte), subito.
    // Crescono per intero i testi piccoli, sempre meno quelli più grandi e per niente le cifre grandi: si leggono già e non ci starebbero.
    // Quanto lo sa la scheda in cui sta (Card.testo); fuori da una scheda, il carattere di KDE.
    property var scheda: null
    Component.onCompleted: { let p = parent; while (p && p.eScheda === undefined) p = p.parent; scheda = p || null }
    readonly property real testo: scheda ? scheda.testo : Math.max(1, Math.min(1.3, Kirigami.Theme.defaultFont.pointSize / 10))
    readonly property real base: Math.max(12, size)       // mai più piccolo, anche se il widget rimpicciolisce
    font.pixelSize: testo === 1 ? base : base * (1 + (testo - 1) * Math.max(0, Math.min(1, (28 - base) / 14)))
    // come negli strumenti: i testi secondari non scendono sotto 0.72; più in basso solo ciò che è spento apposta
    color: Qt.rgba(1, 1, 1, alpha >= 0.5 ? Math.max(0.72, alpha) : alpha)
    renderType: Text.NativeRendering
    elide: Text.ElideRight
    textFormat: Text.PlainText          // quello che scrivi resta com'è: «<b>» non diventa grassetto e niente scarica immagini
}
