    // ---- Mocha OS: orologio grande + utente
    Column {
        id: mochaHeader
        anchors {
            horizontalCenter: parent.horizontalCenter
            bottom: parent.verticalCenter
            bottomMargin: Kirigami.Units.gridUnit
        }
        spacing: 10
        opacity: 0
        transform: Translate { id: headRise; y: -18 }
        Component.onCompleted: headIn.start()
        ParallelAnimation {
            id: headIn
            NumberAnimation { target: mochaHeader; property: "opacity"; to: 1; duration: 420; easing.type: Easing.OutCubic }
            NumberAnimation { target: headRise; property: "y"; to: 0; duration: 520; easing.type: Easing.OutCubic }
        }

        property date now: new Date()
        Timer { interval: 1000; running: true; repeat: true; onTriggered: mochaHeader.now = new Date() }

        Item {   // sugli schermi bassi si rimpicciolisce: altrimenti esce dal bordo in alto
            visible: MS.s.logout_useLockClock === true
            anchors.horizontalCenter: parent.horizontalCenter
            readonly property real k: Math.max(0.3, Math.min(1, (mochaHeader.parent.height / 2 - Kirigami.Units.gridUnit * 3 - 90) / Math.max(1, orologio.implicitHeight)))
            width: orologio.implicitWidth * k; height: orologio.implicitHeight * k
            ModernClock { id: orologio; width: implicitWidth; height: implicitHeight; scale: parent.k; transformOrigin: Item.TopLeft }
        }
        Text {
            visible: MS.s.logout_useLockClock !== true
            anchors.horizontalCenter: parent.horizontalCenter
            text: Qt.formatTime(mochaHeader.now, "HH:mm")
            color: "#ffffff"
            font.family: "Inter"
            font.weight: MS.s.logout_clockWeight ?? Font.Thin
            font.pixelSize: MS.s.logout_clockSize ?? 112
            font.letterSpacing: 2
        }
        Text {
            visible: !(MS.s.logout_useLockClock === true && (MS.s.date_visible ?? true))      // la data è già nell'orologio
            anchors.horizontalCenter: parent.horizontalCenter
            text: Qt.locale().toString(mochaHeader.now, "dddd d MMMM").toUpperCase()
            color: "#ffffff"
            opacity: 0.7
            font.family: "Inter"
            font.pixelSize: 15
            font.letterSpacing: 4
        }
        Item { width: 1; height: 18 }
        Row {
            anchors.horizontalCenter: parent.horizontalCenter
            spacing: 12
            Rectangle {
                width: MS.s.logout_avatar ?? 40; height: width; radius: width / 2
                visible: width > 0
                anchors.verticalCenter: parent.verticalCenter
                color: Qt.alpha(Kirigami.Theme.highlightColor, 0.25)
                border.width: 2
                border.color: Kirigami.Theme.highlightColor
                clip: true
                Image {
                    id: mochaFace
                    anchors.fill: parent; anchors.margins: 2
                    source: kuser.faceIconUrl
                    fillMode: Image.PreserveAspectCrop
                    visible: false
                }
                Text {   // senza foto: l'iniziale, come nel menu
                    anchors.centerIn: parent
                    visible: mochaFace.status !== Image.Ready
                    text: (kuser.fullName || kuser.loginName).charAt(0).toUpperCase()
                    color: "#ffffff"; font.family: "Inter"; font.weight: Font.DemiBold; font.pixelSize: Math.round(parent.width * 0.42)
                }
                Kirigami.ShadowedTexture {
                    anchors.fill: parent; anchors.margins: 2
                    radius: width / 2
                    source: mochaFace
                    visible: mochaFace.status === Image.Ready
                }
            }
            Text {
                anchors.verticalCenter: parent.verticalCenter
                text: kuser.fullName || kuser.loginName
                color: "#ffffff"
                font.family: "Inter"
                font.pixelSize: 17
                font.weight: Font.DemiBold
            }
        }
    }
