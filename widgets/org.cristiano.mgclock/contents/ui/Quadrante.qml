import QtQuick
import QtQuick.Effects
import "modelli.js" as Modelli
import "Lingua.js" as Lingua

// L'orologio della scrivania, uguale nel widget e nelle anteprime di Mocha Studio (qml/ClockPreview.qml):
// qui non serve niente di Plasma. Riceve le scelte (le chiavi di orologio.json), l'ora e l'accento.
Item {
    id: q
    property var s: ({})
    property date now: new Date()
    property color acc: "#b4befe"
    property real ritmo: 1              // durata delle animazioni rispetto alla guida; 0 = ferme
    property real k: 1                  // scala dei margini fissi (anteprime rimpicciolite)
    property bool ombra: true           // le miniature ne fanno a meno

    readonly property real altezza: col.y + col.height * col.scale      // quanto è alto davvero il disegno

    function o(k, d) { return q.s[k] !== undefined ? q.s[k] : d }
    function pick(mode, custom, fallback) { return mode === "accent" ? acc : mode === "custom" ? custom : fallback }
    function day(d) {
        let s = d.toLocaleDateString(Qt.locale(Lingua.regione()), Lingua.t(o("date.format", Lingua.t("dddd d MMMM"))))
        const c = o("date.case", "capital")
        return c === "upper" ? s.toUpperCase() : c === "normal" ? s.toLowerCase() : s.charAt(0).toUpperCase() + s.slice(1)
    }

    readonly property string tipo: o("tipo", "digitale") === "analogico" ? "analogico" : "digitale"
    readonly property bool analogico: tipo === "analogico"
    readonly property string modello: Modelli.valido(tipo, o(tipo, ""))
    readonly property real passo: o("anima", true) ? ritmo : 0

    readonly property string fmt: o("format", "24")
    readonly property bool secondi: o("seconds", false)
    readonly property string hh: Qt.formatTime(now, fmt === "24" ? "HH" : "h")
    readonly property string mm: Qt.formatTime(now, "mm")
    readonly property string ss: secondi ? Qt.formatTime(now, "ss") : ""
    readonly property string ap: fmt === "12ap" ? Qt.formatTime(now, "AP") : ""
    readonly property string giorno: day(now)
    readonly property color hourColor: pick(o("colorMode", "white"), o("color", "#ffffff"), "white")
    readonly property color minColor: { const m = o("minutesMode", "same"); return m === "same" ? hourColor : pick(m, o("minutesColor", "#b4befe"), hourColor) }
    readonly property color dateColor: pick(o("date.colorMode", "white"), o("date.color", "#cdd6f4"), Qt.rgba(1, 1, 1, 0.78))
    readonly property color vetro: Qt.tint(Qt.rgba(0.094, 0.094, 0.145, 0.87), Qt.alpha(acc, 0.14))
    readonly property color bordo: Qt.rgba(1, 1, 1, 0.08)
    readonly property color scuro: "#11111b"        // testo su accento

    readonly property string al: o("align", "left")
    readonly property int halign: al === "right" ? Text.AlignRight : al === "center" ? Text.AlignHCenter : Text.AlignLeft
    readonly property bool conData: o("date.visible", true)
    readonly property real fondo: col.y + col.height * col.scale      // dove finiscono ora e data
    readonly property bool dataSopra: o("date.position", "below") === "above"
    // chi mette la data da sé, e chi ha già un fondo suo (lo «sfondo di vetro» sarebbe un doppione)
    readonly property bool dataDentro: modello === "torre" || modello === "riga"
    readonly property bool pill: o("pill", false) && !analogico && ["schede", "capsule", "riga"].indexOf(modello) < 0
    readonly property real dataRel: o("date.size", 0.19) / 0.19     // 1 = come Mocha OS
    readonly property int pxData: Math.max(Math.round(12 * k), Math.round(px * (analogico ? 0.12 * dataRel : modello === "parole" ? 0.42 * dataRel
        : secondi && (modello === "schede" || modello === "capsule") ? 0.27 * dataRel : o("date.size", 0.19))))

    // misura del modello: altezza delle cifre, o diametro del quadrante
    readonly property bool stacked: o("stacked", false)
    readonly property real grande: o("size", 1.0)
    readonly property int px: Math.round(grande * (
        analogico ? Math.min(height * (conData ? 0.8 : 0.96), width * 0.9)
        : modello === "torre" ? Math.min(height * 0.41, width * 0.27)
        : modello === "schede" ? Math.min(height * 0.62, width * (secondi ? 0.165 : 0.25))
        : modello === "capsule" ? Math.min(height * 0.6, width * (secondi ? 0.15 : 0.225))
        : modello === "riga" ? Math.min(height * 0.4, width * (secondi ? 0.095 : 0.105))
        : modello === "parole" ? Math.min(height * 0.25, width * 0.1)
        : Math.min(height * (stacked ? 0.4 : 0.62), width * (secondi ? 0.2 : 0.29))))
    // calt spento: Inter alza i due punti tra due cifre dello stesso colore, e durante il cambio dell'ora salterebbero
    readonly property font fontOra: Qt.font({ family: o("font", "Inter Display"), weight: o("weight", 700), pixelSize: Math.max(1, px),
                                              letterSpacing: px * o("spacing", -2.7) / 100, features: { "tnum": 1, "calt": 0 } })

    Item {
        id: face
        anchors.fill: parent
        // ombra come «layer» dell'orologio: si ridisegna da sola se il widget passa per un attimo a
        // dimensione zero (monitor spento e riacceso), invece di sparire
        layer.enabled: q.ombra && (q.o("shadow", true) || q.o("glow", false)) && width > 0 && height > 0
        layer.effect: MultiEffect {
            shadowEnabled: true
            shadowColor: q.o("glow", false) ? q.acc : Qt.rgba(0, 0, 0, q.o("shadowStrength", 0.45))
            shadowBlur: q.o("glow", false) ? 1.0 : 0.7
            shadowVerticalOffset: q.o("glow", false) ? 0 : 3; shadowHorizontalOffset: 0
            autoPaddingEnabled: true
        }
        Rectangle {     // sfondo di vetro (facoltativo)
            visible: q.pill
            x: col.x + (col.width - width) * (q.al === "right" ? 1 : q.al === "center" ? 0.5 : 0) + (q.al === "right" ? 24 : q.al === "center" ? 0 : -24) * q.k
            y: col.y - 14 * q.k; width: col.width * col.scale + 48 * q.k; height: col.height * col.scale + 28 * q.k; radius: 28 * q.k
            color: Qt.rgba(0.07, 0.07, 0.11, 0.45); border.width: 1; border.color: Qt.rgba(1, 1, 1, 0.08)
        }
        Column {
            id: col
            width: Math.max(corpo.implicitWidth, d1.implicitWidth, d2.implicitWidth)
            x: q.al === "right" ? q.width - width - 4 * q.k : q.al === "center" ? (q.width - width) / 2 : 4 * q.k
            y: q.pill ? 14 * q.k : 0
            opacity: q.o("opacity", 1.0)
            // con AM/PM, l'anno nella data o caratteri larghi i modelli si stringono invece di uscire dal widget
            scale: q.modello === "classico" ? 1 : Math.min(1, (q.width - (q.pill ? 48 : 8) * q.k) / Math.max(1, width))
            transformOrigin: q.al === "right" ? Item.TopRight : q.al === "center" ? Item.Top : Item.TopLeft
            spacing: q.analogico || q.modello === "schede" || q.modello === "capsule" ? q.pxData * 0.35 : 0
            component Data: Text {
                width: col.width; horizontalAlignment: q.halign
                leftPadding: q.al === "left" ? 4 * q.k : 0
                text: q.giorno; color: q.dateColor
                font.family: q.o("date.font", "Inter"); font.weight: Font.Medium
                font.pixelSize: q.pxData
            }
            Data { id: d1; visible: q.conData && !q.dataDentro && q.dataSopra }
            Loader {
                id: corpo
                width: col.width
                sourceComponent: q.analogico ? analogicoC : ({ torre: torreC, schede: schedeC, capsule: capsuleC,
                                                               riga: rigaC, parole: paroleC })[q.modello] || classicoC
            }
            Data { id: d2; visible: q.conData && !q.dataDentro && !q.dataSopra }
        }
    }

    Component { id: classicoC; Classico { quadro: q } }
    Component { id: torreC; Torre { quadro: q } }
    Component { id: schedeC; Schede { quadro: q } }
    Component { id: capsuleC; Capsule { quadro: q } }
    Component { id: rigaC; Riga { quadro: q } }
    Component { id: paroleC; Parole { quadro: q } }
    Component { id: analogicoC; Analogico { quadro: q } }
}
