import QtQuick
import QtQuick.Layouts
import org.kde.plasma.plasmoid
import org.kde.plasma.core as PlasmaCore
import org.kde.kirigami as Kirigami
import org.kde.plasma.plasma5support as P5Support
import "common"
import "Lingua.js" as Lingua

// Meta+/ — tutte le scorciatoie di questo PC in un pannello di vetro al centro dello schermo.
// Nel pannello occupa 1px ed e' invisibile (come Mocha Hover): la scorciatoia globale lo "espande".
PlasmoidItem {
    id: root
    Accent { id: acc }
    readonly property string codeDir: Qt.resolvedUrl("../code/").toString().replace("file://", "")
    property var keysInfo: ({ sections: [], conflicts: [] })
    property var scr: null
    readonly property var columns: {
        const cols = [[], [], []], h = [0, 0, 0]
        for (const sct of (root.keysInfo.sections || [])) {
            const i = h.indexOf(Math.min(...h))
            cols[i].push(sct); h[i] += sct.items.length + 2
        }
        return cols
    }

    preferredRepresentation: compactRepresentation
    toolTipMainText: Lingua.t("Scorciatoie")
    toolTipSubText: "Windows + /"
    compactRepresentation: Item { Layout.minimumWidth: 1; Layout.preferredWidth: 1; Layout.maximumWidth: 1 }
    fullRepresentation: Item {}
    onExpandedChanged: if (root.expanded) { root.expanded = false; toggle() }

    P5Support.DataSource {
        id: exec; engine: "executable"
        onNewData: (s, d) => {
            disconnectSource(s)
            const out = d["stdout"] || ""
            if (s.indexOf("keys.py") >= 0) { try { root.keysInfo = JSON.parse(out) } catch (e) {} }
            else root.place(out)
        }
    }
    function toggle() {
        if (win.visible) { win.visible = false; return }
        exec.connectSource("python3 '" + codeDir + "keys.py' #" + Date.now())
        exec.connectSource("gdbus call --session --dest org.kde.KWin --object-path /KWin --method org.kde.KWin.activeOutputName #" + Date.now())
    }
    function place(out) {
        const m = out.match(/'([^']+)'/)
        let s = Qt.application.screens[0]
        for (let i = 0; i < Qt.application.screens.length; i++)
            if (m && Qt.application.screens[i].name === m[1]) s = Qt.application.screens[i]
        root.scr = s
        center()
        win.visible = true
        win.requestActivate()
        content.forceActiveFocus()
    }
    function center() {
        if (!scr) return
        const w = win.width > 0 ? win.width : content.width + win.margins.left + win.margins.right
        const h = win.height > 0 ? win.height : content.height + win.margins.top + win.margins.bottom
        win.x = scr.virtualX + Math.round((scr.width - w) / 2)
        win.y = scr.virtualY + Math.max(40, Math.round((scr.height - h) / 2))
    }

    component Cap: Rectangle {
        property string t
        implicitWidth: Math.max(26, lbl.implicitWidth + 14); implicitHeight: 24; radius: 7
        color: Qt.rgba(1, 1, 1, 0.09); border.width: 1; border.color: Qt.rgba(1, 1, 1, 0.12)
        Rectangle { anchors.bottom: parent.bottom; anchors.horizontalCenter: parent.horizontalCenter; width: parent.width - 6; height: 2; radius: 1; color: Qt.rgba(0, 0, 0, 0.25) }
        Txt { id: lbl; anchors.centerIn: parent; text: parent.t; size: 12; font.weight: Font.DemiBold }
    }
    component Combo: Row {
        property var parts: []
        spacing: 4
        Repeater { model: parent.parts; Cap { required property string modelData; t: modelData } }
    }

    PlasmaCore.Dialog {
        id: win
        title: Lingua.t("Mocha OS: scorciatoie")
        location: PlasmaCore.Types.Floating
        type: PlasmaCore.Dialog.Normal
        flags: Qt.WindowStaysOnTopHint | Qt.FramelessWindowHint
        hideOnWindowDeactivate: true
        visible: false
        onWidthChanged: if (visible) root.center()
        onHeightChanged: if (visible) root.center()

        mainItem: FocusScope {
            id: content
            width: Math.min(1180, (root.scr ? root.scr.width : 1600) - 160)
            height: body.implicitHeight + 48
            Keys.onPressed: e => { if (e.key !== Qt.Key_Meta && e.key !== Qt.Key_Super_L) win.visible = false }
            MouseArea { anchors.fill: parent; onClicked: win.visible = false }

            ColumnLayout {
                id: body
                anchors { left: parent.left; right: parent.right; top: parent.top; margins: 24 }
                spacing: 18
                RowLayout {
                    Layout.fillWidth: true
                    Txt { text: Lingua.t("Scorciatoie da tastiera"); display: true; size: 26; font.weight: Font.DemiBold }
                    Item { Layout.fillWidth: true }
                    Txt { text: Lingua.t("Premi un tasto qualsiasi per chiudere"); size: 12; alpha: 0.6 }
                }
                // conflitti
                Rectangle {
                    visible: (root.keysInfo.conflicts || []).length > 0
                    Layout.fillWidth: true
                    implicitHeight: conf.implicitHeight + 20; radius: 14
                    color: Qt.rgba(0.98, 0.70, 0.53, 0.12); border.color: Qt.rgba(0.98, 0.70, 0.53, 0.4)
                    ColumnLayout {
                        id: conf
                        anchors { left: parent.left; right: parent.right; top: parent.top; margins: 10 }
                        spacing: 6
                        Txt { text: Lingua.t("Combinazioni usate due volte: vince una sola azione"); color: "#fab387"; size: 12.5; font.weight: Font.Bold }
                        Repeater {
                            model: (root.keysInfo.conflicts || [])
                            RowLayout {
                                required property var modelData
                                spacing: 10
                                Combo { parts: modelData.keys }
                                Txt { text: modelData.actions.join("  ·  "); size: 12.5; alpha: 0.85 }
                            }
                        }
                    }
                }
                // sezioni in tre colonne "a bacheca": ogni sezione va nella colonna piu' corta
                RowLayout {
                    Layout.fillWidth: true
                    spacing: 18
                    Repeater {
                        model: root.columns
                        ColumnLayout {
                            id: colN
                            required property var modelData
                            Layout.fillWidth: true; Layout.preferredWidth: 1
                            Layout.alignment: Qt.AlignTop
                            spacing: 18
                            Repeater {
                                model: colN.modelData
                                Rectangle {
                                    id: sec
                                    required property var modelData
                                    Layout.fillWidth: true
                                    implicitHeight: col.implicitHeight + 28; radius: 18
                                    color: Qt.tint("#22181825", Qt.alpha(acc.color, 0.06)); border.color: Qt.rgba(1, 1, 1, 0.07)
                                    ColumnLayout {
                                        id: col
                                        anchors { left: parent.left; right: parent.right; top: parent.top; margins: 14 }
                                        spacing: 8
                                        Txt { text: sec.modelData.title.toUpperCase(); color: acc.color; size: 12; font.weight: Font.Bold; font.letterSpacing: 1 }
                                        Repeater {
                                            model: sec.modelData.items
                                            RowLayout {
                                                required property var modelData
                                                Layout.fillWidth: true; spacing: 8
                                                Txt { Layout.fillWidth: true; text: modelData.label; size: 13; alpha: 0.9 }
                                                Combo { parts: modelData.keys[0] }
                                            }
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
            }
        }
    }
}
