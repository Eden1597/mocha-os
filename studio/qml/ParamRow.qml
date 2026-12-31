import QtQuick
import org.kde.kirigami as Kirigami
import QtQuick.Controls as QQC2
import QtQuick.Layouts
import "ColorPresets.js" as CP
import Mocha
import "Lingua.js" as Lingua

// Una riga di regolazione, scelta in base al tipo del parametro dello schema.
ColumnLayout {
    id: row
    spacing: 2
    property var p
    signal pickColor(var p)
    readonly property var val: studio.vals[p.id]
    readonly property bool changed: JSON.stringify(val) !== JSON.stringify(p["default"])
    readonly property color accent: win.accentNow
    function fmt(x) {
        const u = p.unit || "", unita = /^[a-z]/i.test(u) ? " " + u : u      // «60 min», ma «50%» e «1,2×»
        if (p.type === "int") return Math.round(x) + unita
        const dec = p.step < 0.01 ? 3 : p.step < 0.1 ? 2 : 1
        return Number(x).toFixed(dec).replace(".", ",") + unita
    }

  RowLayout {
    Layout.fillWidth: true
    spacing: 12
    Layout.preferredHeight: 40


    QQC2.Label {
        id: nome
        Layout.preferredWidth: win.stretta ? 170 : 260
        Layout.fillWidth: p.type === "bool"      // accanto a un interruttore c'è posto: niente testi tagliati
        Layout.alignment: Qt.AlignVCenter
        text: p.label
        color: Theme.text
        elide: Text.ElideRight
        font.weight: row.changed ? Font.DemiBold : Font.Normal
        QQC2.ToolTip.text: p.help || p.label
        QQC2.ToolTip.visible: lma.containsMouse && (!!p.help || nome.truncated)
        QQC2.ToolTip.delay: 600
        MouseArea { id: lma; anchors.fill: parent; hoverEnabled: true; acceptedButtons: Qt.NoButton }
    }

    // ---- il controllo giusto per il tipo: si crea solo quello (prima c'erano tutti, nascosti: Studio era lento)
    Loader {
        Layout.fillWidth: row.p.type !== "bool"
        Layout.alignment: Qt.AlignVCenter
        sourceComponent: ({ "int": numC, "number": numC, "bool": boolC, "choice": choiceC, "font": fontC,
                            "place": placeC, "text": textC, "color": colorC })[row.p.type] || null
    }
    Component {
        id: numC
        RowLayout {
            spacing: 12
            QQC2.Slider {
                Accessible.name: row.p.label
                id: slider
                Layout.fillWidth: true
                from: row.p.min ?? 0; to: row.p.max ?? 1
                readonly property real st: row.p.step ?? (row.p.type === "int" ? 1 : 0.01)
                Binding on value { when: !slider.pressed; value: Number(row.val ?? 0) }
                onMoved: studio.set(row.p.id, row.p.type === "int" ? Math.round(value) : Number((Math.round(value / st) * st).toFixed(4)))
                onPressedChanged: if (!pressed) studio.release()
            }
            QQC2.TextField {
                Accessible.name: row.p.label
                Layout.preferredWidth: 96
                horizontalAlignment: Text.AlignRight
                color: Theme.text
                text: row.fmt(slider.pressed ? slider.value : (row.val ?? 0))
                onEditingFinished: {
                    const n = parseFloat(text.replace(",", ".").replace(/[^0-9.\-]/g, ""))
                    if (!isNaN(n)) { studio.set(row.p.id, Math.max(row.p.min, Math.min(row.p.max, row.p.type === "int" ? Math.round(n) : n))); studio.release() }
                }
            }
        }
    }
    Component {
        id: boolC
        RowLayout {
            Item { Layout.fillWidth: true }
            QQC2.Switch { Accessible.name: row.p.label; checked: !!row.val; onToggled: { studio.set(row.p.id, checked); studio.release() } }
        }
    }
    Component {
        id: choiceC
        QQC2.ComboBox {
            Accessible.name: row.p.label
            model: row.p.choices.map(c => c[1])
            currentIndex: row.p.choices.findIndex(c => c[0] === row.val)
            onActivated: i => { studio.set(row.p.id, row.p.choices[i][0]); studio.release() }
        }
    }
    Component {
        id: fontC
        QQC2.ComboBox {
            Accessible.name: row.p.label
            id: fontBox
            model: studio.fonts
            currentIndex: studio.fonts.indexOf(row.val)
            displayText: row.val ?? ""
            font.family: row.val ?? ""
            onActivated: i => { studio.set(row.p.id, studio.fonts[i]); studio.release() }
            delegate: QQC2.ItemDelegate {
                required property string modelData
                required property int index
                width: ListView.view ? ListView.view.width : fontBox.width
                Component.onCompleted: if ("scelta" in this) scelta = Qt.binding(() => fontBox.currentIndex === index)
                text: modelData
                font.family: modelData
                highlighted: fontBox.highlightedIndex === index
            }
        }
    }
    // citta' con suggerimenti (meteo): il valore e' "Nome, Regione, Paese|lat|lon"
    Component {
        id: placeC
        QQC2.TextField {
            Accessible.name: row.p.label
            id: placeField
            placeholderText: Lingua.t("Scrivi una città…")
            text: String(row.val ?? "").split("|")[0]
            onTextEdited: placeTimer.restart()
            onEditingFinished: if (text === "") { studio.set(row.p.id, ""); studio.release() }
            Timer { id: placeTimer; interval: 400; onTriggered: { places.search(placeField.text); placePop.open() } }
            QQC2.BusyIndicator { anchors.right: parent.right; anchors.verticalCenter: parent.verticalCenter; height: parent.height - 8; width: height
                                 running: placePop.opened && places.busy; visible: running }
            QQC2.Popup {
                id: placePop
                y: placeField.height + 2; width: placeField.width
                padding: 4
                visible: opened && (places.busy || places.results.length > 0 || placeField.text.length >= 2)
                contentItem: Column {
                    Repeater {
                        model: places.results
                        QQC2.ItemDelegate {
                            required property var modelData
                            width: placePop.width - 8
                            text: modelData.label
                            onClicked: { studio.set(row.p.id, modelData.value); studio.release(); placePop.close() }
                        }
                    }
                    QQC2.Label { visible: !places.busy && places.results.length === 0; padding: 8; opacity: 0.6; text: Lingua.t("Nessuna città trovata") }
                }
            }
        }
    }
    Component {
        id: textC
        QQC2.TextField {
            Accessible.name: row.p.label
            text: row.val ?? ""
            onEditingFinished: if (text !== row.val) { studio.set(row.p.id, text); studio.release() }
        }
    }
    Component {
        id: colorC
        RowLayout {
            Item { Layout.fillWidth: true }
            QQC2.Button {
                text: Lingua.t("Scegli…"); flat: true; Accessible.name: Lingua.t("Scegli un colore: %1", row.p.label)
                onClicked: row.pickColor(row.p)
                QQC2.ToolTip.text: Lingua.t("Scegli un colore qualsiasi, anche con la trasparenza (attuale: %1)", String(row.val).toUpperCase())
                QQC2.ToolTip.visible: hovered
            }
            Rectangle {
                width: 52; height: 30; radius: 15
                color: row.val
                border.width: 1; border.color: Qt.rgba(1, 1, 1, 0.25)
                MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: row.pickColor(row.p) }
            }
        }
    }
    // ---- ripristino del singolo valore
    QQC2.ToolButton {
        icon.name: "edit-undo"; Accessible.name: Lingua.t("Torna a Mocha OS: %1", row.p.label)
        opacity: row.changed ? 1 : 0
        enabled: row.changed
        onClicked: studio.reset([p.id])
        QQC2.ToolTip.text: Lingua.t("Torna a Mocha OS"); QQC2.ToolTip.visible: hovered
    }
  }
    // ---- colore: preset con nome + "Scegli…"
    Loader {
        active: row.p.type === "color"
        visible: active
        Layout.fillWidth: true
        sourceComponent: chipsC
    }
    Component { id: chipsC
    Flow {
        id: chips
        Layout.fillWidth: true
        Layout.leftMargin: 12
        Layout.bottomMargin: 6
        spacing: 6
        // per gli sfondi (predefinito scuro) i preset sono tinte scure
        readonly property bool dark: p.type === "color" && CP.luminance(p["default"]) < 0.3
        Repeater {
            model: row.p.type === "color" ? CP.NAMES : []
            Rectangle {
                id: chip
                required property string modelData
                readonly property string c: CP.presetColor(modelData, row.val, chips.dark, row.accent)
                readonly property bool cur: String(row.val).toLowerCase() === c.toLowerCase()
                width: 22; height: 22; radius: 11
                color: "#" + c.slice(-6)
                border.width: cur ? 2 : 1
                border.color: cur ? "#ffffff" : Qt.rgba(1, 1, 1, chips.dark ? 0.35 : 0.18)
                scale: cma.containsMouse ? 1.15 : 1
                Behavior on scale { NumberAnimation { duration: 120 * Kirigami.Units.longDuration / 250; easing.type: Easing.OutCubic } }
                Text {  // l'accento ha un segno, così si distingue
                    visible: chip.modelData === "accento"
                    anchors.centerIn: parent; text: "A"; font.pixelSize: 12; font.bold: true
                    color: chips.dark ? Theme.text : Theme.crust
                }
                MouseArea { id: cma; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                            onClicked: { studio.set(row.p.id, chip.c); studio.release() } }
                QQC2.ToolTip.text: CP.LABELS[modelData] + (chips.dark ? Lingua.t(" (scuro)") : "")
                QQC2.ToolTip.visible: cma.containsMouse
                QQC2.ToolTip.delay: 300
            }
        }
    }
    }
}
