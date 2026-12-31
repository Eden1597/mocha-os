import QtQuick
import QtQuick.Layouts
import QtQuick.Window
import "Lingua.js" as Lingua

// Il layout unico di Mocha OS: a sinistra la Colonna (nome, ricerca, voci), a destra la pagina, che comincia con la sua Testata.
// La usano Strumenti, Impostazioni, Store e Studio. La finestra è senza barra: si sposta, si ridimensiona e si ingrandisce da qui.
//   Window { property bool cornice: true; … Cornice { anchors.fill: parent; nome: "Strumenti"; voci: […]; scelta: "salute"; onVai: id => … ; Pagina {} } }
// Una voce: { id, title, icon, sym, gruppo, conto }. `gruppo` è un titoletto sopra la voce, `conto` un numero a destra. `sym` è un'icona a linea, che prende il colore; `icon` è a colori.
Item {
    id: c
    property string nome
    property string sotto: "Mocha OS"
    property string cerca: Lingua.t("Cerca")
    property alias query: campo.text
    property var voci: []
    property string scelta
    property var fondo: null               // una voce che sta sempre in fondo alla colonna
    property real aria: 24                 // il margine attorno alla pagina
    default property alias contenuto: area.data
    signal vai(string id)
    signal casa()                          // clic su nome e logo
    signal invio()                         // Invio nella ricerca
    readonly property bool piena: Window.visibility === Window.Maximized || Window.visibility === Window.FullScreen
    readonly property bool stretta: width < 880
    readonly property real bordo: piena ? 0 : 12
    // la colonna si allarga quanto serve alla voce più lunga (e al suo numero): i nomi cambiano con la lingua
    readonly property real larga: {
        let w = caratteri.advanceWidth(cerca) + 96
        for (const v of voci.concat(fondo ? [fondo] : [])) w = Math.max(w, caratteri.advanceWidth(v.title || "") + (v.conto === undefined ? 88 : 118))
        return Math.round(Math.max(236, Math.min(290, w)))
    }
    FontMetrics { id: caratteri; font.family: "Inter"; font.pixelSize: Math.round(14 * Theme.testo); font.weight: Font.DemiBold }
    function cercaQui() { if (stretta) aperta = true; campo.forceActiveFocus() }
    property bool aperta: false            // nella finestra stretta la ricerca apre la colonna
    readonly property bool icone: stretta && !aperta
    function sposta() { c.Window.window.startSystemMove() }
    function ingrandisci() { const w = c.Window.window; if (piena) w.showNormal(); else w.showMaximized() }

    Glass {
        id: vetro
        anchors.fill: parent; anchors.margins: c.bordo
        radius: c.piena ? 0 : 32; opacityLevel: 0.95; padding: 0; shadow: !c.piena && (typeof mtShot === "undefined" || !mtShot)
        MouseArea {                         // si sposta trascinando, non al primo clic: altrimenti il doppio clic ingrandisce una finestra che KWin sta ancora spostando
            property point da
            property bool via: false
            anchors.fill: parent
            onPressed: e => { da = Qt.point(e.x, e.y); via = true }
            onPositionChanged: e => { if (via && pressed && Math.hypot(e.x - da.x, e.y - da.y) > 6) { via = false; c.sposta() } }
            onReleased: via = false
            onDoubleClicked: { via = false; c.ingrandisci() }
        }

        // ---- la colonna
        Rectangle {
            id: colonna
            width: c.icone ? 72 : c.larga; height: parent.height
            topLeftRadius: vetro.radius; bottomLeftRadius: vetro.radius
            color: Qt.rgba(0.07, 0.07, 0.11, 0.38)
            ColumnLayout {
                anchors.fill: parent; anchors.margins: 14; anchors.topMargin: 24; anchors.bottomMargin: 18; spacing: 12
                Item {
                    Layout.fillWidth: true; implicitHeight: 48
                    RowLayout { anchors.fill: parent; spacing: 12
                        Rectangle { implicitWidth: 44; implicitHeight: 44; radius: 12; color: "transparent"; border.width: 3; border.color: Theme.accent
                            Text { anchors.centerIn: parent; anchors.verticalCenterOffset: 1; text: "M"; color: Theme.text; font.family: "Comfortaa"; font.bold: true; font.pixelSize: 24 } }
                        ColumnLayout { visible: !c.icone; Layout.fillWidth: true; spacing: 0
                            Txt { Layout.fillWidth: true; text: c.nome; size: 16; font.weight: Font.Bold }
                            Txt { Layout.fillWidth: true; text: c.sotto; size: 12; alpha: 0.75 } } }
                    Tocca { nome: Lingua.t("%1, inizio", c.nome); raggio: 12; anchors.fill: parent; onClicked: c.casa() }
                }
                Rectangle {
                    Layout.fillWidth: true; implicitHeight: 40; radius: 16; color: Qt.rgba(0, 0, 0, 0.25)
                    border.width: campo.activeFocus ? 2 : 0; border.color: Theme.accent
                    Ico { id: lente; name: "search"; px: 16; opacity: 0.75; anchors.verticalCenter: parent.verticalCenter; x: c.icone ? (parent.width - width) / 2 : 14 }
                    TextInput {
                        id: campo
                        Destro {}
                        visible: !c.icone
                        anchors { left: lente.right; leftMargin: 10; right: parent.right; rightMargin: 14 }
                        height: parent.height; verticalAlignment: TextInput.AlignVCenter; clip: true; selectByMouse: true; activeFocusOnTab: true
                        color: Theme.text; selectionColor: Theme.alpha(Theme.accent, 0.5); font.family: "Inter"; font.pixelSize: Math.round(14 * Theme.testo)
                        Accessible.name: c.cerca
                        onActiveFocusChanged: if (!activeFocus && text === "") c.aperta = false
                        Keys.onReturnPressed: c.invio()
                        Keys.onEnterPressed: c.invio()
                        Keys.onShortcutOverride: e => e.accepted = e.key === Qt.Key_Escape && text !== ""      // prima di chiudere si svuota la ricerca
                        Keys.onEscapePressed: e => { if (text === "") e.accepted = false; else text = "" }
                        Txt { visible: campo.text === ""; width: parent.width; text: c.cerca; size: 14; alpha: 0.6; anchors.verticalCenter: parent.verticalCenter }
                    }
                    Tocca { visible: c.icone; nome: c.cerca; anchors.fill: parent; onClicked: c.cercaQui() }
                }
                ListView {
                    id: elenco
                    Layout.fillWidth: true; Layout.fillHeight: true; clip: true; spacing: 2; boundsBehavior: Flickable.StopAtBounds
                    model: c.voci
                    currentIndex: c.voci.findIndex(v => v.id === c.scelta)
                    highlightFollowsCurrentItem: false
                    onCurrentIndexChanged: if (currentIndex >= 0) positionViewAtIndex(currentIndex, ListView.Contain)
                    onHeightChanged: if (currentIndex >= 0) positionViewAtIndex(currentIndex, ListView.Contain)
                    delegate: Column {
                        id: riga
                        required property var modelData
                        width: elenco.width
                        Txt { visible: !!riga.modelData.gruppo && !c.icone; width: parent.width; text: riga.modelData.gruppo || ""; size: 12; alpha: 0.6; font.weight: Font.DemiBold; leftPadding: 14; topPadding: 10; bottomPadding: 6 }
                        Voce { v: riga.modelData; width: parent.width }
                    }
                }
                Voce { visible: !!c.fondo; v: c.fondo || ({}); Layout.fillWidth: true }
            }
        }
        // ---- la pagina
        Item { id: area; anchors { left: colonna.right; right: parent.right; top: parent.top; bottom: parent.bottom; margins: c.aria } }
        // il nome di una voce, quando si vedono solo le icone
        Rectangle {
            property var su: null
            id: nomeVoce
            visible: c.icone && !!su; z: 5
            x: colonna.width + 6; width: scritta.implicitWidth + 28; height: 36; radius: 18; color: Theme.surface0
            Txt { id: scritta; anchors.centerIn: parent; text: nomeVoce.su ? nomeVoce.su.v.title : ""; size: 13; font.weight: Font.DemiBold }
        }
    }

    component Voce: Rectangle {
        id: r
        property var v: ({})
        readonly property bool sel: c.scelta === v.id && v.id !== undefined
        implicitHeight: 40; radius: 16
        color: sel ? Theme.alpha(Theme.accent, 0.22) : tr.containsMouse ? Qt.rgba(1, 1, 1, 0.08) : "transparent"
        Behavior on color { ColorAnimation { duration: Theme.ms(120) } }
        Ico { id: ic; name: r.v.sym || r.v.icon || ""; px: r.v.sym ? 18 : 26; tinta: r.v.sym ? (r.sel ? Theme.accent : Theme.text) : "transparent"
              anchors.verticalCenter: parent.verticalCenter; x: (44 - width) / 2 }
        Rectangle {
            id: conto
            readonly property bool ci: (r.v.conto || 0) > 0
            visible: ci; z: 1
            anchors { right: parent.right; rightMargin: c.icone ? 2 : 10; verticalCenter: parent.verticalCenter; verticalCenterOffset: c.icone ? -11 : 0 }
            height: c.icone ? 18 : 20; width: Math.max(height, quanti.implicitWidth + 10); radius: height / 2; color: Theme.accent
            Txt { id: quanti; anchors.centerIn: parent; text: r.v.conto > 99 ? "99+" : r.v.conto || ""; size: 12; font.weight: Font.Bold; color: Theme.crust }
        }
        Txt { visible: !c.icone; anchors { left: parent.left; leftMargin: 48; right: conto.ci ? conto.left : parent.right; rightMargin: 10; verticalCenter: parent.verticalCenter }
              text: r.v.title || ""; size: 14; font.weight: r.sel ? Font.DemiBold : Font.Normal }
        Tocca { id: tr; nome: r.v.title || ""; anchors.fill: parent; onClicked: c.vai(r.v.id)
                onAccesoChanged: if (acceso) { nomeVoce.su = r; nomeVoce.y = r.mapToItem(vetro, 0, 0).y + 2 } else if (nomeVoce.su === r) nomeVoce.su = null }
    }

    // ---- i bordi, per ridimensionare
    Repeater {
        model: c.piena ? [] : [Qt.LeftEdge, Qt.RightEdge, Qt.TopEdge, Qt.BottomEdge, Qt.LeftEdge | Qt.TopEdge, Qt.RightEdge | Qt.BottomEdge, Qt.RightEdge | Qt.TopEdge, Qt.LeftEdge | Qt.BottomEdge]
        MouseArea {
            required property int modelData
            readonly property bool sx: modelData & Qt.LeftEdge
            readonly property bool dx: modelData & Qt.RightEdge
            readonly property bool su: modelData & Qt.TopEdge
            readonly property bool giu: modelData & Qt.BottomEdge
            readonly property bool angolo: (sx || dx) && (su || giu)
            readonly property real g: angolo ? 22 : 14
            x: dx ? c.width - width : sx ? 0 : 22; y: giu ? c.height - height : su ? 0 : 22
            width: sx || dx ? g : c.width - 44; height: su || giu ? g : c.height - 44
            cursorShape: !angolo ? (sx || dx ? Qt.SizeHorCursor : Qt.SizeVerCursor) : (sx && su) || (dx && giu) ? Qt.SizeFDiagCursor : Qt.SizeBDiagCursor
            onPressed: c.Window.window.startSystemResize(modelData)
        }
    }
    Shortcut { sequence: "Ctrl+F"; onActivated: c.cercaQui() }
}
