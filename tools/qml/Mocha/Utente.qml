import QtQuick
import QtQuick.Shapes
import QtQuick.Effects
import "MochaForme.js" as Forme

// Mocha OS: l'icona di un utente, «Anello vivo». La foto (o le iniziali) nella forma scelta per le icone del tema, con un filo di
// luce sul contorno. Con «vivo» il filo si allunga a ogni lettera della password; con sbagliato() diventa rosso, torna
// all'inizio e riprende il suo colore; con «dentro» si chiude. Senza «vivo» è un contorno intero e fermo.
// Originale in mochaglass-lockscreen: le altre sono copie.
Item {
    id: u
    property string foto: ""                // indirizzo dell'immagine; vuoto o rotto: iniziali
    property string nome: ""
    property string iniziali: Forme.iniziali(nome)
    property color accento: "#b4befe"
    property color testo: "#cdd6f4"
    property color fondo: "#181825"
    // le iniziali: di solito tinte d'accento sul fondo scuro
    property color alto: Qt.tint(fondo, Qt.alpha(accento, 0.42))
    property color basso: Qt.tint(fondo, Qt.alpha(accento, 0.16))
    property color scritta: Qt.tint(testo, Qt.alpha(accento, 0.35))
    readonly property bool senzaFoto: im.status !== Image.Ready
    property color rosso: "#f38ba8"
    property string carattere: "Inter"
    property string forma: "squircle"
    property real raggio: 24
    property bool vivo: false
    property bool dentro: false
    property int lettere: 0
    property real passo: 1                  // lentezza delle animazioni: 0 = nessuna
    property int tempoDentro: 200

    implicitWidth: 112; implicitHeight: 112
    readonly property real lato: Math.min(width, height)
    readonly property real spesso: Math.max(1.5, lato * 0.036)
    readonly property real riposo: 0.18
    readonly property real meta: dentro || !vivo ? 1 : riposo + 0.74 * (1 - Math.pow(0.88, lettere))
    property real coda: meta
    property real quantoRosso: 0
    readonly property color filo: Qt.rgba(accento.r + (rosso.r - accento.r) * quantoRosso, accento.g + (rosso.g - accento.g) * quantoRosso,
                                          accento.b + (rosso.b - accento.b) * quantoRosso, 1)

    Component.onCompleted: coda = meta      // da qui in poi la muovono le animazioni
    onMetaChanged: {
        if (torna.running && lettere === 0 && !dentro) return       // il campo si svuota proprio mentre l'errore torna indietro
        torna.stop()
        if (quantoRosso > 0) schiarisci.restart()
        va.to = meta; va.duration = Math.round((dentro ? tempoDentro : 220 * passo)); va.restart()
    }
    function sbagliato() { va.stop(); schiarisci.stop(); torna.restart() }

    NumberAnimation { id: va; target: u; property: "coda"; easing.type: Easing.OutCubic }
    NumberAnimation { id: schiarisci; target: u; property: "quantoRosso"; to: 0; duration: Math.round(160 * u.passo) }
    SequentialAnimation {
        id: torna
        NumberAnimation { target: u; property: "quantoRosso"; to: 1; duration: Math.round(110 * u.passo) }
        PauseAnimation { duration: Math.round(280 * u.passo) }
        ParallelAnimation {
            NumberAnimation { target: u; property: "coda"; to: u.riposo; duration: Math.round(620 * u.passo); easing.type: Easing.InOutCubic }
            SequentialAnimation {
                PauseAnimation { duration: Math.round(300 * u.passo) }
                NumberAnimation { target: u; property: "quantoRosso"; to: 0; duration: Math.round(320 * u.passo); easing.type: Easing.OutCubic }
            }
        }
    }

    function punti(margine) { return Forme.contorno(forma, raggio, lato, margine).map(p => Qt.point(p[0], p[1])) }

    // ---- faccia
    Item {
        id: faccia
        anchors.fill: parent
        visible: GraphicsInfo.api === GraphicsInfo.Software
        layer.enabled: !visible
        layer.smooth: true
        Rectangle {
            anchors.fill: parent
            gradient: Gradient {
                GradientStop { position: 0; color: u.alto }
                GradientStop { position: 1; color: u.basso }
            }
        }
        Text {
            anchors.centerIn: parent
            visible: u.senzaFoto
            text: u.iniziali; textFormat: Text.PlainText
            color: u.scritta
            font.family: u.carattere; font.weight: Font.ExtraBold; font.letterSpacing: -u.lato * 0.015
            font.pixelSize: Math.max(1, Math.round(u.lato * (u.iniziali.length > 1 ? 0.36 : 0.44)))
        }
        Image {
            id: im
            anchors.fill: parent; anchors.margins: u.spesso * 2
            source: u.foto.startsWith("/") ? "file://" + u.foto : u.foto
            sourceSize: Qt.size(Math.ceil(u.lato * 2), Math.ceil(u.lato * 2))
            fillMode: Image.PreserveAspectCrop; smooth: true; mipmap: true; cache: false
        }
    }
    Shape {
        id: maschera
        anchors.fill: parent
        visible: false; layer.enabled: true; layer.smooth: true
        preferredRendererType: Shape.CurveRenderer
        ShapePath { fillColor: "white"; strokeColor: "transparent"; strokeWidth: -1; PathPolyline { path: u.punti(u.spesso * 2.1) } }
    }
    MultiEffect {
        anchors.fill: parent
        visible: !faccia.visible
        source: faccia
        maskEnabled: true; maskSource: maschera
        maskThresholdMin: 0.5; maskSpreadAtMin: 1
        autoPaddingEnabled: false
    }
    // ---- filo
    Shape {
        anchors.fill: parent
        preferredRendererType: Shape.CurveRenderer
        ShapePath {
            fillColor: "transparent"; strokeWidth: u.spesso * 0.7
            strokeColor: Qt.alpha(u.accento, 0.3); joinStyle: ShapePath.RoundJoin
            PathPolyline { path: u.punti(u.spesso / 2) }
        }
        ShapePath {
            fillColor: "transparent"; strokeWidth: u.spesso
            strokeColor: u.filo; capStyle: ShapePath.RoundCap; joinStyle: ShapePath.RoundJoin
            trim.end: Math.max(0.001, Math.min(1, u.coda))
            PathPolyline { path: u.punti(u.spesso / 2) }
        }
    }
}
