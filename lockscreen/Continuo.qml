import QtQuick
import QtQuick.Window
import org.kde.kirigami as Kirigami
import "MochaIsola.js" as Isola
import "Lingua.js" as Lingua

// Sblocco continuo: l'orologio della schermata di blocco diventa l'isola (e bloccando ne rinasce).
// Vive solo sul monitor dell'isola. Non decide niente sullo sblocco: quello lo fa il timer in LockScreenUi.
Item {
    id: c
    required property Item clock
    readonly property bool qui: Isola.monitor !== "" && Isola.monitor === Screen.name && clock.visible && clock.opacity > 0
    property real p: 0                      // 0 orologio grande, 1 isola
    readonly property int tempo: Math.round(Kirigami.Units.longDuration * 1.4)
    Binding { target: c.clock; property: "verso"; value: c.p }
    Binding { target: c.clock; property: "versoX"; value: c.width / 2 }
    Binding { target: c.clock; property: "versoY"; value: 24 }

    Rectangle {
        anchors.horizontalCenter: parent.horizontalCenter
        y: 6; height: 36; radius: 18
        width: Math.max(140, ora.implicitWidth + 44)
        color: Qt.rgba(0.024, 0.024, 0.039, 0.97)
        opacity: Math.max(0, (c.p - 0.55) / 0.45)
        visible: opacity > 0
        Text {
            id: ora
            anchors.centerIn: parent
            text: Qt.formatTime(c.clock.now, "HH:mm")
                + (Isola.stile === "oragiorno" ? "  " + c.clock.now.toLocaleDateString(Qt.locale(Lingua.regione()), Lingua.t("ddd d"))
                 : Isola.stile === "oradata" ? "  " + c.clock.now.toLocaleDateString(Qt.locale(Lingua.regione()), Lingua.t("d MMM")) : "")
            color: "#cdd6f4"
            font.family: "Inter Display"; font.pixelSize: 17; font.weight: Font.DemiBold; font.features: { "tnum": 1 }
        }
    }
    NumberAnimation { id: va; target: c; property: "p"; to: 1; duration: c.tempo; easing.type: Easing.InOutCubic }
    NumberAnimation { id: viene; target: c; property: "p"; from: 1; to: 0; duration: Kirigami.Units.longDuration * 2.3; easing.type: Easing.OutCubic }
    function esci() { viene.stop(); if (qui) va.start(); return qui }
    Component.onCompleted: if (Kirigami.Units.longDuration > 1 && Isola.monitor !== "" && Isola.monitor === Screen.name) viene.start()
}
