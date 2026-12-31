/*
    SPDX-FileCopyrightText: 2016 David Edmundson <davidedmundson@kde.org>

    SPDX-License-Identifier: LGPL-2.0-or-later
*/

import QtQuick

import QtQuick.Layouts

import org.kde.plasma.components as PlasmaComponents3
import org.kde.kirigami as Kirigami
import "MochaStyleData.js" as MS
import "Lingua.js" as Lingua

FocusScope {
    id: root

    /*
     * Any message to be displayed to the user, visible above the text fields
     */
    property string notificationMessage

    /*
     * A list of Items (typically ActionButtons) to be shown in a Row beneath the prompts
     */
    property alias actionItems: actionItemsLayout.children

    /*
     * Whether to show or hide the list of action items as a whole.
     */
    property alias actionItemsVisible: actionItemsLayout.visible

    /*
     * A model with a list of users to show in the view.
     * There are different implementations in sddm greeter (UserModel) and
     * KScreenLocker (SessionsModel), so some roles will be missing.
     *
     * type: {
     *  name: string,
     *  realName: string,
     *  homeDir: string,
     *  icon: string,
     *  iconName?: string,
     *  needsPassword?: bool,
     *  displayNumber?: string,
     *  vtNumber?: int,
     *  session?: string
     *  isTty?: bool,
     * }
     */
    property alias userListModel: userListView.model

    /*
     * Self explanatory
     */
    property alias userListCurrentIndex: userListView.currentIndex
    property alias userListCurrentItem: userListView.currentItem
    property bool showUserList: true

    property alias userList: userListView

    property real fontSize: Kirigami.Theme.defaultFont.pointSize + 2

    /*
     * The item used to indicate the type of authentication required, e.g. a password or fingerprint icon.
     */
    property Item authenticationTypeItem: null

    default property alias _children: innerLayout.children

    // ---- Mocha OS: gli stessi valori del blocco schermo (Mocha Studio), con gli stessi ripieghi di mainblock.py
    readonly property var ms: MS.s
    readonly property color accento: Kirigami.Theme.focusColor
    property bool tutti: false      // tutti gli utenti in fila, o solo quello che entra (Blocco.qml)
    // la pagina di KDE ridefinisce fontSize più piccolo: nel blocco vale questa misura
    readonly property real misuraTesto: Kirigami.Theme.defaultFont.pointSize + 2
    Binding {
        target: root.userListCurrentItem; property: "faceSize"
        when: root.userListCurrentItem !== null && (root.ms.avatar_size ?? 0) > 0
        value: root.ms.avatar_size ?? 112
    }
    Binding {
        target: root.userListCurrentItem; property: "nameFontSize"
        when: root.userListCurrentItem !== null && (root.ms.avatar_nameSize ?? 0) > 0
        value: root.ms.avatar_nameSize ?? 12
    }

    signal userSelected()

    // KWin a volte perde il rilascio dell'Invio che ha mandato la password sbagliata: per lui il tasto resta premuto, e del
    // prossimo Invio arriva qui solo il rilascio. Con una password scritta e non ancora mandata, quel rilascio vale come Invio.
    property bool invioArrivato: false
    Keys.onReleased: event => {
        if ((event.key !== Qt.Key_Return && event.key !== Qt.Key_Enter) || event.isAutoRepeat || invioArrivato) return
        const campo = root.mainPasswordBox
        if (campo && campo.activeFocus && campo.text.length > 0 && root.loginScreenUiVisible) campo.accepted()
    }

    // ---- Mocha OS: campo password e pulsante d'accesso come nella lockscreen.
    // Il greeter li crea dentro questo schermo: qui si cambia solo il loro aspetto.
    Component {
        id: mgFieldBg
        Rectangle {
            readonly property bool mgMocha: true
            property Item f
            readonly property bool acceso: f !== null && f.activeFocus
            radius: Math.min(height / 2, root.ms.pw_radius ?? 24)
            color: acceso ? (root.ms.pw_bgFocus ?? "#9e12121c") : (root.ms.pw_bg ?? "#7a12121c")
            border.width: acceso ? (root.ms.pw_focusBorder ?? 2) : (root.ms.pw_border ?? 1)
            border.color: acceso ? ((root.ms.pw_focusMode ?? "accent") === "accent" ? root.accento : (root.ms.pw_focusColor ?? "#80d7f0"))
                                 : (root.ms.pw_borderColor ?? "#1fffffff")
            Behavior on color { ColorAnimation { duration: 200 } }
            Behavior on border.color { ColorAnimation { duration: 200 } }
        }
    }
    Component {
        id: mgBtnBg
        Rectangle {
            readonly property bool mgMocha: true
            property Item b
            readonly property string mode: root.ms.btn_colorMode ?? "accent"
            readonly property color base: mode === "accent" ? root.accento
                                        : mode === "glass" ? (root.ms.pw_bg ?? "#7a12121c") : (root.ms.btn_color ?? "#80d7f0")
            radius: (root.ms.btn_shape ?? "circle") === "circle" ? height / 2 : (root.ms.btn_shape === "rounded" ? height / 4 : 0)
            color: b && b.down ? Qt.darker(base, 1.25) : b && b.hovered ? Qt.lighter(base, 1.12) : base
            border.width: mode === "glass" ? 1 : b && b.visualFocus ? 2 : 0
            border.color: mode === "glass" ? (root.ms.pw_borderColor ?? "#1fffffff") : "#cdd6f4"
            Behavior on color { ColorAnimation { duration: 150 } }
        }
    }
    function mgStyle(item, depth) {
        if (!item || depth > 5) return
        const kids = item.children || []
        for (let i = 0; i < kids.length; ++i) {
            const c = kids[i]
            const isField = c.echoMode !== undefined && c.background !== undefined
            const isGo = !isField && c.icon !== undefined && c.background !== undefined
                         && String(c.icon.name).indexOf("go-") === 0
            if (isField && !(c.background && c.background.mgMocha)) {
                c.background = mgFieldBg.createObject(c, { f: c })
                const pad = root.ms.pw_padX ?? 22
                c.implicitHeight = root.ms.pw_height ?? 48
                c.leftPadding = pad
                c.rightPadding = pad + 22
                c.color = root.ms.pw_text ?? "#cdd6f4"
                c.selectionColor = Qt.alpha(root.accento, 0.45)
                if ((root.ms.pw_textSize ?? 0) > 0) c.font.pointSize = root.ms.pw_textSize
                if ((root.ms.pw_width ?? 0) > 0 && c.Layout) c.Layout.minimumWidth = root.ms.pw_width
                if (c.echoMode !== TextInput.Normal && !["", "Password"].includes(root.ms.pw_placeholder ?? ""))   // «Password» è la scritta di serie: resta quella di KDE, già nella lingua giusta
                    c.placeholderText = root.ms.pw_placeholder
                // lo spazio premuto per svegliare la schermata non è il primo carattere della password.
                // activeFocus: con due monitor l'altra copia riceve il testo già scritto qui e non deve toccarlo
                if (c.echoMode !== TextInput.Normal)
                    c.textChanged.connect(() => { if (c.text === " " && c.activeFocus && root.loginScreenUiVisible === false) c.clear() })
                if (c.echoMode !== TextInput.Normal) {
                    c.textChanged.connect(() => { root.invioArrivato = false })
                    c.accepted.connect(() => { root.invioArrivato = true })
                }
                if (c.placeholderTextColor !== undefined) c.placeholderTextColor = Qt.rgba(0.80, 0.84, 0.96, 0.5)
            } else if (isGo && !(c.background && c.background.mgMocha)) {
                c.background = mgBtnBg.createObject(c, { b: c })
                const lato = root.ms.pw_height ?? 48, ico = root.ms.btn_iconSize ?? 22
                c.icon.color = root.ms.btn_icon ?? "#11111b"
                c.icon.width = ico; c.icon.height = ico
                c.implicitWidth = lato; c.implicitHeight = lato
                if (c.Layout) { c.Layout.preferredWidth = lato; c.Layout.preferredHeight = lato }
                if (item.spacing !== undefined) item.spacing = root.ms.btn_gap ?? 10
                if (root.ms.btn_visible === false) c.visible = false
            } else if (c.currentIndex !== undefined && c.model !== undefined && c.popup !== undefined && c.count < 2) {
                c.visible = false            // la scelta della sessione non serve se ce n'è una sola: nel blocco non c'è
            }
            mgStyle(c, depth + 1)
        }
    }
    Timer { id: mgLater; interval: 0; onTriggered: root.mgStyle(innerLayout, 0) }
    Component.onCompleted: mgLater.restart()

    function playHighlightAnimation() {
        bounceAnimation.start();
    }

    // FIXME: move this component into a layout, rather than abusing
    // anchors and implicitly relying on other components' built-in
    // whitespace to avoid items being overlapped.
    UserList {
        id: userListView
        visible: root.showUserList && y > 0
        anchors {
            bottom: parent.verticalCenter
            // We only need an extra bottom margin when text is constrained,
            // since only in this case can the username label be a multi-line
            // string that would otherwise overflow.
            bottomMargin: constrainText ? Kirigami.Units.gridUnit * 3 : 0
            left: parent.left
            right: parent.right
        }
        fontSize: root.misuraTesto
        soloUno: !root.tutti
        opacity: root.ms.avatar_visible === false ? 0 : 1
        // bubble up the signal
        onUserSelected: root.userSelected()
    }

    //goal is to show the prompts, in ~16 grid units high, then the action buttons
    //but collapse the space between the prompts and actions if there's no room
    //ui is constrained to 16 grid units wide, or the screen
    ColumnLayout {
        id: prompts
        anchors.top: parent.verticalCenter
        anchors.topMargin: Kirigami.Units.largeSpacing
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.bottom: parent.bottom

        RowLayout {
            Layout.maximumWidth: Kirigami.Units.gridUnit * 16
            Layout.alignment: Qt.AlignHCenter
            Layout.fillWidth: true
            Layout.fillHeight: false
            Layout.topMargin: Kirigami.Units.largeSpacing
            spacing: 0
            // sempre presente, anche vuota: nel blocco schermo tiene la password alla stessa altezza
            children: root.authenticationTypeItem ? [root.authenticationTypeItem] : []
        }

        PlasmaComponents3.Label {
            id: notificationsLabel
            // la frase di KDE non dice che cosa è andato storto: qui come nel blocco schermo
            text: root.notificationMessage.replace(i18nd("plasma_login", "Login Failed"), Lingua.t("Password sbagliata"))
            font.pointSize: root.misuraTesto
            Layout.maximumWidth: Kirigami.Units.gridUnit * 16
            Layout.alignment: Qt.AlignHCenter
            Layout.fillWidth: true
            horizontalAlignment: Text.AlignHCenter
            textFormat: Text.PlainText
            wrapMode: Text.WordWrap

            SequentialAnimation {
                id: bounceAnimation
                loops: 1
                PropertyAnimation {
                    target: notificationsLabel
                    properties: "scale"
                    from: 1.0
                    to: 1.1
                    duration: Kirigami.Units.longDuration
                    easing.type: Easing.OutQuad
                }
                PropertyAnimation {
                    target: notificationsLabel
                    properties: "scale"
                    from: 1.1
                    to: 1.0
                    duration: Kirigami.Units.longDuration
                    easing.type: Easing.InQuad
                }
            }
        }
        ColumnLayout {
            Layout.minimumHeight: implicitHeight
            Layout.maximumHeight: Kirigami.Units.gridUnit * 10
            Layout.maximumWidth: Kirigami.Units.gridUnit * 16
            Layout.alignment: Qt.AlignHCenter
            ColumnLayout {
                id: innerLayout
                Layout.alignment: Qt.AlignHCenter
                Layout.fillWidth: true
                spacing: 12
                onChildrenChanged: mgLater.restart()
            }
            Item {
                Layout.fillHeight: true
            }
        }
        Item {
            Layout.alignment: Qt.AlignHCenter
            implicitHeight: actionItemsLayout.implicitHeight
            implicitWidth: actionItemsLayout.implicitWidth
            GridLayout {
                id: actionItemsLayout
                visible: root.ms.actions_visible !== false
                anchors.centerIn: parent

                readonly property int spacing: Kirigami.Units.largeSpacing
                rowSpacing: spacing
                columnSpacing: spacing

                readonly property int buttonCount: visibleChildren.length
                readonly property int singleRowWidth: (children[0].implicitWidth * buttonCount) + (spacing * (buttonCount - 1))
                columns: singleRowWidth < root.width ? buttonCount : Math.ceil(buttonCount / 2)
            }
        }
        Item {
            Layout.fillHeight: true
        }
    }
}
