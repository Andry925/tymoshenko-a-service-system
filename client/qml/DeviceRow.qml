import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Rectangle {
    id: row

    required property string deviceId
    required property var device
    required property bool locked

    signal toggled(bool checked)

    height: Theme.rowHeight
    radius: Theme.radius
    color: device.selected ? Theme.surface : "transparent"

    RowLayout {
        anchors.fill: parent
        anchors.rightMargin: Theme.spacing
        spacing: Theme.spacing

        CheckBox {
            // Rows are recreated when a new device appears, the choice must stay.
            checked: row.device.selected
            enabled: !row.locked
            onToggled: row.toggled(checked)
        }

        StatusBadge {
            ok: row.device.online
            label: row.deviceId
        }

        Label {
            text: row.device.type
            Layout.preferredWidth: Theme.columnWidth
        }

        Label {
            text: row.device.online ? row.device.values : "no data"
            color: Theme.textMuted
            elide: Text.ElideRight
            Layout.fillWidth: true
        }

        Label {
            text: row.device.checking ? row.device.readings + " of 5" : row.device.status
            color: Theme.statusColor(row.device.status)
            font.bold: true
        }
    }
}
