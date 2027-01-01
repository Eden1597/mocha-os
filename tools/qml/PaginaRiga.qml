import QtQuick
import QtQuick.Layouts
import Mocha
import "Lingua.js" as Lingua

// Una riga di Pagina.qml. Sta in un file suo perché i dettagli di una voce sono altre righe uguali.
ColumnLayout {
    id: r
    property var madre                         // la Pagina
    property var d: ({})
    property bool dentro: false               // riga nei dettagli di una voce
    readonly property bool aspetta: madre.lavoro !== "" && (madre.lavoro === d.id || madre.lavoro.indexOf(d.id + "/") === 0)
    readonly property bool aperta: d.tipo === "voce" && !!madre.aperte[d.id]
    readonly property var dettagli: d.dettagli || []
    readonly property var tasti: d.azioni || []
    property string avvertenza: ""            // cosa succede, mentre un pulsante chiede «Sicuro?»
    property bool chiede: false               // «Sicuro?» su un interruttore
    spacing: 0

    component Tasto: Btn {
        id: ts
        property var a: ({})
        property bool chiede: false
        text: chiede ? Lingua.t("Sicuro?") : a.testo || ""
        danger: !!a.pericolo; primary: (chiede && !!a.pericolo) || (!!a.scelto && !chiede)
        enabled: r.madre.lavoro === ""; opacity: enabled ? 1 : 0.45
        activeFocusOnTab: true
        Timer { id: ripensa; interval: ts.a.conferma === true ? 3000 : 5000; onTriggered: { ts.chiede = false; r.avvertenza = "" } }
        onClicked: {
            if (a.conferma && !chiede) { chiede = true; r.avvertenza = typeof a.conferma === "string" ? a.conferma : ""; ripensa.restart(); return }
            chiede = false; r.avvertenza = ""; api.fai(a.id, "null")
        }
        onAChanged: chiede = false
    }

    Item {
        Layout.fillWidth: true
        implicitHeight: Math.max(56, contenuto.implicitHeight + 16)
        Rectangle { anchors.fill: parent; anchors.leftMargin: -10; anchors.rightMargin: -10; radius: 12; visible: tutta.enabled
                    color: tutta.containsMouse || tutta.activeFocus ? Qt.rgba(1, 1, 1, 0.05) : "transparent"; Behavior on color { ColorAnimation { duration: Theme.ms(120) } } }
        MouseArea { id: tutta; anchors.fill: parent; enabled: r.dettagli.length > 0; hoverEnabled: enabled; cursorShape: enabled ? Qt.PointingHandCursor : Qt.ArrowCursor
                    activeFocusOnTab: enabled; Accessible.role: Accessible.Button; Accessible.name: Lingua.t("%1, dettagli", r.d.titolo || ""); Keys.onReturnPressed: r.madre.apri(r.d.id); Keys.onSpacePressed: r.madre.apri(r.d.id)
                    onClicked: r.madre.apri(r.d.id) }
        RowLayout {
            id: contenuto
            anchors.left: parent.left; anchors.right: parent.right; anchors.verticalCenter: parent.verticalCenter; spacing: 14
            Ico { visible: !!r.d.icona; name: r.d.icona || ""; px: 26; readonly property bool linea: /-symbolic$/.test(r.d.icona || "")
                  tinta: linea ? (r.d.forte ? Theme.accent : Theme.text) : "transparent"; opacity: linea && !r.d.forte ? 0.8 : 1 }
            ColumnLayout {
                Layout.fillWidth: true; Layout.minimumWidth: 120; spacing: 2
                Txt { Layout.fillWidth: true; text: r.d.titolo || ""; size: 14; font.weight: r.dentro ? Font.Normal : Font.DemiBold; wrapMode: Text.Wrap; maximumLineCount: 2; textFormat: Text.PlainText }
                Txt { Layout.fillWidth: true; visible: text !== ""; text: r.chiede ? r.d.conferma : r.avvertenza !== "" ? r.avvertenza : r.aspetta ? Lingua.t("Un momento…") : r.d.sotto || ""; size: 12; alpha: 0.6; wrapMode: Text.Wrap; textFormat: Text.PlainText
                      Binding on color { when: r.chiede || r.avvertenza !== ""; value: Theme.peach } }
            }
            Loader {
                active: !!r.d.tipo && r.d.tipo !== "voce"; visible: active
                Layout.maximumWidth: contenuto.width * 0.62
                sourceComponent: ({ interruttore: cInter, scelta: cScelta, cursore: cCursore, testo: cTesto, info: cInfo, tasti: cTasti })[r.d.tipo] || null
            }
            // i pulsanti: tutti se non ci sono dettagli, altrimenti il primo; gli altri stanno in fondo ai dettagli
            Repeater { model: r.dettagli.length ? Math.min(1, r.tasti.length) : r.tasti.length
                       Tasto { required property int index; a: r.tasti[index] || ({}) } }
            Btn { visible: !!r.d.apri && !r.aperta; activeFocusOnTab: true; text: r.d.apri || ""; onClicked: r.madre.apri(r.d.id) }
            Txt { visible: r.dettagli.length > 0; text: "›"; size: 22; color: Theme.accent; rotation: r.aperta ? 90 : 0
                  Behavior on rotation { NumberAnimation { duration: Theme.ms(180); easing.type: Easing.OutCubic } } }
        }
    }
    Loader {
        active: r.aperta; visible: active
        Layout.fillWidth: true; Layout.leftMargin: r.d.icona ? 40 : 12; Layout.bottomMargin: active ? 10 : 0
        sourceComponent: ColumnLayout {
            spacing: 0
            Repeater { model: r.dettagli.length
                Loader { id: ld; required property int index; Layout.fillWidth: true
                         Component.onCompleted: setSource("PaginaRiga.qml", { madre: r.madre, dentro: true, d: Qt.binding(() => r.dettagli[ld.index] || ({})) }) } }
            Flow { visible: r.tasti.length > 1; Layout.fillWidth: true; Layout.topMargin: 6; spacing: 8
                Repeater { model: Math.max(0, r.tasti.length - 1); Tasto { required property int index; a: r.tasti[index + 1] || ({}) } } }
        }
    }

    // ---------------- i comandi
    Component { id: cInter
        Interruttore {
            property bool voluto: false
            nome: r.d.titolo; on: r.aspetta ? voluto : !!r.d.valore
            enabled: !r.d.fermo && (r.madre.lavoro === "" || r.aspetta); opacity: r.d.fermo ? 0.45 : 1
            Timer { id: ripensa; interval: 5000; onTriggered: r.chiede = false }
            onToggled: v => {
                if (r.d.conferma && !r.chiede) { r.chiede = true; ripensa.restart(); return }
                r.chiede = false; voluto = v; api.fai(r.d.id, v ? "true" : "false")
            }
        } }
    Component { id: cScelta
        Scelta {
            property string voluto
            nome: r.d.titolo; larghezza: 344; opzioni: r.d.opzioni || []; campione: !!r.d.campione
            valore: r.aspetta ? voluto : r.d.valore === undefined ? "" : String(r.d.valore)
            enabled: r.madre.lavoro === "" || r.aspetta
            onScelto: v => { voluto = v; api.fai(r.d.id, JSON.stringify(v)) }
        } }
    Component { id: cCursore
        RowLayout { spacing: 14
            Cursore { id: cu; nome: r.d.titolo; Layout.fillWidth: true; Layout.minimumWidth: 80; Layout.preferredWidth: 220; Layout.maximumWidth: 220; valore: Number(r.d.valore) || 0; min: r.d.min || 0; max: r.d.max || 100; passo: r.d.passo || 1
                      onScelto: v => api.fai(r.d.id, JSON.stringify(v)) }
            Txt { Layout.preferredWidth: Math.max(92, implicitWidth); horizontalAlignment: Text.AlignRight; size: 13; font.features: { "tnum": 1 }
                  text: Number(cu.mostrato).toLocaleString(Qt.locale(Lingua.regione()), "f", cu.mostrato % 1 ? 1 : 0) + (r.d.unita || "") } } }
    Component { id: cTesto
        RowLayout { id: ct; spacing: 8
            readonly property string iniziale: r.d.valore || ""
            readonly property string riga: r.d.id || ""
            property bool diverso: false
            onInizialeChanged: { if (!campo.scrive || !r.madre.scrive) campo.text = iniziale; diverso = campo.text !== iniziale }
            onRigaChanged: campo.text = iniziale
            Component.onCompleted: campo.text = iniziale
            Component.onDestruction: if (campo.scrive) r.madre.scrive = false
            property bool mio: false
            Connections { target: api; enabled: ct.mio; function onAvviso(t, bene) { ct.mio = false; if (bene && ct.iniziale === "") campo.text = "" } }     // una password salvata non resta scritta
            function salva() { if (campo.text === iniziale || r.madre.lavoro !== "") return; mio = true; r.madre.scrive = false; api.fai(r.d.id, JSON.stringify(campo.text)) }
            Campo { id: campo; nome: r.d.titolo; esempio: r.d.esempio || ""; segreto: !!r.d.segreto; Layout.fillWidth: true; Layout.minimumWidth: 120; Layout.preferredWidth: 230; Layout.maximumWidth: 230; onTextChanged: ct.diverso = text !== ct.iniziale; onAccettato: ct.salva(); onScriveChanged: r.madre.scrive = scrive }
            Btn { visible: ct.diverso; activeFocusOnTab: true; text: r.d.bottone || Lingua.t("Salva"); primary: true; enabled: r.madre.lavoro === ""; opacity: enabled ? 1 : 0.45; onClicked: ct.salva() } } }
    Component { id: cInfo
        RowLayout { spacing: 8
            Txt { Layout.fillWidth: true; Layout.maximumWidth: 420; text: r.d.valore || ""; size: 14; alpha: 0.75; horizontalAlignment: Text.AlignRight; wrapMode: Text.Wrap; textFormat: Text.PlainText
                  Binding on color { when: !!r.d.allarme || !!r.d.buono; value: r.d.allarme ? Theme.red : Theme.green } }
            Btn { visible: !!r.d.copia; activeFocusOnTab: true; text: Lingua.t("Copia"); onClicked: api.copia(r.d.valore) } } }
    Component { id: cTasti                       // una scorciatoia: clic e si premono i tasti
        Rectangle {
            id: tk
            property bool ascolta: false
            implicitHeight: 40; implicitWidth: testo.implicitWidth + 32; radius: 12
            color: ascolta ? Theme.alpha(Theme.accent, 0.25) : tma.containsMouse || activeFocus ? Qt.rgba(1, 1, 1, 0.12) : Qt.rgba(1, 1, 1, 0.06)
            border.width: ascolta || activeFocus ? 2 : 0; border.color: Theme.accent
            activeFocusOnTab: true; Accessible.role: Accessible.Button; Accessible.name: (r.d.titolo || "") + ": " + (r.d.valore || "")
            function comincia() { forceActiveFocus(); ascolta = true; api.ascoltaTasti(true); basta.restart() }
            function finisci() { if (!ascolta) return; ascolta = false; basta.stop(); api.ascoltaTasti(false) }
            onActiveFocusChanged: if (!activeFocus) finisci()
            Component.onDestruction: finisci()
            Timer { id: basta; interval: 8000; onTriggered: tk.finisci() }
            Keys.onShortcutOverride: e => e.accepted = tk.ascolta
            Keys.onPressed: e => {
                if (!ascolta) { if (e.key === Qt.Key_Return || e.key === Qt.Key_Space) { comincia(); e.accepted = true } return }
                e.accepted = true
                if ([Qt.Key_Shift, Qt.Key_Control, Qt.Key_Alt, Qt.Key_Meta, Qt.Key_AltGr, Qt.Key_Super_L, Qt.Key_Super_R].indexOf(e.key) >= 0) return
                finisci()
                if (e.key === Qt.Key_Escape && e.modifiers === Qt.NoModifier) return
                api.fai(r.d.id, JSON.stringify({ key: e.key, mod: e.modifiers }))
            }
            Txt { id: testo; anchors.centerIn: parent; text: tk.ascolta ? Lingua.t("Premi i tasti…") : r.d.valore || ""; size: 13; font.weight: Font.DemiBold; alpha: r.d.valore === Lingua.t("Nessuna") && !tk.ascolta ? 0.6 : 1 }
            MouseArea { id: tma; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: tk.ascolta ? tk.finisci() : tk.comincia() }
        } }
}
