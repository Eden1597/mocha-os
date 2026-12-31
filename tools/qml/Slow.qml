import QtQuick
import QtQuick.Layouts
import Mocha
import "Lingua.js" as Lingua

// «Perché è lento?»: la risposta in una frase, quattro indicatori e chi sta pesando di più.
Strumento {
    id: win
    title: Lingua.t("Perché è lento?")
    property var info: null
    property string scheda: api.scheda()
    property var r: null
    // i dati nuovi arrivano ogni 2 secondi: l'elenco resta al punto in cui l'hai fatto scorrere
    function fermo(f) { const y = list.contentY; f(); list.forceLayout(); list.contentY = Math.max(0, Math.min(y, list.contentHeight - list.height)) }
    readonly property bool inRete: scheda === "rete"
    function vai(s) { scheda = s; r = null; api.mostra(s) }
    Timer { id: ripensaci; interval: 3000; onTriggered: win.asked = ({}) }     // «Sicuro?» torna «Chiudi» da solo
    property var asked: ({})            // nome -> "chiudi" in attesa di conferma
    Connections { target: api; function onUpdate(d) { win.fermo(() => win.info = d) }
        function onRete(d) { win.fermo(() => win.r = d) } }
    Shortcut { sequence: "Escape"; enabled: win.visible; onActivated: Qt.quit() }
    readonly property color tone: !info ? Theme.accent : info.kind === "ok" ? Theme.green : info.kind === "mem" || info.cpu >= 85 ? Theme.red : Theme.peach

    component Meter: ColumnLayout { Layout.alignment: Qt.AlignTop
        property string label; property var value: 0; property string sub
        readonly property bool noto: value !== null && value !== undefined
        property bool hot: noto && value >= 85
        Layout.fillWidth: true; Layout.preferredWidth: 1; spacing: 6
        Txt { text: label; size: 12; alpha: 0.6 }
        Txt { text: noto ? value + "%" : Lingua.t("n/d"); size: 28; display: true; font.weight: Font.Bold; font.features: { "tnum": 1 }; color: hot ? Theme.red : Theme.text }
        Rectangle { Layout.fillWidth: true; height: 6; radius: 3; color: Qt.rgba(1, 1, 1, 0.08)
            Rectangle { height: parent.height; radius: 3; width: noto ? parent.width * Math.min(1, value / 100) : 0; color: hot ? Theme.red : Theme.accent
                        Behavior on width { NumberAnimation { duration: Theme.ms(500); easing.type: Easing.OutCubic } } } }
        Txt { text: sub; size: 12; alpha: 0.6; visible: !!sub }
    }

    Foglio {
        anchors.fill: parent
        Altezza { id: misura; massima: 700; minima: 360; vistaScelta: win.inRete; serve: colonna.implicitHeight; pronta: win.inRete ? !!win.r : !!win.info }
        ColumnLayout {
            id: colonna
            anchors.fill: parent; spacing: 16
            Testata {
                icona: "mochaglass-lento"; stato: win.tone; pulsa: !!win.info && win.info.kind !== "ok"
                titolo: Lingua.t("Perché è lento?")
                sotto: win.inRete ? Lingua.t("Chi sta usando la rete") : Lingua.t("Chi sta lavorando adesso")
                onChiudi: Qt.quit()
                Btn { text: Lingua.t("Adesso"); size: 13; selected: !win.inRete; onClicked: win.vai("ora") }
                Btn { text: Lingua.t("Rete"); size: 13; selected: win.inRete; onClicked: win.vai("rete") }
            }
            Protagonista {
                titolo: win.inRete ? (win.r ? win.r.frase : Lingua.t("Guardo…")) : win.info ? win.info.verdict : Lingua.t("Guardo…")
                sotto: win.inRete ? (win.r ? Lingua.t("Ricevo %1, invio %2", win.r.giu, win.r.su) : "") : Lingua.t("Pausa ferma un programma senza chiuderlo.")
            }
            RowLayout {
                Layout.fillWidth: true; spacing: 22; visible: !!win.info && !win.inRete
                Meter { label: Lingua.t("Processore"); value: win.info ? win.info.cpu : 0 }
                Meter { label: Lingua.t("Memoria"); value: win.info ? win.info.mem : 0; sub: win.info ? win.info.memText : "" }
                Meter { label: Lingua.t("Scheda video"); value: win.info ? win.info.gpu : 0
                        sub: win.info && win.info.gpu === null ? Lingua.t("il driver non lo indica") : "" }
                ColumnLayout { Layout.maximumWidth: 9999; Layout.fillWidth: true; Layout.preferredWidth: 1; Layout.alignment: Qt.AlignTop; spacing: 6
                    Txt { text: Lingua.t("Disco"); size: 12; alpha: 0.6 }
                    Txt { text: Lingua.misura((win.info ? win.info.disk : 0) + " MB/s"); size: 28; display: true; font.weight: Font.Bold; font.features: { "tnum": 1 } }
                    Txt { text: win.info && win.info.disk >= 120 ? Lingua.t("molto impegnato") : Lingua.t("tranquillo"); size: 12; alpha: 0.6 } }
            }
            Txt { text: win.inRete ? Lingua.t("Chi usa la rete") : win.info && win.info.kind === "mem" ? Lingua.t("Chi usa più memoria") : win.info && win.info.kind === "disk" ? Lingua.t("Chi usa di più il disco") : Lingua.t("Chi lavora di più")
                  size: 12; alpha: 0.6; font.capitalization: Font.AllUppercase; font.letterSpacing: 1 }
            ListView {
                id: list
                Layout.fillWidth: true; Layout.fillHeight: true; implicitHeight: count * 60 - 6
                clip: true; spacing: 6; interactive: contentHeight > height; boundsBehavior: Flickable.StopAtBounds
                model: win.inRete ? (win.r ? win.r.apps : []) : win.info ? win.info.apps : []
                delegate: Rectangle {
                    required property var modelData
                    width: list.width; height: 54; radius: 16
                    color: modelData.stopped ? Theme.alpha(Theme.blue, 0.14) : rh.hovered ? Qt.rgba(1, 1, 1, 0.07) : Qt.rgba(1, 1, 1, 0.03)
                    HoverHandler { id: rh }
                    Rectangle {   // quanto pesa rispetto agli altri
                        anchors.left: parent.left; anchors.bottom: parent.bottom; anchors.margins: 0
                        height: 3; radius: 2; width: parent.width * modelData.share; color: Theme.alpha(win.tone, 0.6) }
                    RowLayout {
                        anchors.fill: parent; anchors.leftMargin: 14; anchors.rightMargin: 10; spacing: 12
                        Ico { name: modelData.icon; px: 26 }
                        ColumnLayout { Layout.fillWidth: true; Layout.preferredWidth: 1; spacing: 0
                            Txt { text: modelData.name + (modelData.pids.length > 1 ? Lingua.t("  ·  %1 parti", modelData.pids.length) : ""); size: 14; font.weight: Font.DemiBold; Layout.fillWidth: true; elide: Text.ElideRight }
                            Txt { Layout.fillWidth: true; text: modelData.stopped ? Lingua.t("In pausa") : modelData.altro ? Lingua.t("Giochi, chiamate e video che non dicono di chi sono") : modelData.system ? Lingua.t("Parte del sistema") : ""; size: 12; alpha: 0.6; visible: !!text } }
                        Txt { visible: win.inRete; text: modelData.totText ? Lingua.t("%1 finora", modelData.totText) : ""; size: 12; alpha: 0.6; Layout.preferredWidth: 96; horizontalAlignment: Text.AlignRight }
                        Txt { visible: win.inRete; text: modelData.giuText ? "↓ " + modelData.giuText : ""; size: 13; alpha: 0.85; font.features: { "tnum": 1 }; Layout.preferredWidth: 84; horizontalAlignment: Text.AlignRight }
                        Txt { visible: win.inRete; text: modelData.suText ? "↑ " + modelData.suText : ""; size: 13; alpha: 0.85; font.features: { "tnum": 1 }; Layout.preferredWidth: 84; horizontalAlignment: Text.AlignRight }
                        Txt { visible: !win.inRete; text: modelData.cpuText || ""; size: 13; alpha: 0.8; font.features: { "tnum": 1 }; Layout.preferredWidth: Math.round(46 * Theme.testo); horizontalAlignment: Text.AlignRight }
                        Txt { visible: !win.inRete; text: modelData.memText || ""; size: 13; alpha: 0.8; font.features: { "tnum": 1 }; Layout.preferredWidth: Math.round(70 * Theme.testo); horizontalAlignment: Text.AlignRight }
                        Txt { visible: !win.inRete; text: modelData.ioText || ""; size: 13; alpha: 0.8; font.features: { "tnum": 1 }; Layout.preferredWidth: 64; horizontalAlignment: Text.AlignRight }
                        Item { visible: !!modelData.system && !win.inRete; Layout.preferredWidth: 196; Layout.minimumWidth: 196 }   // tiene in colonna i numeri di chi non ha pulsanti
                        Btn { visible: !modelData.system; Layout.preferredWidth: 92; text: modelData.stopped ? Lingua.t("Riprendi") : Lingua.t("Pausa")
                              onClicked: modelData.stopped ? api.resume(modelData.pids) : api.pause(modelData.pids) }
                        Btn { visible: !modelData.system; Layout.preferredWidth: 92; text: win.asked[modelData.name] ? Lingua.t("Sicuro?") : Lingua.t("Chiudi"); primary: !!win.asked[modelData.name]; danger: primary
                              onClicked: {
                                  if (win.asked[modelData.name]) { if (Date.now() - win.asked[modelData.name] < 450) return      // un doppio clic non vale come conferma
                                                                   api.close(modelData.pids); const a = Object.assign({}, win.asked); delete a[modelData.name]; win.asked = a }
                                  else { const a = Object.assign({}, win.asked); a[modelData.name] = Date.now(); win.asked = a; ripensaci.restart() }
                              } }
                    }
                }
            }
        }
    }
}
