import QtQuick
import org.kde.kirigami as Kirigami
import QtCore
import QtQuick.Layouts
import org.kde.plasma.plasmoid
import org.kde.plasma.core as PlasmaCore
import org.kde.plasma.plasma5support as P5Support
import org.kde.plasma.plasma5support as MgRun
import "common"
import "Consigli.js" as Consigli
import "Lingua.js" as Lingua

// Meteo — widget medio: luogo, temperatura grande, condizione, massima/minima e prossime 6 ore.
// Ingrandito (oltre 300 px di altezza) mostra tutto insieme: dettagli, 12 ore con la pioggia e 7 giorni.
// Lo sfondo cambia con il tempo e con l'ora (sereno di giorno, notte, nuvole, pioggia...).
// Un clic gira la scheda: sul retro i prossimi giorni e i dettagli. Il nome della citta' apre Studio.
PlasmoidItem {
    id: root
    Plasmoid.backgroundHints: PlasmaCore.Types.NoBackground
    // clic destro › Personalizza: apre Mocha Studio dove si regola questo widget
    // prende il posto di «Configura…» di Plasma, che aprirebbe la finestra di KDE
    PlasmaCore.Action {
        id: mgConfigura
        text: Lingua.t("Personalizza…"); icon.name: "configure"
        onTriggered: mgCustomize.connectSource("python3 \"$HOME/.local/share/mochaglass-studio/studio.py\" \"Widget del desktop\" --widget=org.cristiano.mgweather #" + Date.now())
    }
    Item { Component.onCompleted: Plasmoid.setInternalAction("configure", mgConfigura) }
    MgRun.DataSource { id: mgCustomize; engine: "executable"; onNewData: (src) => disconnectSource(src) }
    Accent { id: acc }
    readonly property string codeDir: Qt.resolvedUrl("../code/").toString().replace("file://", "")
    property var w: ({})

    readonly property var moods: ({
        "clear-day":    ["#3b63b8", "#6a9fe0"],
        "clear-night":  ["#151634", "#2c2f66"],
        "cloudy-day":   ["#4a5670", "#7486a3"],
        "cloudy-night": ["#1c1f2e", "#363b52"],
        "rain":         ["#263447", "#4a5f7c"],
        "snow":         ["#55637a", "#93a4bc"],
        "storm":        ["#221d33", "#4a3c64"],
        "fog":          ["#454a57", "#727885"]
    })
    readonly property var colors: moods[w.mood] || ["#1e1e2e", "#313244"]

    P5Support.DataSource {
        id: src; engine: "executable"
        onNewData: (s, d) => { try { if (d["stdout"]) root.w = JSON.parse(d["stdout"]) } catch (e) {} ; disconnectSource(s) }
    }
    function refresh() { src.connectSource("python3 '" + codeDir + "weather.py' # lettura") }
    readonly property string lingua: Lingua.lingua()      // cambiata: i testi che scrive Python si rileggono subito
    onLinguaChanged: if (w.temp !== undefined) { refresh(); if (advice.testo) advice = Consigli.consiglio(w, new Date()) }
    P5Support.DataSource { id: launcher; engine: "executable"; onNewData: s => disconnectSource(s) }
    function openStudio() {
        launcher.connectSource("setsid -f python3 \"$HOME/.local/share/mochaglass-studio/studio.py\" 'Widget del desktop' # " + Date.now())
    }
    property bool flipped: false
    // clic: prima un consiglio animato su cosa fare col tempo di oggi, poi i prossimi giorni, poi di nuovo davanti
    property var advice: ({ testo: "", effetto: "" })
    property bool adviceOn: false
    function showAdvice() { advice = Consigli.consiglio(w, new Date()); adviceOn = true }
    function tap() {
        if (adviceOn) { adviceOn = false; flipped = true }
        else if (flipped) flipped = false
        else showAdvice()
    }
    Timer { interval: 9000; running: root.adviceOn; onTriggered: root.adviceOn = false }
    // collaudo: con ~/.cache/mochaglass-widgets/meteo-demo il consiglio si apre da solo
    Timer { interval: 8000; running: true; onTriggered: {
        const x = new XMLHttpRequest()
        try { x.open("GET", StandardPaths.writableLocation(StandardPaths.HomeLocation) + "/.cache/mochaglass-widgets/meteo-demo", false); x.send()
              if (x.status === 200 || (x.responseText || "") !== "") root.showAdvice() } catch (e) {} } }
    // il retro torna da solo davanti dopo un po'
    Timer { interval: 20000; running: root.flipped; onTriggered: root.flipped = false }
    Timer { interval: 10 * 60 * 1000; running: true; repeat: true; triggeredOnStart: true; onTriggered: root.refresh() }
    // appena acceso la rete può non esserci ancora: riprova presto
    Timer { interval: 20000; running: !!root.w.error; repeat: true; onTriggered: root.refresh() }


    // ---- pezzi usati sia dal widget piccolo sia da quello grande ----
    component Place: Item {
        id: pl
        property real s: 1
        implicitWidth: placeRow.implicitWidth; implicitHeight: placeRow.implicitHeight
        Row {
            id: placeRow
            spacing: 4 * pl.s
            Txt { text: root.w.place || ""; size: 14 * pl.s; font.weight: Font.DemiBold }
            Glyph { name: "mark-location"; width: 11 * pl.s; height: width; anchors.verticalCenter: parent.verticalCenter; visible: !!root.w.place }
        }
        Press { anchors.fill: parent; radius: 6 * pl.s; onClicked: root.openStudio() }
    }
    component Hours: RowLayout {
        id: hr
        property real s: 1
        property int count: 6
        property bool showRain: false
        spacing: 0
        Repeater {
            model: (root.w.hours || []).slice(0, hr.count)
            Column {
                required property var modelData
                Layout.fillWidth: true; Layout.preferredWidth: 1; spacing: 3 * hr.s      // colonne tutte uguali
                Txt { anchors.horizontalCenter: parent.horizontalCenter; text: modelData.h; size: 12 * hr.s; alpha: 0.7; font.weight: Font.Medium }
                Glyph { anchors.horizontalCenter: parent.horizontalCenter; name: modelData.icon; width: 16 * hr.s; height: width }
                Txt { anchors.horizontalCenter: parent.horizontalCenter; text: modelData.temp + "°"; size: 13 * hr.s; font.weight: Font.DemiBold }
                // probabilita' di pioggia: si vede solo quando conta (dal 20%)
                Txt { anchors.horizontalCenter: parent.horizontalCenter; visible: hr.showRain; size: 12 * hr.s; font.weight: Font.DemiBold
                      color: "#89dceb"; text: modelData.rain != null && modelData.rain >= 20 ? modelData.rain + "%" : " " }
            }
        }
    }
    component Days: ColumnLayout {
        id: dy
        property real s: 1
        property int count: 4
        spacing: 4 * s
        Repeater {
            model: (root.w.days || []).slice(0, dy.count)
            RowLayout {
                required property var modelData
                Layout.fillWidth: true; Layout.fillHeight: true
                spacing: 10 * dy.s
                Txt { Layout.preferredWidth: 44 * dy.s; text: modelData.name; size: 12.5 * dy.s; font.weight: Font.Medium }
                Glyph { name: modelData.icon; Layout.preferredWidth: 16 * dy.s; Layout.preferredHeight: 16 * dy.s }
                Txt { Layout.preferredWidth: 30 * dy.s; horizontalAlignment: Text.AlignRight; text: modelData.min + "°"; size: 12.5 * dy.s; alpha: 0.7 }
                // barra della giornata sulla scala min-max dei giorni mostrati
                Item {
                    Layout.fillWidth: true; implicitHeight: 5 * dy.s
                    readonly property var all: (root.w.days || []).slice(0, dy.count).reduce((a, d) => [Math.min(a[0], d.min), Math.max(a[1], d.max)], [99, -99])
                    readonly property real span: Math.max(1, all[1] - all[0])
                    Rectangle { anchors.fill: parent; radius: height / 2; color: Qt.rgba(1, 1, 1, 0.14) }
                    Rectangle {
                        x: parent.width * (modelData.min - parent.all[0]) / parent.span
                        width: Math.max(height, parent.width * (modelData.max - modelData.min) / parent.span)
                        height: parent.height; radius: height / 2
                        gradient: Gradient { orientation: Gradient.Horizontal
                            GradientStop { position: 0; color: "#89dceb" } GradientStop { position: 1; color: "#f9e2af" } }
                    }
                }
                Txt { Layout.preferredWidth: 30 * dy.s; text: modelData.max + "°"; size: 12.5 * dy.s; font.weight: Font.DemiBold }
            }
        }
    }
    // pillola con icona, valore e nome (percepita, umidita', vento, alba, tramonto)
    component Chip: Rectangle {
        id: ch
        property real s: 1
        property string icon
        property string value
        property string label
        implicitWidth: chRow.implicitWidth + (vl.testo > 1.15 ? 12 : 20) * s; implicitHeight: 46 * s
        radius: 14 * s; color: Qt.rgba(1, 1, 1, 0.10)
        Row {
            id: chRow; anchors.centerIn: parent; spacing: 8 * ch.s
            Glyph { anchors.verticalCenter: parent.verticalCenter; name: ch.icon; width: 16 * ch.s; height: width }
            Column {
                anchors.verticalCenter: parent.verticalCenter
                Txt { id: vl; text: ch.value; size: 14 * ch.s; font.weight: Font.DemiBold }
                Txt { text: ch.label; size: 12 * ch.s; alpha: 0.7 }
            }
        }
    }

    preferredRepresentation: fullRepresentation
    fullRepresentation: Card {
        id: card
        Layout.minimumWidth: 300; Layout.minimumHeight: 140
        Layout.preferredWidth: 382; Layout.preferredHeight: 188
        readonly property bool big: height >= 300
        readonly property bool wide: big && width >= height * 1.45
        scale: big ? Math.max(1, Math.min(1.5, Math.min(width, height * 1.2) / 440))
                   : Math.min((width - 18) / 364, (height - 18) / 170)
        from: root.colors[0]; to: root.colors[1]
        readonly property real s: scale

        Txt {
            visible: !!root.w.error; anchors.centerIn: parent; text: root.w.error || ""; alpha: 0.8; size: 13 * card.s
        }
        // ---- piccolo: fronte con le prossime ore, un clic gira la scheda sui prossimi giorni ----
        Flipable {
            id: flip
            anchors.fill: parent; visible: !card.big && root.w.temp !== undefined
            MouseArea { anchors.fill: parent; z: -1; cursorShape: Qt.PointingHandCursor; onClicked: root.tap() }
            transform: Rotation {
                id: rot; origin.x: flip.width / 2; origin.y: flip.height / 2; axis { x: 0; y: 1; z: 0 }
                angle: root.flipped ? 180 : 0
                Behavior on angle { NumberAnimation { duration: 420 * Kirigami.Units.longDuration / 250; easing.type: Easing.InOutCubic } }
            }
            front: Item {
                anchors.fill: parent
                Column {
                    anchors.left: parent.left; anchors.top: parent.top; spacing: 0
                    Place { s: card.s }
                    Txt { text: (root.w.temp ?? "–") + "°"; display: true; size: 46 * card.s; font.weight: Font.Light; lineHeight: 0.95 }
                }
                Column {
                    anchors.right: parent.right; anchors.top: parent.top; spacing: 2 * card.s
                    Glyph { name: root.w.icon || "weather-clear"; width: 22 * card.s; height: width; anchors.right: parent.right }
                    Txt { anchors.right: parent.right; text: root.w.text || ""; size: 12.5 * card.s; font.weight: Font.DemiBold }
                    Txt {
                        anchors.right: parent.right; size: 12 * card.s; alpha: 0.75
                        text: root.w.days && root.w.days.length ? Lingua.t("Max %1°  Min %2°", root.w.days[0].max, root.w.days[0].min) : ""
                    }
                }
                Hours { anchors.left: parent.left; anchors.right: parent.right; anchors.bottom: parent.bottom; s: card.s; count: 6 }
            }
            back: Item {
                anchors.fill: parent
                ColumnLayout {
                    anchors.fill: parent
                    spacing: 4 * card.s
                    RowLayout {
                        Layout.fillWidth: true
                        Txt { Layout.fillWidth: true; text: Lingua.t("Prossimi giorni"); size: 13 * card.s; font.weight: Font.DemiBold }
                        Txt { size: 12 * card.s; alpha: 0.75
                              text: Lingua.t("Percepita %1° · Umidità %2% · Vento %3 km/h", root.w.feels ?? "–", root.w.humidity ?? "–", root.w.wind ?? "–") }
                    }
                    Days { Layout.fillWidth: true; Layout.fillHeight: true; s: card.s; count: 4 }
                }
            }
        }

        // ---- grande: tutto insieme ----
        Item {
            id: bigView
            anchors.fill: parent; visible: card.big && root.w.temp !== undefined
            MouseArea { anchors.fill: parent; z: -1; cursorShape: Qt.PointingHandCursor
                        onClicked: root.adviceOn ? root.adviceOn = false : root.showAdvice() }
            readonly property real s: card.s
            readonly property bool alto: card.wide || height >= 390 * s      // basso: alba e tramonto lasciano il posto ai giorni
            // colonna "adesso": luogo, temperatura, condizione, dettagli
            Item {
                id: nowCol
                anchors.left: parent.left; anchors.top: parent.top
                width: card.wide ? Math.min(parent.width * 0.42, 330 * bigView.s) : parent.width
                height: card.wide ? parent.height : nowBox.height + 14 * bigView.s + chips.height
                Item {
                    id: nowBox; width: parent.width; height: nowLeft.height
                    Column {
                        id: nowLeft; anchors.left: parent.left; spacing: 0
                        Place { s: bigView.s }
                        Txt { text: (root.w.temp ?? "–") + "°"; display: true; size: 64 * bigView.s; font.weight: Font.Light; lineHeight: 0.95 }
                    }
                    Column {
                        anchors.right: parent.right; anchors.top: parent.top; spacing: 3 * bigView.s
                        Glyph { name: root.w.icon || "weather-clear"; width: 30 * bigView.s; height: width; anchors.right: parent.right }
                        Txt { anchors.right: parent.right; text: root.w.text || ""; size: 14 * bigView.s; font.weight: Font.DemiBold }
                        Txt {
                            anchors.right: parent.right; size: 12.5 * bigView.s; alpha: 0.75
                            text: root.w.days && root.w.days.length ? Lingua.t("Max %1°  Min %2°", root.w.days[0].max, root.w.days[0].min) : ""
                        }
                    }
                }
                Flow {
                    id: chips
                    anchors.left: parent.left; anchors.right: parent.right
                    anchors.top: nowBox.bottom; anchors.topMargin: 14 * bigView.s
                    spacing: 8 * bigView.s
                    Chip { s: bigView.s; icon: "temperature-normal"; value: (root.w.feels ?? "–") + "°"; label: Lingua.t("Percepita") }
                    Chip { s: bigView.s; icon: "raindrop"; value: (root.w.humidity ?? "–") + "%"; label: Lingua.t("Umidità") }
                    Chip { s: bigView.s; icon: "weather-windy"; value: (root.w.wind ?? "–") + " km/h"; label: Lingua.t("Vento") }
                    Chip { s: bigView.s; visible: !!root.w.sunrise && bigView.alto; icon: "weather-clear"; value: root.w.sunrise || ""; label: Lingua.t("Alba") }
                    Chip { s: bigView.s; visible: !!root.w.sunset && bigView.alto; icon: "weather-clear-night"; value: root.w.sunset || ""; label: Lingua.t("Tramonto") }
                }
            }
            // ore e giorni
            ColumnLayout {
                id: bigCol
                anchors.left: card.wide ? nowCol.right : parent.left; anchors.leftMargin: card.wide ? 22 * bigView.s : 0
                anchors.right: parent.right; anchors.bottom: parent.bottom
                anchors.top: card.wide ? parent.top : nowCol.bottom; anchors.topMargin: card.wide ? 0 : 16 * bigView.s
                spacing: 12 * bigView.s
                Rectangle { Layout.fillWidth: true; height: 1; color: Qt.rgba(1, 1, 1, 0.12); visible: !card.wide }
                Hours {
                    id: bigHours
                    Layout.fillWidth: true; s: bigView.s; showRain: true
                    count: Math.max(4, Math.min(12, Math.floor(width / (44 * bigView.s))))
                }
                Rectangle { Layout.fillWidth: true; height: 1; color: Qt.rgba(1, 1, 1, 0.12); visible: bigDays.count > 0 }
                // tanti giorni quanti ne stanno (fino a 7) sotto le ore
                Days {
                    id: bigDays
                    Layout.fillWidth: true; s: bigView.s
                    count: Math.max(0, Math.min(7, Math.floor((bigCol.height - bigHours.implicitHeight - 40 * bigView.s) / (30 * bigView.s))))
                    Layout.preferredHeight: count * 30 * bigView.s
                }
                Item { Layout.fillHeight: true }
            }
        }
    
        // ---- il consiglio: velo, animazione del tempo e una frase ----
        Item {
            id: adv
            anchors.fill: parent; anchors.margins: -18 * card.s
            visible: opacity > 0.01; opacity: root.adviceOn ? 1 : 0; z: 50
            Behavior on opacity { NumberAnimation { duration: 300 * Kirigami.Units.longDuration / 250; easing.type: Easing.OutCubic } }
            clip: true
            readonly property string fx: root.advice.effetto || ""
            readonly property real s: card.big ? card.s * 1.2 : 1
            Rectangle { anchors.fill: parent; radius: 26 * card.s
                        gradient: Gradient { GradientStop { position: 0; color: Qt.alpha(root.colors[0], 0.985) } GradientStop { position: 1; color: Qt.alpha(root.colors[1], 0.985) } } }
            MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: root.tap() }
            // pioggia / neve: gocce o fiocchi che cadono
            Repeater {
                model: adv.visible && (adv.fx === "pioggia" || adv.fx === "neve" || adv.fx === "lampi") ? 26 : 0
                Rectangle {
                    required property int index
                    readonly property bool snow: adv.fx === "neve"
                    width: snow ? 5 * adv.s : 1.6 * adv.s; height: snow ? width : 14 * adv.s; radius: width / 2
                    color: snow ? "white" : Qt.rgba(0.75, 0.85, 1, 0.75)
                    x: (index * 53 % 100) / 100 * adv.width; rotation: snow ? 0 : 12
                    opacity: 0.35 + (index % 5) / 8
                    NumberAnimation on y { from: -20; to: adv.height + 20; loops: Animation.Infinite; running: adv.visible
                                           duration: (snow ? 4200 : 900) + (index % 7) * (snow ? 500 : 90) }
                    SequentialAnimation on x { running: adv.visible && snow; loops: Animation.Infinite
                        NumberAnimation { to: (index * 53 % 100) / 100 * adv.width + 14; duration: 1400; easing.type: Easing.InOutSine }
                        NumberAnimation { to: (index * 53 % 100) / 100 * adv.width - 14; duration: 1400; easing.type: Easing.InOutSine } }
                }
            }
            // lampo: un bagliore ogni tanto
            Rectangle {
                anchors.fill: parent; color: "white"; opacity: 0; visible: adv.fx === "lampi"
                SequentialAnimation on opacity { running: adv.visible && adv.fx === "lampi"; loops: Animation.Infinite
                    PauseAnimation { duration: 1600 } NumberAnimation { to: 0.35; duration: 60 } NumberAnimation { to: 0; duration: 140 }
                    NumberAnimation { to: 0.2; duration: 50 } NumberAnimation { to: 0; duration: 300 } }
            }
            // stelle che brillano
            Repeater {
                model: adv.visible && adv.fx === "stelle" ? 22 : 0
                Rectangle {
                    required property int index
                    width: (1.5 + index % 3) * adv.s; height: width; radius: width / 2; color: "white"
                    x: (index * 37 % 100) / 100 * adv.width; y: (index * 61 % 70) / 100 * adv.height
                    SequentialAnimation on opacity { running: adv.visible; loops: Animation.Infinite
                        NumberAnimation { to: 0.15; duration: 700 + index * 60 } NumberAnimation { to: 0.9; duration: 700 + index * 60 } }
                }
            }
            // il simbolo del tempo: entra rimbalzando e poi galleggia
            Item {
                id: hero
                width: 64 * adv.s; height: width
                x: (adv.width - width) / 2
                y: adv.height * 0.18
                Rectangle {     // raggi del sole che ruotano
                    anchors.centerIn: parent; width: parent.width * 1.7; height: width; radius: width / 2; color: "transparent"
                    visible: adv.fx === "sole"; border.width: 2 * adv.s; border.color: Qt.rgba(1, 0.9, 0.5, 0.35)
                    RotationAnimation on rotation { running: adv.visible; loops: Animation.Infinite; from: 0; to: 360; duration: 14000 }
                    scale: 1; SequentialAnimation on scale { running: adv.visible && adv.fx === "sole"; loops: Animation.Infinite
                        NumberAnimation { to: 1.12; duration: 1600; easing.type: Easing.InOutSine } NumberAnimation { to: 1; duration: 1600; easing.type: Easing.InOutSine } }
                }
                Glyph { anchors.fill: parent; name: root.w.icon || "weather-clear" }
                scale: root.adviceOn ? 1 : 0.4
                Behavior on scale { NumberAnimation { duration: 600 * Kirigami.Units.longDuration / 250; easing.type: Easing.OutBack; easing.overshoot: 2.2 } }
                SequentialAnimation on y { running: adv.visible; loops: Animation.Infinite
                    NumberAnimation { to: adv.height * 0.18 - 6 * adv.s; duration: 1500; easing.type: Easing.InOutSine }
                    NumberAnimation { to: adv.height * 0.18 + 6 * adv.s; duration: 1500; easing.type: Easing.InOutSine } }
                // nuvole e vento: ondeggia di lato
                SequentialAnimation on x { running: adv.visible && (adv.fx === "nuvole" || adv.fx === "vento" || adv.fx === "nebbia"); loops: Animation.Infinite
                    NumberAnimation { to: (adv.width - hero.width) / 2 + 16 * adv.s; duration: adv.fx === "vento" ? 700 : 2600; easing.type: Easing.InOutSine }
                    NumberAnimation { to: (adv.width - hero.width) / 2 - 16 * adv.s; duration: adv.fx === "vento" ? 700 : 2600; easing.type: Easing.InOutSine } }
            }
            Txt {
                id: advText
                anchors.left: parent.left; anchors.right: parent.right; anchors.margins: 26 * card.s
                anchors.top: hero.bottom; anchors.topMargin: 16 * adv.s + (root.adviceOn ? 0 : 14)
                Behavior on anchors.topMargin { NumberAnimation { duration: 500 * Kirigami.Units.longDuration / 250; easing.type: Easing.OutCubic } }
                horizontalAlignment: Text.AlignHCenter; wrapMode: Text.WordWrap
                text: root.advice.testo || ""; size: 15 * adv.s; font.weight: Font.DemiBold
            }
            Txt { anchors.horizontalCenter: parent.horizontalCenter; anchors.bottom: parent.bottom; anchors.bottomMargin: 22 * card.s
                  text: Lingua.t("Tocca per i prossimi giorni"); size: 12 * card.s; alpha: 0.6; visible: !card.big }
        }
    }
}
