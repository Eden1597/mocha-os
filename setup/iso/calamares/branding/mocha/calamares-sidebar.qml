// Installatore di Mocha OS: i passi. Fatto = segno di spunta, adesso = riquadro tenue come nelle altre finestre, dopo = più tenue.
import io.calamares.ui 1.0
import io.calamares.core 1.0
import QtQuick
import QtQuick.Layouts
import QtQuick.Shapes

Rectangle {
    id: lato
    anchors.fill: parent
    color: Branding.styleString(Branding.SidebarBackground)
    readonly property color testo: Branding.styleString(Branding.SidebarText)
    readonly property color accento: Branding.styleString(Branding.SidebarBackgroundCurrent)
    readonly property color sopra: Branding.styleString(Branding.SidebarTextCurrent)

    ColumnLayout {
        anchors { fill: parent; leftMargin: 12; rightMargin: 12; topMargin: 20; bottomMargin: 16 }
        spacing: 4

        RowLayout {
            Layout.leftMargin: 12; Layout.bottomMargin: 16
            spacing: 8
            Image { Layout.preferredWidth: 36; Layout.preferredHeight: 36; sourceSize: Qt.size(72, 72); fillMode: Image.PreserveAspectFit; smooth: true; source: "file:/" + Branding.imagePath(Branding.ProductLogo) }
            Text { text: "Mocha OS"; color: lato.testo; font.family: "Inter"; font.pixelSize: 16; font.weight: Font.Bold }
        }

        Repeater {
            model: ViewManager
            Rectangle {
                id: passo
                readonly property bool ora: index === ViewManager.currentStepIndex
                readonly property bool fatto: index < ViewManager.currentStepIndex
                Layout.fillWidth: true
                implicitHeight: 42; radius: 14
                color: ora ? Qt.alpha(lato.accento, 0.22) : "transparent"
                Accessible.role: Accessible.StaticText
                Accessible.name: display + (ora ? ", " + qsTr("current step") : fatto ? ", " + qsTr("done") : "")
                Item {
                    id: segno
                    anchors { left: parent.left; leftMargin: 12; verticalCenter: parent.verticalCenter }
                    width: 16; height: 16
                    Rectangle { visible: !passo.fatto; anchors.centerIn: parent; width: passo.ora ? 8 : 6; height: width; radius: width / 2; color: passo.ora ? lato.accento : Qt.alpha(lato.testo, 0.4) }
                    Shape {
                        visible: passo.fatto; anchors.fill: parent; preferredRendererType: Shape.CurveRenderer
                        ShapePath { strokeWidth: 2; strokeColor: lato.accento; fillColor: "transparent"; capStyle: ShapePath.RoundCap; joinStyle: ShapePath.RoundJoin
                            PathSvg { path: "M3 8.5 L6.6 12 L13 4.5" } }
                    }
                }
                Text {
                    anchors { left: segno.right; leftMargin: 8; right: parent.right; rightMargin: 12; verticalCenter: parent.verticalCenter }
                    text: display; elide: Text.ElideRight
                    color: passo.ora ? lato.accento : Qt.alpha(lato.testo, passo.fatto ? 1 : 0.75)
                    font.family: "Inter"; font.pixelSize: 14; font.weight: passo.ora ? Font.Bold : Font.Medium
                }
            }
        }

        Item { Layout.fillHeight: true }

        Text {
            id: voceInfo
            Layout.leftMargin: 12
            activeFocusOnTab: true
            Keys.onReturnPressed: debug.about(); Keys.onSpacePressed: debug.about()
            font.underline: activeFocus
            Accessible.role: Accessible.Button; Accessible.name: text; Accessible.onPressAction: debug.about()
            text: qsTr("About")
            color: Qt.alpha(lato.testo, info.containsMouse ? 1 : 0.75)
            font.family: "Inter"; font.pixelSize: 12
            MouseArea { id: info; anchors.fill: parent; anchors.margins: -8; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: debug.about() }
        }
    }
}
