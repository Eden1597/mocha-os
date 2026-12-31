import QtQuick
import QtQuick.Window
import Qt5Compat.GraphicalEffects
import org.kde.kirigami as Kirigami
import org.kde.plasma.components as PlasmaComponents
import org.kde.plasma.login as PlasmaLogin
import org.kde.plasma.workspace.keyboardlayout as Keyboards
import "MochaStyleData.js" as MS
import "MochaSfondo.js" as Sfondo
import "Lingua.js" as Lingua

// Mocha OS: il blocco schermo dentro la schermata di accesso. Stesse regole di lockui.py: se cambi là, cambia anche qui.
// Sta dietro a password e pulsanti, che restano quelli di KDE (vestiti in SessionManagementScreen.qml).
Item {
    id: b
    required property Item radice           // la schermata di KDE: uiVisible dice se la password si vede
    required property Item posto
    anchors.fill: parent
    z: -1

    readonly property bool sveglio: radice.uiVisible === true
    readonly property bool softwareRendering: GraphicsInfo.api === GraphicsInfo.Software
    property Item pila: null                // la pila di KDE con la pagina della password
    property Item piede: null
    readonly property Item pagina: pila ? pila.currentItem : null
    property bool uscita: false

    Component.onCompleted: Qt.callLater(cerca)
    function cerca() {
        for (const f of radice.children) {
            if (f.currentItem !== undefined && f.depth !== undefined) pila = f
            else if (f.oskActivated !== undefined) piede = f
        }
        if (piede) {
            riavvia.parent = piede; spegni.parent = piede
            for (const t of piede.children)     // la stessa scritta del blocco schermo
                if (t.icon && String(t.icon.name).startsWith("input-keyboard-virtual")) {
                    t.text = i18ndc("plasma_shell_org.kde.plasma.desktop", "Button to show/hide virtual keyboard", "Virtual Keyboard")
                    t.icon.name = Qt.binding(() => Keyboards.KWinVirtualKeyboard.visible ? "input-keyboard-virtual-on" : "input-keyboard-virtual-off")
                }
        }
    }
    // Nel blocco sotto la password ci sono «Sospendi» e «Cambia utente»: qui lo stesso. «Riavvia» e «Spegni», che all'accesso
    // servono, vanno in basso a destra. Si spostano solo se il piede c'è: altrimenti restano dove li mette KDE.
    onPaginaChanged: Qt.callLater(sistema)
    onPiedeChanged: Qt.callLater(sistema)
    property var sistemate: []
    function sistema() {
        if (!pagina || !piede || !pagina.actionItems || sistemate.includes(pagina)) return
        sistemate.push(pagina)
        for (const a of pagina.actionItems) {
            const n = a.icon ? String(a.icon.name) : ""
            if (n === "system-reboot" || n === "system-shutdown") a.visible = false
            else if (n === "system-user-prompt") { a.visible = false; cambia.createObject(a.parent) }
        }
    }
    // Come nel blocco si vede solo l'utente che entra. «Cambia utente» mostra gli altri; premuto ancora, lascia scrivere un nome.
    onSveglioChanged: if (!sveglio && pagina && pagina.tutti !== undefined) pagina.tutti = false
    Component {
        id: cambia
        ActionButton {
            text: Lingua.t("Cambia utente"); icon.name: "system-switch-user"
            onClicked: {
                if (b.pagina.userList.count > 1 && !b.pagina.tutti) { b.pagina.tutti = true; b.pagina.mainPasswordBox.forceActiveFocus() }
                else PlasmaLogin.GreeterState.loginState = PlasmaLogin.GreeterState.LoginState.UserPrompt
            }
        }
    }
    PlasmaComponents.ToolButton {
        id: riavvia
        text: Lingua.t("Riavvia"); icon.name: "system-reboot"; focusPolicy: Qt.TabFocus
        visible: PlasmaLogin.SessionManagement.canReboot
        onClicked: PlasmaLogin.SessionManagement.requestReboot(PlasmaLogin.SessionManagement.ConfirmationMode.Skip)
    }
    PlasmaComponents.ToolButton {
        id: spegni
        text: Lingua.t("Spegni"); icon.name: "system-shutdown"; focusPolicy: Qt.TabFocus
        visible: PlasmaLogin.SessionManagement.canShutdown
        onClicked: PlasmaLogin.SessionManagement.requestShutdown(PlasmaLogin.SessionManagement.ConfirmationMode.Skip)
    }

    Image {
        id: sfondo
        anchors.fill: parent
        source: Sfondo.file ? "file://" + Sfondo.file : ""
        fillMode: Image.PreserveAspectCrop
    }
    Item { id: finta }                      // la dissolvenza della password la fa già KDE; quella del piede sta qui sotto
    property real piedeK: sveglio && !uscita ? 1 : 0
    Behavior on piedeK { NumberAnimation { duration: b.uscita ? volo.tempo : Kirigami.Units.veryLongDuration; easing.type: Easing.InOutQuad } }
    Binding { target: b.piede; property: "opacity"; value: b.piedeK; when: b.piede !== null }
    WallpaperFader {
        id: sfocato
        anchors.fill: parent
        visible: sfondo.status === Image.Ready
        state: b.sveglio ? "on" : "off"
        mainStack: finta
        footer: finta
        clock: clock
        alwaysShowClock: true
        Component.onCompleted: source = sfondo
    }
    Aurora {
        id: aurora
        anchors.fill: parent
        visible: MS.s.aurora_visible !== false
        opacity: b.sveglio ? (MS.s.aurora_awake ?? 0.85) : (MS.s.aurora_idle ?? 1)
        Behavior on opacity { NumberAnimation { duration: 600 } }
    }
    Rectangle { id: velo; anchors.fill: parent; color: "black"; opacity: MS.s.bg_dim ?? 0; visible: opacity > 0 }

    DropShadow {
        id: clockShadow
        anchors.fill: clock
        source: clock
        scale: clock.scale
        transformOrigin: clock.transformOrigin
        visible: !b.softwareRendering && clock.visible && clock.verso === 0 && MS.s.clock_shadow !== false
        radius: MS.s.clock_shadowRadius ?? 7
        verticalOffset: MS.s.clock_shadowY ?? 0.8
        samples: 15
        spread: 0.2
        color: MS.s.clock_shadowColor ?? Qt.rgba(0, 0, 0, 0.7)
        opacity: b.sveglio ? 0 : 1
        Behavior on opacity { OpacityAnimator { duration: Kirigami.Units.veryLongDuration * 2; easing.type: Easing.InOutQuad } }
    }
    ModernClock {
        id: clock
        property Item shadow: clockShadow
        readonly property string anchorMode: MS.s.clock_anchor ?? "auto"
        readonly property string alignMode: MS.s.clock_align ?? "center"
        readonly property real edge: MS.s.clock_margin ?? 80
        readonly property real loginTop: b.pagina && b.pagina.userList ? b.pagina.userList.y + b.pila.y : 0
        readonly property real autoY: loginTop / 2 - height / 2
        visible: (MS.s.clock_visible !== false) && (anchorMode !== "auto" || autoY > 0)
        readonly property real restX: (alignMode === "left" ? edge : alignMode === "right" ? parent.width - width - edge : (parent.width - width) / 2)
           + (MS.s.clock_offsetX ?? 0)
        readonly property real restY: (anchorMode === "top" ? edge : anchorMode === "center" ? (parent.height - height) / 2
            : anchorMode === "bottom" ? parent.height - height - edge : autoY) + (MS.s.clock_offsetY ?? 0)
        readonly property real userScale: MS.s.clock_awakeScale ?? 1
        readonly property real loginHalf: Math.max(260, b.width > 0 ? Math.min(b.width, 520) / 2 : 260)
        readonly property real gap: 36
        readonly property real topMin: 28
        readonly property bool crossX: restX < parent.width / 2 + loginHalf && restX + width > parent.width / 2 - loginHalf
        readonly property bool clash: b.sveglio && crossX && loginTop > 0 && restY + height * userScale > loginTop - gap
        readonly property real fitScale: Math.max(0.35, Math.min(userScale, (loginTop - gap - topMin) / Math.max(1, height)))
        transformOrigin: clash ? Item.Bottom : Item.Center
        x: restX
        y: clash ? loginTop - gap - height : restY
        scale: clash ? fitScale : (b.sveglio ? userScale : 1)
        Behavior on y { NumberAnimation { duration: 450; easing.type: Easing.OutCubic } }
        Behavior on scale { NumberAnimation { duration: 450; easing.type: Easing.OutCubic } }
    }
    Loader {                                // il meteo a riposo: se manca, il resto c'è lo stesso
        id: ambient
        source: "Ambient.qml"
        anchors.horizontalCenter: clock.horizontalCenter
        y: clock.y + clock.height + 26
        Binding { target: ambient.item; property: "idle"; value: !b.sveglio; when: ambient.item !== null }
    }
    Volo { id: volo; anchors.fill: parent; clock: clock }

    // l'icona dell'utente segue la password
    readonly property Item utente: pagina && pagina.userListCurrentItem && pagina.userListCurrentItem.sbagliato ? pagina.userListCurrentItem : null
    readonly property Item campo: pagina && pagina.mainPasswordBox ? pagina.mainPasswordBox : null
    Binding { target: b.utente; property: "lettere"; value: b.campo ? b.campo.text.length : 0; when: b.utente !== null }

    Connections {
        target: PlasmaLogin.Authenticator
        function onLoginFailed() { if (b.utente) b.utente.sbagliato() }
        function onLoginSucceeded() {
            if (b.uscita) return
            if (b.utente) b.utente.dentro = true
            b.uscita = true
            if (Kirigami.Units.longDuration <= 1) return
            if (!volo.esci()) sfumaOrologio.start()
            sfuma.start()
        }
    }
    NumberAnimation { id: sfuma; targets: [sfocato, aurora, velo, ambient, b.pagina]; property: "opacity"; to: 0; duration: volo.tempo; easing.type: Easing.OutCubic }
    NumberAnimation { id: sfumaOrologio; targets: [clock, clockShadow]; property: "opacity"; to: 0; duration: volo.tempo; easing.type: Easing.OutCubic }
}
