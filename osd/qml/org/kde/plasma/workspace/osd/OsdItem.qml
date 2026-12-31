/*
    Mocha OS: indicatore di volume, luminosita' e simili come pillola compatta.
    Stessa interfaccia dell'OsdItem di Plasma (timeout, osdValue, osdMaxValue, osdAdditionalText, icon,
    showingProgress). Icona nell'accento dentro un cerchio tenue, barra sottile con riempimento animato,
    percentuale a destra; oltre il 100% la barra diventa gialla, oltre il 125% rossa, come in Plasma.
    Originale: SPDX-FileCopyrightText 2014 Martin Klapetek, 2019 Kai Uwe Broulik - GPL-2.0-or-later
*/
import QtQuick
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import "Lingua.js" as Lingua

RowLayout {
    id: root
    property int timeout: 1800
    property var osdValue
    property int osdMaxValue: 100
    property string osdAdditionalText: ""
    property string icon
    property bool showingProgress: false

    readonly property color acc: Kirigami.Theme.focusColor
    readonly property real value: Number(root.osdValue) || 0
    readonly property color barColor: value <= 100 ? acc
                                    : value <= 125 ? Kirigami.Theme.neutralTextColor
                                    : Kirigami.Theme.negativeTextColor

    // l'icona si tinge d'accento: quelle disegnate su un fondo pieno diventerebbero un quadratino
    readonly property var aTratto: ({
        "knotes": "note", "edit-paste": "edit-paste-symbolic", "window-duplicate": "view-restore-symbolic",
        "application-pdf": "x-office-document-symbolic", "accessories-dictionary": "accessories-dictionary-symbolic",
        "preferences-desktop-notification-bell": "alarm-symbolic", "view-history": "preferences-system-time-symbolic" })

    // questi testi arrivano da script di KWin, che non sanno la lingua: si traducono qui
    function testo(t) {
        const inizio = root.icon === "window-pin" ? Lingua.t("Sempre in primo piano: ") : root.icon === "window-unpin" ? Lingua.t("Non più fissata: ") : "";
        if (inizio !== "" && t.includes(": ")) return inizio + t.slice(t.indexOf(": ") + 2);
        if (root.icon === "window-restore" && t.startsWith("Finestre")) return Lingua.t("Finestre di nuovo al loro posto");
        if (root.icon === "window-minimize" && t.startsWith("Solo")) return Lingua.t("Solo questa finestra · scuoti di nuovo per riavere le altre");
        return t;
    }

    function formatPercent(number) { return i18nc("Percentage value", "%1%", number); }

    spacing: 14
    implicitHeight: 40

    Rectangle {   // icona in un cerchio tenue dell'accento
        Layout.preferredWidth: 36; Layout.preferredHeight: 36
        Layout.leftMargin: 2
        Layout.alignment: Qt.AlignVCenter
        radius: 18
        color: Qt.rgba(root.acc.r, root.acc.g, root.acc.b, 0.18)
        visible: iconItem.valid
        Kirigami.Icon {
            id: iconItem
            anchors.centerIn: parent
            width: 20; height: 20
            source: (root.aTratto[root.icon] || root.icon) + (Application.layoutDirection === Qt.RightToLeft ? "-rtl" : "")
            color: root.acc
            isMask: true
        }
    }

    Text {   // testo (es. "Microfono disattivato") quando non c'e' una barra, o sopra la barra
        Layout.fillWidth: true
        Layout.alignment: Qt.AlignVCenter
        Layout.rightMargin: 6
        visible: !root.showingProgress
        text: root.testo((root.osdValue ?? "") + "")
        color: Kirigami.Theme.textColor
        font.pixelSize: 15; font.weight: Font.DemiBold
        elide: Text.ElideRight
        horizontalAlignment: Text.AlignHCenter
    }

    ColumnLayout {
        visible: root.showingProgress
        Layout.fillWidth: true
        Layout.alignment: Qt.AlignVCenter
        spacing: 5
        Text {
            visible: root.osdAdditionalText !== ""
            text: root.osdAdditionalText
            color: Kirigami.Theme.disabledTextColor
            font.pixelSize: 11
            elide: Text.ElideRight
            Layout.fillWidth: true
        }
        Item {   // barra
            Layout.fillWidth: true
            Layout.preferredWidth: 190
            implicitHeight: 6
            Rectangle { anchors.fill: parent; radius: 3; color: Qt.rgba(1, 1, 1, 0.10) }
            Rectangle {
                height: parent.height; radius: 3
                width: Math.max(height, parent.width * Math.min(1, root.value / Math.max(1, root.osdMaxValue)))
                visible: root.value > 0
                color: root.barColor
                Behavior on width { NumberAnimation { duration: 180 * Kirigami.Units.longDuration / 250; easing.type: Easing.OutCubic } }
                Behavior on color { ColorAnimation { duration: 180 * Kirigami.Units.longDuration / 250 } }
            }
        }
    }

    TextMetrics { id: widest; text: root.formatPercent(root.osdMaxValue); font: pct.font }
    Text {
        id: pct
        visible: root.showingProgress
        Layout.preferredWidth: Math.ceil(widest.advanceWidth)
        Layout.rightMargin: 4
        Layout.alignment: Qt.AlignVCenter
        horizontalAlignment: Text.AlignRight
        text: root.formatPercent(Math.round(root.value))
        color: root.value <= 100 ? Kirigami.Theme.textColor : root.barColor
        font.pixelSize: 14; font.weight: Font.DemiBold
        font.features: { "tnum": 1 }
    }
}
