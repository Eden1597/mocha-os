import QtQuick
import QtQuick.Window
import org.kde.kirigami as Kirigami
import "MochaIsola.js" as Isola

// Password accettata: l'orologio diventa l'isola, come nel blocco schermo (Continuo.qml).
// Qui la schermata resta viva solo da 0,24 a 0,54 secondi (misurato su 11 avvii): il volo dura al massimo 0,23 e parte veloce.
// Non trattiene l'accesso: la sessione si apre comunque, anche se il volo non finisce.
Item {
    id: c
    required property Item clock
    readonly property bool qui: Isola.monitor !== "" && Isola.monitor === Screen.name && clock.visible
    property real p: 0                      // 0 orologio grande, 1 isola
    readonly property int tempo: Math.min(230, Math.round(Kirigami.Units.longDuration * 1.4))
    Binding { target: c.clock; property: "verso"; value: c.p }
    Binding { target: c.clock; property: "versoX"; value: c.width / 2 }
    Binding { target: c.clock; property: "versoY"; value: 24 }
    Isoletta { ora: c.clock.now; stile: Isola.stile; opacity: Math.max(0, (c.p - 0.55) / 0.45) }
    NumberAnimation { id: va; target: c; property: "p"; to: 1; duration: c.tempo; easing.type: Easing.OutCubic }
    function esci() { if (qui) va.start(); return qui }
}
