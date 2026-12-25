/*
    SPDX-FileCopyrightText: 2016 David Edmundson <davidedmundson@kde.org>

    SPDX-License-Identifier: LGPL-2.0-or-later
*/

import QtQuick

import QtQuick.Layouts

import org.kde.plasma.components as PlasmaComponents3
import org.kde.kirigami as Kirigami

FocusScope {
    id: root

    /*
     * Any message to be displayed to the user, visible above the text fields
     */
    property alias notificationMessage: notificationsLabel.text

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

    signal userSelected()

    // ---- Mocha OS: campo password e pulsante d'accesso come nella lockscreen.
    // Il greeter li crea dentro questo schermo: qui si cambia solo il loro aspetto.
    Component {
        id: mgFieldBg
        Rectangle {
            readonly property bool mgMocha: true
            property Item f
            radius: height / 2
            color: f && f.activeFocus ? Qt.rgba(0.07, 0.07, 0.11, 0.66) : Qt.rgba(0.07, 0.07, 0.11, 0.5)
            border.width: f && f.activeFocus ? 2 : 1
            border.color: f && f.activeFocus ? Kirigami.Theme.focusColor : Qt.rgba(1, 1, 1, 0.13)
            Behavior on color { ColorAnimation { duration: 200 } }
            Behavior on border.color { ColorAnimation { duration: 200 } }
        }
    }
    Component {
        id: mgBtnBg
        Rectangle {
            readonly property bool mgMocha: true
            property Item b
            radius: height / 2
            color: b && b.down ? Qt.darker(Kirigami.Theme.focusColor, 1.25)
                 : (b && b.hovered ? Qt.lighter(Kirigami.Theme.focusColor, 1.12) : Kirigami.Theme.focusColor)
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
                c.implicitHeight = 46
                c.leftPadding = 20
                c.color = "#cdd6f4"
                // lo spazio premuto per svegliare la schermata non è il primo carattere della password.
                // activeFocus: con due monitor l'altra copia riceve il testo già scritto qui e non deve toccarlo
                if (c.echoMode !== TextInput.Normal)
                    c.textChanged.connect(() => { if (c.text === " " && c.activeFocus && root.loginScreenUiVisible === false) c.clear() })
                if (c.placeholderTextColor !== undefined) c.placeholderTextColor = Qt.rgba(0.80, 0.84, 0.96, 0.5)
            } else if (isGo && !(c.background && c.background.mgMocha)) {
                c.background = mgBtnBg.createObject(c, { b: c })
                c.icon.color = "#11111b"
                c.implicitWidth = 46; c.implicitHeight = 46
                if (c.Layout) { c.Layout.preferredWidth = 46; c.Layout.preferredHeight = 46 }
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
        fontSize: root.fontSize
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
            visible: root.authenticationTypeItem !== null
            children: [root.authenticationTypeItem]
        }

        PlasmaComponents3.Label {
            id: notificationsLabel
            font.pointSize: root.fontSize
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
