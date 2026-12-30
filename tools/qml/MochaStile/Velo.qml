import QtQuick
import QtQuick.Window

// Il velo dietro un dialogo. Nelle finestre col layout unico resta dentro il vetro, senza scurire il margine trasparente attorno.
Item {
    id: v
    readonly property bool dentro: !!Window.window && Window.window.cornice === true && Window.visibility !== Window.Maximized && Window.visibility !== Window.FullScreen
    Rectangle { anchors.fill: parent; anchors.margins: v.dentro ? 12 : 0; radius: v.dentro ? 32 : 0; color: Qt.rgba(0, 0, 0, 0.45) }
}
