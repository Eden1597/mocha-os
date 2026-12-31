import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami
import Mocha
import "Lingua.js" as Lingua

// Anteprima della sezione Modalità: cosa farà ogni modalità con i valori della bozza
// (stesse frasi di mochaglass-modes/modes.py describe()).
ColumnLayout {
    id: root
    property var v: ({})
    spacing: 10
    readonly property var modes: [["concentrazione", Lingua.t("Concentrazione"), "view-visible"], ["gioco", Lingua.t("Gioco"), "input-gaming"],
                                  ["presentazione", Lingua.t("Presentazione"), "video-display"], ["relax", Lingua.t("Relax"), "weather-clear-night"]]
    readonly property var profiles: ({ "performance": Lingua.t("prestazioni al massimo"), "power-saver": Lingua.t("PC silenzioso"), "balanced": Lingua.t("profilo bilanciato") })
    function describe(id) {
        const g = k => root.v["mode." + id + "." + k]
        const p = []
        if (g("profile")) p.push(profiles[g("profile")] || g("profile"))
        if (g("gamemode")) p.push("GameMode")
        if (g("inhibit")) p.push(Lingua.t("schermo sempre acceso"))
        if (g("night") === "true") p.push(Lingua.t("luce calda")); else if (g("night") === "false") p.push(Lingua.t("senza luce notturna"))
        if (g("bright")) p.push(Lingua.t("luminosità %1%", g("bright")))
        if (g("dnd")) p.push(Lingua.t("niente notifiche"))
        const t = p.join(", ") || Lingua.t("non cambia niente")
        return t.charAt(0).toUpperCase() + t.slice(1)
    }
    Repeater {
        model: root.modes
        Rectangle {
            required property var modelData
            Layout.fillWidth: true
            implicitHeight: row.implicitHeight + 24; radius: 16
            color: Theme.base; border.color: Qt.rgba(1, 1, 1, 0.06)
            RowLayout {
                id: row
                anchors { left: parent.left; right: parent.right; verticalCenter: parent.verticalCenter; margins: 14 }
                spacing: 12
                Rectangle {
                    implicitWidth: 40; implicitHeight: 40; radius: 20; color: Qt.rgba(0.80, 0.84, 0.96, 0.10)
                    Kirigami.Icon { anchors.centerIn: parent; width: 20; height: 20; source: modelData[2] }
                }
                ColumnLayout {
                    Layout.fillWidth: true; spacing: 2
                    QQC2.Label { text: modelData[1]; color: Theme.text; font.weight: Font.DemiBold }
                    QQC2.Label { Layout.fillWidth: true; wrapMode: Text.Wrap; text: root.describe(modelData[0]); color: Theme.text; opacity: 0.7 }
                }
            }
        }
    }
}
