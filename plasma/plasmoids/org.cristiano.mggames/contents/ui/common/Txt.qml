import QtQuick

// Testo dei widget: Inter, bianco su superfici scure
Text {
    property real size: 13
    property real alpha: 1
    property bool display: false
    font.family: display ? "Inter Display" : "Inter"
    font.pixelSize: Math.max(12, size)       // mai più piccolo, anche se il widget rimpicciolisce
    // come negli strumenti: i testi secondari non scendono sotto 0.72; più in basso solo ciò che è spento apposta
    color: Qt.rgba(1, 1, 1, alpha >= 0.5 ? Math.max(0.72, alpha) : alpha)
    renderType: Text.NativeRendering
    elide: Text.ElideRight
    textFormat: Text.PlainText          // quello che scrivi resta com'è: «<b>» non diventa grassetto e niente scarica immagini
}
