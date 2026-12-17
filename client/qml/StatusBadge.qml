import QtQuick
import QtQuick.Controls

Row {
    id: badge

    required property string label
    required property bool ok

    spacing: 6

    Rectangle {
        width: 12
        height: 12
        radius: 6
        anchors.verticalCenter: parent.verticalCenter
        color: badge.ok ? Theme.good : Theme.bad

        Behavior on color {
            ColorAnimation {
                duration: Theme.animationMs
            }
        }
    }

    Label {
        text: badge.label
    }
}
