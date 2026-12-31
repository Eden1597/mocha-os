/*
 Mocha OS — selettore finestre Alt+Tab in vetro, coordinato con Mocha Menu e Hover.
 Miniature arrotondate in fila, la finestra scelta si solleva con bordo color accento.
*/
import QtQuick
import QtQuick.Layouts
import QtQuick.Effects
import org.kde.plasma.core as PlasmaCore
import org.kde.plasma.components as PC3
import org.kde.kwin as KWin
import org.kde.kirigami as Kirigami
import "Lingua.js" as Lingua

KWin.TabBoxSwitcher {
    id: tabBox

    readonly property color accent: Kirigami.Theme.highlightColor
    readonly property color fg: Kirigami.Theme.textColor

    Instantiator {
        active: tabBox.visible
        delegate: PlasmaCore.Dialog {
            location: PlasmaCore.Types.Floating
            visible: true
            flags: Qt.ToolTip | Qt.X11BypassWindowManagerHint
            x: tabBox.screenGeometry.x + Math.round((tabBox.screenGeometry.width - mainItem.width) / 2)
            y: tabBox.screenGeometry.y + Math.round((tabBox.screenGeometry.height - mainItem.height) / 2)

            mainItem: FocusScope {
                id: root
                focus: true

                readonly property real ratio: tabBox.screenGeometry.width / tabBox.screenGeometry.height
                readonly property int maxW: tabBox.screenGeometry.width * 0.88
                // la miniatura si rimpicciolisce se le finestre sono tante
                readonly property int cardW: Math.max(150, Math.min(260, Math.floor((maxW - 24) / Math.max(1, list.count)) - 14))
                readonly property int thumbH: Math.round(cardW / ratio)
                readonly property int cardH: thumbH + 62

                width: Math.min(maxW, Math.max(1, list.count) * (cardW + 14) + 24)
                height: cardH + 34

                // ingresso: dissolvenza + leggero ingrandimento
                opacity: 0
                scale: 0.94
                Component.onCompleted: intro.start()
                ParallelAnimation {
                    id: intro
                    NumberAnimation { target: root; property: "opacity"; to: 1; duration: 150; easing.type: Easing.OutCubic }
                    NumberAnimation { target: root; property: "scale"; to: 1; duration: 220; easing.type: Easing.OutBack; easing.overshoot: 1.1 }
                }

                ListView {
                    id: list
                    anchors.fill: parent
                    anchors.margins: 12
                    anchors.topMargin: 17
                    orientation: ListView.Horizontal
                    spacing: 14
                    focus: true
                    clip: false
                    model: tabBox.model
                    currentIndex: tabBox.currentIndex
                    keyNavigationWraps: true
                    highlightFollowsCurrentItem: true
                    highlightMoveDuration: 160
                    highlightMoveVelocity: -1
                    highlightRangeMode: ListView.ApplyRange
                    preferredHighlightBegin: width * 0.2
                    preferredHighlightEnd: width * 0.8
                    boundsBehavior: Flickable.StopAtBounds

                    highlight: Item {
                        z: 0
                        Rectangle {
                            anchors.fill: parent
                            anchors.margins: -5
                            radius: 20
                            color: Qt.alpha(tabBox.accent, 0.20)
                            border.width: 2
                            border.color: Qt.alpha(tabBox.accent, 0.85)
                        }
                    }

                    delegate: MouseArea {
                        id: card
                        width: root.cardW
                        height: root.cardH
                        z: 1
                        hoverEnabled: true
                        readonly property bool current: ListView.isCurrentItem
                        onClicked: tabBox.model.activate(index)

                        scale: current ? 1.0 : 0.94
                        opacity: current || containsMouse ? 1.0 : 0.72
                        Behavior on scale { NumberAnimation { duration: 180; easing.type: Easing.OutCubic } }
                        Behavior on opacity { NumberAnimation { duration: 180 } }

                        // miniatura con angoli arrotondati
                        Item {
                            id: thumbBox
                            anchors { top: parent.top; left: parent.left; right: parent.right; margins: 6 }
                            height: root.thumbH - 12
                            Rectangle {
                                anchors.fill: parent
                                radius: 14
                                color: Qt.rgba(1, 1, 1, 0.05)
                                border.width: 1
                                border.color: Qt.rgba(1, 1, 1, 0.08)
                            }
                            Item {
                                id: thumbSrc
                                anchors.fill: parent
                                visible: false
                                layer.enabled: true
                                KWin.WindowThumbnail {
                                    anchors.fill: parent
                                    wId: windowId
                                }
                            }
                            Rectangle {
                                id: thumbMask
                                anchors.fill: parent
                                radius: 14
                                visible: false
                                layer.enabled: true
                                layer.smooth: true
                            }
                            MultiEffect {
                                anchors.fill: parent
                                source: thumbSrc
                                maskEnabled: true
                                maskSource: thumbMask
                                maskThresholdMin: 0.5
                                maskSpreadAtMin: 1.0
                            }
                        }

                        // icona dell'app, appoggiata sul bordo della miniatura
                        Rectangle {
                            id: iconBadge
                            width: 44; height: 44; radius: 14
                            anchors.horizontalCenter: parent.horizontalCenter
                            anchors.verticalCenter: thumbBox.bottom
                            color: Qt.rgba(0.07, 0.07, 0.11, 0.85)
                            border.width: 1
                            border.color: card.current ? Qt.alpha(tabBox.accent, 0.9) : Qt.rgba(1, 1, 1, 0.12)
                            Kirigami.Icon {
                                anchors.centerIn: parent
                                width: 32; height: 32
                                source: model.icon
                            }
                        }

                        PC3.Label {
                            anchors { left: parent.left; right: parent.right; bottom: parent.bottom; margins: 6; bottomMargin: 2 }
                            height: 22
                            text: model.caption
                            textFormat: Text.PlainText
                            horizontalAlignment: Text.AlignHCenter
                            verticalAlignment: Text.AlignVCenter
                            elide: Text.ElideRight
                            color: tabBox.fg
                            font.weight: card.current ? Font.DemiBold : Font.Normal
                        }

                        // pulsante chiudi al passaggio del mouse
                        Rectangle {
                            visible: model.closeable && typeof tabBox.model.close !== "undefined" && (card.containsMouse || closeMa.containsMouse)
                            anchors { top: parent.top; right: parent.right; margins: 0 }
                            width: 26; height: 26; radius: 13
                            color: closeMa.containsMouse ? "#f38ba8" : Qt.rgba(0.07, 0.07, 0.11, 0.85)
                            border.width: 1; border.color: Qt.rgba(1, 1, 1, 0.15)
                            Kirigami.Icon { anchors.centerIn: parent; width: 14; height: 14; source: "window-close-symbolic"; isMask: true; color: closeMa.containsMouse ? "#1e1e2e" : tabBox.fg }
                            MouseArea { id: closeMa; anchors.fill: parent; hoverEnabled: true; onClicked: tabBox.model.close(index) }
                        }
                    }

                    onCurrentIndexChanged: tabBox.currentIndex = currentIndex
                }

                Kirigami.PlaceholderMessage {
                    anchors.centerIn: parent
                    width: parent.width - 20
                    icon.source: "edit-none"
                    text: Lingua.t("Nessuna finestra aperta")
                    visible: list.count === 0
                }

                Keys.onPressed: event => {
                    if (event.key === Qt.Key_Left) list.decrementCurrentIndex()
                    else if (event.key === Qt.Key_Right) list.incrementCurrentIndex()
                    else return
                    tabBox.currentIndex = list.currentIndex
                }
            }

            onSceneGraphError: () => {}
        }
    }
}
