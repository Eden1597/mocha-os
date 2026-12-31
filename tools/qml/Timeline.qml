import QtQuick
import QtQuick.Layouts
import org.kde.layershell as LayerShell
import Mocha
import "Lingua.js" as Lingua

// Dove eravamo (Meta+Z): la giornata su una linea del tempo di vetro.
// Corsie: app usate, file aperti, musica, note. Passa sopra per l'ora; clic su un'ora per vedere quel momento
// e riaprirlo. In basso le sessioni con nome. Frecce sinistra/destra: giorno prima/dopo. Esc chiude.
Window {
    id: win
    width: Math.min(1480, Screen.width > 0 ? Screen.width - 24 : 1480); height: 640     // sui portatili non esce dallo schermo
    color: "transparent"
    title: Lingua.t("Dove eravamo")
    LayerShell.Window.scope: "mochaglass-timeline"
    LayerShell.Window.wantsToBeOnActiveScreen: true
    LayerShell.Window.layer: LayerShell.Window.LayerOverlay
    LayerShell.Window.anchors: LayerShell.Window.AnchorNone
    LayerShell.Window.exclusionZone: -1
    LayerShell.Window.keyboardInteractivity: LayerShell.Window.KeyboardInteractivityExclusive
    Component.onCompleted: { visible = true; keys.forceActiveFocus() }

    property int offset: 0
    property var d: api.day(0)
    property var sel: null          // {a, b, m: {apps, files}}
    property var sess: api.sessions()
    readonly property real span: (d.to - d.from) * 3600
    readonly property real t0: d.dayStart + d.from * 3600
    function xOf(t) { return lanes.width * Math.max(0, Math.min(1, (t - t0) / span)) }
    function tOf(x) { return t0 + span * Math.max(0, Math.min(1, x / lanes.width)) }
    function hhmm(t) { const z = new Date(t * 1000); return Qt.formatTime(z, "HH:mm") }
    function go(o) { if (o < 0) return; offset = o; d = api.day(o); sel = null }
    function pick(t) {
        const a = Math.floor((t - d.dayStart) / 3600) * 3600 + d.dayStart
        sel = { a: a, b: a + 3600, m: api.moment(offset, a, a + 3600) }
    }

    // col fuoco su un pulsante (Tab) i tasti non passano da `keys`
    Shortcut { sequence: "Escape"; enabled: !keys.activeFocus && !nameIn.activeFocus; onActivated: { if (win.sel) { win.sel = null; keys.forceActiveFocus() } else Qt.quit() } }
    Item {
        id: keys
        focus: true
        Keys.onEscapePressed: win.sel ? win.sel = null : Qt.quit()
        Keys.onLeftPressed: win.go(win.offset + 1)
        Keys.onRightPressed: win.go(win.offset - 1)
    }

    Glass {
        id: card
        anchors.fill: parent; anchors.margins: 12
        radius: 32; opacityLevel: 0.95; padding: 26
        scale: 0.96; opacity: 0
        Component.onCompleted: { scale = 1; opacity = 1 }
        Behavior on scale { NumberAnimation { duration: Theme.ms(300); easing.type: Easing.OutCubic } }
        Behavior on opacity { NumberAnimation { duration: Theme.ms(180) } }

        ColumnLayout {
            anchors.fill: parent; spacing: 16

            // ---- intestazione
            Testata {
                icona: "mochaglass-dove"; titolo: Lingua.t("Dove eravamo")
                sotto: win.d.label + (win.d.total ? Lingua.t(" · %1 davanti allo schermo", win.d.total) : "")
                onChiudi: Qt.quit()
                Btn { text: "◀"; onClicked: win.go(win.offset + 1); visible: win.offset < 27 }
                Btn { text: win.offset === 0 ? Lingua.t("Oggi") : Lingua.t("Torna a oggi"); selected: win.offset === 0; onClicked: win.go(0) }
                Btn { text: "▶"; onClicked: win.go(win.offset - 1); visible: win.offset > 0 }
            }

            // ---- linea del tempo
            RowLayout {
                Layout.fillWidth: true; Layout.fillHeight: true; spacing: 16
                ColumnLayout {      // nomi delle corsie
                    Layout.preferredWidth: 70; Layout.fillHeight: true; spacing: 0
                    Item { Layout.preferredHeight: 26 }
                    Repeater {
                        model: [[Lingua.t("App"), 92], [Lingua.t("File"), 64], [Lingua.t("Musica"), 44], [Lingua.t("Note"), 44]]
                        Txt { Layout.preferredHeight: modelData[1]; verticalAlignment: Text.AlignVCenter
                              text: modelData[0]; size: 12; alpha: 0.6; font.capitalization: Font.AllUppercase; font.letterSpacing: 1 }
                    }
                    Item { Layout.fillHeight: true }
                }
                Item {
                    id: lanes
                    Layout.fillWidth: true; Layout.fillHeight: true

                    // ore
                    Repeater {
                        model: win.d.to - win.d.from + 1
                        Item {
                            x: lanes.width * index / (win.d.to - win.d.from); height: lanes.height
                            Rectangle { width: 1; height: parent.height - 4; y: 24; color: Qt.rgba(1, 1, 1, index % 2 ? 0.04 : 0.08) }
                            Txt { y: 0; x: -width / 2; text: (win.d.from + index) + ":00"; size: 12; alpha: 0.6
                                  visible: index < win.d.to - win.d.from || index === 0 }
                        }
                    }
                    // ora selezionata
                    Rectangle {
                        visible: win.sel !== null
                        x: win.sel ? win.xOf(win.sel.a) : 0; y: 24
                        width: win.sel ? win.xOf(win.sel.b) - win.xOf(win.sel.a) : 0; height: 244
                        radius: 12; color: Theme.alpha(Theme.accent, 0.12); border.width: 1; border.color: Theme.alpha(Theme.accent, 0.5)
                        Behavior on x { NumberAnimation { duration: Theme.ms(180); easing.type: Easing.OutCubic } }
                    }
                    // adesso
                    Rectangle {
                        visible: win.offset === 0
                        x: win.xOf(Date.now() / 1000); y: 20; width: 2; height: 252; radius: 1; color: Theme.accent
                        Rectangle { anchors.horizontalCenter: parent.horizontalCenter; y: -3; width: 8; height: 8; radius: 4; color: Theme.accent }
                    }

                    // corsia app
                    Item {
                        id: appLane
                        y: 28; width: parent.width; height: 84
                        Rectangle { anchors.fill: parent; radius: 16; color: Qt.rgba(1, 1, 1, 0.03) }
                        Repeater {
                            model: win.d.segments
                            Rectangle {
                                required property var modelData
                                x: win.xOf(modelData.start); y: 8
                                width: Math.max(4, win.xOf(modelData.end) - x); height: 68
                                radius: Math.min(12, width / 2)
                                color: Theme.alpha(Qt.lighter(modelData.color, 1.0), hov.acceso ? 0.55 : 0.32)
                                border.width: 1; border.color: Theme.alpha(Qt.lighter(modelData.color, 1.0), 0.6)
                                Ico { visible: parent.width > 34; anchors.centerIn: parent; name: modelData.icon; px: 26 }
                                Tocca { id: hov; nome: modelData.name + ", " + win.hhmm(modelData.start); anchors.fill: parent
                                    onClicked: win.pick((modelData.start + modelData.end) / 2) }
                                ToolTipGlass { show: hov.acceso; text: modelData.name + " · " + win.hhmm(modelData.start) + "–" + win.hhmm(modelData.end) }
                            }
                        }
                        Txt { anchors.centerIn: parent; visible: win.d.segments.length === 0; size: 13; alpha: 0.6
                              text: win.d.offset === 0 ? Lingua.t("Da oggi Mocha OS tiene il filo della giornata: torna qui più tardi") : Lingua.t("Nessuna app registrata in questo giorno") }
                    }
                    // corsia file
                    Item {
                        y: 120; width: parent.width; height: 56
                        Rectangle { anchors.fill: parent; radius: 16; color: Qt.rgba(1, 1, 1, 0.03) }
                        Repeater {
                            model: win.d.files
                            Rectangle {
                                required property var modelData
                                required property int index
                                x: win.xOf(modelData.t) - 18; y: 10 + (index % 2) * 4
                                width: 36; height: 36; radius: 12
                                color: fh.acceso ? Theme.alpha(Theme.accent, 0.3) : Qt.rgba(1, 1, 1, 0.07)
                                Ico { anchors.centerIn: parent; name: modelData.icon; px: 22 }
                                Tocca { id: fh; nome: modelData.name; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                                    onClicked: api.open(modelData.path) }
                                ToolTipGlass { show: fh.acceso; text: modelData.name + " · " + win.hhmm(modelData.t) }
                            }
                        }
                    }
                    // corsia musica
                    Item {
                        y: 184; width: parent.width; height: 40
                        Rectangle { anchors.fill: parent; radius: 12; color: Qt.rgba(1, 1, 1, 0.03) }
                        Repeater {
                            model: win.d.music
                            Rectangle {
                                required property var modelData
                                x: win.xOf(modelData.t) - 13; y: 7; width: 26; height: 26; radius: 13
                                color: Theme.alpha(Theme.accent, 0.25)
                                Image { anchors.fill: parent; anchors.margins: 1; visible: modelData.art !== ""
                                        source: modelData.art ? "image://round/" + modelData.art.replace("file://", "") : ""
                                        sourceSize.width: 52; sourceSize.height: 52 }
                                Ico { anchors.centerIn: parent; visible: modelData.art === ""; name: "audio-x-generic"; px: 14 }
                                MouseArea { id: mh; anchors.fill: parent; hoverEnabled: true }
                                ToolTipGlass { show: mh.containsMouse; text: modelData.title + (modelData.artist ? " — " + modelData.artist : "") + " · " + win.hhmm(modelData.t) }
                            }
                        }
                    }
                    // corsia note
                    Item {
                        y: 228; width: parent.width; height: 40
                        Rectangle { anchors.fill: parent; radius: 12; color: Qt.rgba(1, 1, 1, 0.03) }
                        Repeater {
                            model: win.d.notes
                            Rectangle {
                                required property var modelData
                                x: win.xOf(modelData.t) - 12; y: 8; width: 24; height: 24; radius: 7
                                color: Theme.alpha(Theme.yellow, modelData.done ? 0.15 : 0.35)
                                Ico { anchors.centerIn: parent; name: "note"; px: 14 }
                                MouseArea { id: nh; anchors.fill: parent; hoverEnabled: true }
                                ToolTipGlass { show: nh.containsMouse; text: modelData.text + " · " + win.hhmm(modelData.t) }
                            }
                        }
                    }
                    // passaggio del mouse: linea con l'ora
                    MouseArea {
                        id: scrub
                        y: 24; width: parent.width; height: 248
                        hoverEnabled: true; z: -1
                        onClicked: m => win.pick(win.tOf(m.x))
                    }
                    Rectangle {
                        visible: scrub.containsMouse || appHoverAny
                        property bool appHoverAny: false
                        x: scrub.mouseX; y: 22; width: 1; height: 250; color: Qt.rgba(1, 1, 1, 0.35)
                        Txt { y: 252; x: -width / 2; text: win.hhmm(win.tOf(scrub.mouseX)); size: 12 }
                    }
                }
            }

            // ---- il momento scelto
            Rectangle {
                Layout.fillWidth: true; Layout.preferredHeight: 92
                radius: 20; color: Qt.rgba(1, 1, 1, 0.05)
                RowLayout {
                    anchors.fill: parent; anchors.margins: 16; spacing: 14
                    visible: win.sel !== null
                    ColumnLayout {
                        spacing: 2
                        Txt { text: win.sel ? win.hhmm(win.sel.a) + "–" + win.hhmm(win.sel.b) : ""; size: 16; font.weight: Font.Bold }
                        Txt { text: win.sel && (win.sel.m.apps.length || win.sel.m.files.length) ? Lingua.t("Stavi usando") : Lingua.t("Niente di registrato"); size: 12; alpha: 0.6 }
                    }
                    Flow {
                        Layout.fillWidth: true; spacing: 8
                        Repeater {
                            model: win.sel ? win.sel.m.apps.slice(0, 6) : []
                            Rectangle { implicitHeight: 36; implicitWidth: ar.implicitWidth + 20; radius: 18; color: Qt.rgba(1, 1, 1, 0.07)
                                Row { id: ar; anchors.centerIn: parent; spacing: 6
                                    Ico { name: modelData.icon; px: 18; anchors.verticalCenter: parent.verticalCenter }
                                    Txt { text: modelData.name; size: 13; anchors.verticalCenter: parent.verticalCenter } } }
                        }
                        Repeater {
                            model: win.sel ? win.sel.m.files.slice(0, 5) : []
                            Rectangle { implicitHeight: 36; implicitWidth: Math.min(220, fr.implicitWidth + 20); radius: 18
                                color: Theme.alpha(Theme.accent, 0.12)
                                Row { id: fr; anchors.centerIn: parent; spacing: 6
                                    Ico { name: modelData.icon; px: 18; anchors.verticalCenter: parent.verticalCenter }
                                    Txt { text: modelData.name; size: 13; width: Math.min(implicitWidth, 170); anchors.verticalCenter: parent.verticalCenter } }
                                Tocca { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: api.open(modelData.path) } }
                        }
                    }
                    Btn {
                        visible: win.sel && (win.sel.m.apps.length || win.sel.m.files.length)
                        primary: true; icon: "view-history"; text: Lingua.t("Riapri questo momento")
                        onClicked: { api.reopen(win.offset, win.sel.a, win.sel.b, win.sel.m.apps.map(a => a.app), win.sel.m.files.map(f => f.path)); Qt.quit() }
                    }
                }
                Txt { anchors.centerIn: parent; visible: win.sel === null; size: 13; alpha: 0.6
                      text: Lingua.t("Clic su un'ora per vedere cosa stavi facendo e riaprirlo · ◀ ▶ per gli altri giorni") }
            }

            // ---- sessioni con nome
            RowLayout {
                Layout.fillWidth: true; spacing: 10
                Txt { text: Lingua.t("Sessioni"); size: 12; alpha: 0.6; font.capitalization: Font.AllUppercase; font.letterSpacing: 1 }
                Flickable {
                    Layout.fillWidth: true; Layout.preferredHeight: 40
                    contentWidth: sessRow.implicitWidth; interactive: contentWidth > width; clip: interactive      // senza taglio si vede il suggerimento sopra
                    Row {
                        id: sessRow; spacing: 8
                        Repeater {
                            model: win.sess
                            Rectangle {
                                id: ses
                                required property var modelData
                                property bool sicuro: false; property double chiesto: 0
                                Timer { id: ripensa; interval: 3000; onTriggered: ses.sicuro = false }
                                function elimina() {
                                    if (!sicuro) { sicuro = true; chiesto = Date.now(); ripensa.restart() }
                                    else if (Date.now() - chiesto >= 450) { keys.forceActiveFocus(); api.deleteSession(modelData.key); win.sess = api.sessions() }
                                }
                                implicitHeight: 40; implicitWidth: sr.implicitWidth + 24; radius: 20
                                color: sicuro ? Theme.alpha(Theme.red, 0.3) : sh.acceso ? Theme.alpha(Theme.accent, 0.25) : Qt.rgba(1, 1, 1, 0.07)
                                Row { id: sr; anchors.centerIn: parent; spacing: 8
                                    Ico { name: "window-duplicate"; px: 16; anchors.verticalCenter: parent.verticalCenter }
                                    Txt { text: modelData.name; size: 13; font.weight: Font.DemiBold; anchors.verticalCenter: parent.verticalCenter }
                                    Txt { text: ses.sicuro ? Lingua.t("Ancora una volta per eliminarla") : modelData.n + (modelData.n === 1 ? Lingua.t(" finestra · ") : Lingua.t(" finestre · ")) + modelData.when; size: 12; alpha: ses.sicuro ? 1 : 0.72; anchors.verticalCenter: parent.verticalCenter } }
                                Tocca { id: sh; Keys.onDeletePressed: e => { if (!e.isAutoRepeat) ses.elimina() } nome: Lingua.t("Riapri %1", modelData.name); anchors.fill: parent; hoverEnabled: true; acceptedButtons: Qt.LeftButton | Qt.RightButton
                                    cursorShape: Qt.PointingHandCursor
                                    onClicked: m => { if (m && m.button === Qt.RightButton) ses.elimina()
                                                      else if (ses.sicuro) ses.sicuro = false      // ci hai ripensato
                                                      else { api.openSession(modelData.key); Qt.quit() } } }
                                ToolTipGlass { show: sh.acceso && !ses.sicuro; text: Lingua.t("Clic: riapri · tasto destro o Canc: elimina") }
                            }
                        }
                        Txt { visible: win.sess.length === 0; text: Lingua.t("Nessuna sessione salvata"); size: 13; alpha: 0.6; height: 40; verticalAlignment: Text.AlignVCenter }
                    }
                }
                Rectangle {
                    implicitWidth: 260; implicitHeight: 40; radius: 16; color: Qt.rgba(0, 0, 0, 0.25)
                    border.width: nameIn.activeFocus ? 2 : 0; border.color: Theme.accent
                    TextInput {
                        Destro {}
                        selectionColor: Theme.alpha(Theme.accent, 0.5)
                        id: nameIn
                        anchors.fill: parent; anchors.leftMargin: 16; anchors.rightMargin: 16
                        verticalAlignment: Text.AlignVCenter; color: Theme.text; font.pixelSize: Math.round(13 * Theme.testo); font.family: "Inter"
                        clip: true; selectByMouse: true
                        Keys.onReturnPressed: save.clicked()
                        Keys.onEscapePressed: { text = ""; keys.forceActiveFocus() }
                        Txt { visible: !nameIn.text && !nameIn.activeFocus; anchors.verticalCenter: parent.verticalCenter
                              text: Lingua.t("Nome della sessione…"); size: 13; alpha: 0.6 }
                    }
                }
                Btn { id: save; icon: "document-save"; text: Lingua.t("Salva questo momento")
                      onClicked: { api.saveSession(nameIn.text); nameIn.text = ""; win.sess = api.sessions(); keys.forceActiveFocus() } }
            }
        }
    }

    component ToolTipGlass: Rectangle {
        property bool show: false
        property alias text: tt.text
        visible: show; z: 10
        y: -height - 6; x: Math.min(Math.max(-width / 2 + parent.width / 2, -parent.x), lanes.width - parent.x - width)
        width: tt.implicitWidth + 20; height: 30; radius: height / 2
        color: Qt.rgba(0.07, 0.07, 0.11, 0.96); border.width: 1; border.color: Qt.rgba(1, 1, 1, 0.1)
        Txt { id: tt; anchors.centerIn: parent; size: 12 }
    }
}
