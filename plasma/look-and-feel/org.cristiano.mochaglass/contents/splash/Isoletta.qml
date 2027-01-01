import QtQuick
import "Lingua.js" as Lingua

// L'isola a riposo: stesse misure di quella vera (vedi anche Continuo.qml nel blocco e lo Splash).
Rectangle {
    id: r
    required property date ora
    required property string stile
    anchors.horizontalCenter: parent.horizontalCenter
    y: 6; height: 36; radius: 18
    width: Math.max(140, testo.implicitWidth + 44)
    color: Qt.rgba(0.024, 0.024, 0.039, 0.97)
    visible: opacity > 0
    Text {
        id: testo
        anchors.centerIn: parent
        text: Qt.formatTime(r.ora, "HH:mm")
            + (r.stile === "oragiorno" ? "  " + r.ora.toLocaleDateString(Qt.locale(Lingua.regione()), Lingua.t("ddd d"))
             : r.stile === "oradata" ? "  " + r.ora.toLocaleDateString(Qt.locale(Lingua.regione()), Lingua.t("d MMM")) : "")
        color: "#cdd6f4"
        font.family: "Inter Display"; font.pixelSize: 17; font.weight: Font.DemiBold; font.features: { "tnum": 1 }
    }
}
