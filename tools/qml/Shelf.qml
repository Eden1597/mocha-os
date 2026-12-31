import QtQuick
import QtQuick.Layouts
import org.kde.layershell as LayerShell
import Mocha
import "Lingua.js" as Lingua

// Scaffale: trascina file sul bordo destro dello schermo principale e restano li', in una pila di vetro.
// Poi li trascini dove servono (anche tutti insieme). Vuoto, e' solo una striscia invisibile di 6 px.
Window {
    id: shelf
    width: 300; height: 560
    color: "transparent"
    title: Lingua.t("Mocha scaffale")
    visible: true
    LayerShell.Window.scope: "mochaglass-shelf"
    LayerShell.Window.layer: LayerShell.Window.LayerTop
    LayerShell.Window.anchors: LayerShell.Window.AnchorRight
    LayerShell.Window.exclusionZone: -1
    LayerShell.Window.keyboardInteractivity: LayerShell.Window.KeyboardInteractivityNone

    property var items: api.shelf()
    property bool dragIn: false
    readonly property bool open: dragIn || hover.hovered || dragging > 0
    property int dragging: 0
    // encodeURI lascia stare # e ?: un file che li ha nel nome non arrivava a destinazione
    function indirizzo(p) { return "file://" + encodeURI(p).replace(/#/g, "%23").replace(/\?/g, "%3F") }
    readonly property int tabW: items.length ? 22 : 6
    Connections { target: api; function onShelfChanged() { shelf.items = api.shelf() } }
    // sul monitor principale; se si spegne, sul primo acceso, e poi torna al suo posto
    function relocate() {
        const names = Qt.application.screens.map(s => s.name)
        const name = names.indexOf(api.primaryScreen()) >= 0 ? api.primaryScreen() : names[0]
        for (const s of Qt.application.screens) if (s.name === name) {
            shelf.visible = false; shelf.screen = s; shelf.visible = true
        }
        mask()
    }
    Component.onCompleted: relocate()
    Connections { target: Qt.application; function onScreensChanged() { shelfRelocate.restart() } }
    Timer { id: shelfRelocate; interval: 900; onTriggered: shelf.relocate() }
    onOpenChanged: mask()
    onItemsChanged: mask()
    // solo la striscia (o la linguetta) riceve mouse e trascinamenti; aperto, tutto il pannello
    function mask() {
        if (open) api.setMask(shelf, 0, 0, width, height)
        else api.setMask(shelf, width - tabW, items.length ? height / 2 - 40 : 0, tabW, items.length ? 80 : height)
    }

    DropArea {
        anchors.fill: parent
        keys: ["text/uri-list"]
        onEntered: d => { shelf.dragIn = true; d.accept(Qt.CopyAction) }
        onExited: shelf.dragIn = false
        onDropped: d => { shelf.dragIn = false; if (d.hasUrls) { api.shelfAdd(d.urls); d.accept(Qt.CopyAction) } }
    }

    // linguetta con il numero di file (quando lo scaffale e' chiuso e non vuoto)
    Rectangle {
        visible: !shelf.open && shelf.items.length > 0
        anchors.right: parent.right; anchors.verticalCenter: parent.verticalCenter
        width: 22; height: 80; radius: 11
        color: Qt.rgba(0.07, 0.07, 0.11, 0.9); border.width: 1; border.color: Theme.alpha(Theme.accent, 0.6)
        Txt { anchors.centerIn: parent; text: shelf.items.length; size: 12; color: Theme.accent; font.weight: Font.Bold }
    }

    HoverHandler { id: hover }

    Glass {
        id: panel
        anchors.right: parent.right; anchors.rightMargin: shelf.open ? 10 : -width
        anchors.verticalCenter: parent.verticalCenter
        width: 270; height: Math.min(540, Math.max(200, col.implicitHeight + 40))
        radius: 26; opacityLevel: 0.94; padding: 18; ariaOmbra: 8
        opacity: shelf.open ? 1 : 0
        Behavior on anchors.rightMargin { NumberAnimation { duration: Theme.ms(240); easing.type: Easing.OutCubic } }
        Behavior on opacity { NumberAnimation { duration: Theme.ms(180) } }

        ColumnLayout {
            id: col
            anchors.fill: parent; spacing: 10
            RowLayout {
                Layout.fillWidth: true
                Txt { text: Lingua.t("Scaffale"); size: 16; font.weight: Font.Bold; Layout.fillWidth: true }
                Txt { id: svuota; visible: shelf.items.length > 0; text: sicuro ? Lingua.t("Sicuro?") : Lingua.t("Svuota"); size: 12; color: sicuro ? Theme.red : Theme.accent
                      property bool sicuro: false; property double chiesto: 0
                      Timer { id: ripensa; interval: 3000; onTriggered: svuota.sicuro = false }
                      MouseArea { anchors.fill: parent; anchors.margins: -8; cursorShape: Qt.PointingHandCursor
                                  onClicked: { if (!svuota.sicuro) { svuota.sicuro = true; svuota.chiesto = Date.now(); ripensa.restart() }
                                               else if (Date.now() - svuota.chiesto > 450) { svuota.sicuro = false; api.shelfClear() } } } }
            }
            Rectangle {   // zona di rilascio
                visible: shelf.items.length === 0 || shelf.dragIn
                Layout.fillWidth: true; Layout.preferredHeight: 110; radius: 16
                color: shelf.dragIn ? Theme.alpha(Theme.accent, 0.18) : Qt.rgba(1, 1, 1, 0.04)
                border.width: 2; border.color: Theme.alpha(Theme.accent, shelf.dragIn ? 0.8 : 0.3)
                ColumnLayout { anchors.centerIn: parent; spacing: 6
                    Ico { Layout.alignment: Qt.AlignHCenter; name: "go-down"; px: 26 }
                    Txt { Layout.alignment: Qt.AlignHCenter; text: Lingua.t("Lascia qui i file"); size: 13; alpha: 0.7 } }
            }
            ListView {
                id: list
                Layout.fillWidth: true; Layout.fillHeight: true
                Layout.preferredHeight: Math.min(contentHeight, 380)
                clip: true; spacing: 6
                model: shelf.items
                delegate: Rectangle {
                    id: row
                    required property var modelData
                    width: list.width; height: 52; radius: 16
                    color: rh.hovered ? Qt.rgba(1, 1, 1, 0.09) : Qt.rgba(1, 1, 1, 0.04)
                    HoverHandler { id: rh }
                    RowLayout {
                        anchors.fill: parent; anchors.leftMargin: 8; anchors.rightMargin: 8; spacing: 10
                        Item { Layout.preferredWidth: 36; Layout.preferredHeight: 36
                            Image { anchors.fill: parent; visible: row.modelData.thumb !== ""; asynchronous: true
                                    source: row.modelData.thumb ? "image://round/" + row.modelData.thumb : ""; sourceSize.width: 72; sourceSize.height: 72 }
                            Ico { anchors.centerIn: parent; visible: row.modelData.thumb === ""; name: row.modelData.icon; px: 30 } }
                        Txt { Layout.fillWidth: true; text: row.modelData.name; size: 13 }
                        Ico { visible: rh.hovered; name: "edit-delete-remove"; px: 16
                              MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: api.shelfRemove(row.modelData.path) } }
                    }
                    // trascinalo fuori: copia (o sposta, se lo decide l'app che lo riceve)
                    Item {
                        id: dragItem
                        anchors.fill: parent
                        Drag.active: dh.active
                        Drag.dragType: Drag.Automatic
                        Drag.supportedActions: Qt.CopyAction | Qt.MoveAction | Qt.LinkAction
                        Drag.mimeData: { "text/uri-list": shelf.indirizzo(row.modelData.path) + "\r\n" }
                        Drag.onDragStarted: shelf.dragging++
                        Drag.onDragFinished: a => { shelf.dragging = Math.max(0, shelf.dragging - 1)
                                                     if (a === Qt.MoveAction) api.shelfRemove(row.modelData.path) }
                    }
                    DragHandler { id: dh; target: null }
                    TapHandler { onDoubleTapped: Qt.openUrlExternally(shelf.indirizzo(row.modelData.path)) }
                }
            }
            Rectangle {   // trascina tutti insieme
                visible: shelf.items.length > 1
                Layout.fillWidth: true; Layout.preferredHeight: 40; radius: 20
                color: Theme.alpha(Theme.accent, allH.hovered ? 0.35 : 0.2)
                HoverHandler { id: allH }
                Txt { anchors.centerIn: parent; text: Lingua.t("Trascina tutti (%1)", shelf.items.length); size: 13; font.weight: Font.DemiBold }
                Item {
                    anchors.fill: parent
                    Drag.active: allDrag.active
                    Drag.dragType: Drag.Automatic
                    Drag.supportedActions: Qt.CopyAction | Qt.MoveAction
                    Drag.mimeData: { "text/uri-list": shelf.items.map(i => shelf.indirizzo(i.path)).join("\r\n") + "\r\n" }
                    Drag.onDragStarted: shelf.dragging++
                    Drag.onDragFinished: a => { shelf.dragging = Math.max(0, shelf.dragging - 1); if (a === Qt.MoveAction) api.shelfClear() }
                }
                DragHandler { id: allDrag; target: null }
            }
        }
    }
}
