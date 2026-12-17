pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

ColumnLayout {
    id: page

    required property var session

    spacing: Theme.spacing

    RowLayout {
        spacing: Theme.margin

        StatusBadge {
            ok: page.session.serviceOnline
            label: ok ? "Service: online" : "Service: offline"
        }

        Label {
            text: "Waiting in queue: " + page.session.queueSize
            color: page.session.queueSize > 0 ? Theme.warning : Theme.textMuted
        }
    }

    RowLayout {
        spacing: Theme.margin
        Layout.fillWidth: true
        Layout.fillHeight: false
        Layout.preferredHeight: Theme.panelHeight

        ColumnLayout {
            Layout.fillWidth: true
            Layout.fillHeight: true

            Label {
                text: "1. Select devices"
                font.bold: true
            }

            ListView {
                id: deviceList

                model: page.session.deviceIds
                clip: true
                Layout.fillWidth: true
                Layout.fillHeight: true

                delegate: DeviceRow {
                    required property string modelData

                    width: deviceList.width
                    deviceId: modelData
                    device: page.session.devices[modelData]
                    locked: page.session.running
                    onToggled: checked => page.session.selectDevice(modelData, checked)
                }

                Label {
                    anchors.centerIn: parent
                    visible: deviceList.count === 0
                    text: "No devices yet. Start them: python -m device_sim"
                    color: Theme.textMuted
                }
            }
        }

        ColumnLayout {
            Layout.fillWidth: false
            Layout.preferredWidth: Theme.sideWidth
            Layout.fillHeight: true

            Label {
                text: "2. Fill in min or max"
                font.bold: true
            }

            ListView {
                id: limitList

                model: page.session.parameters
                clip: true
                Layout.fillWidth: true
                Layout.fillHeight: true

                delegate: RowLayout {
                    id: limitRow

                    required property string modelData

                    width: limitList.width
                    height: Theme.rowHeight

                    Label {
                        text: limitRow.modelData
                        Layout.fillWidth: true
                    }

                    Repeater {
                        model: ["min", "max"]

                        TextField {
                            id: limitField

                            required property string modelData

                            placeholderText: modelData
                            enabled: !page.session.running
                            Layout.preferredWidth: Theme.fieldWidth
                            // Not a binding: typing would break it.
                            Component.onCompleted: text = page.session.limit(limitRow.modelData, modelData)
                            onTextEdited: page.session.setLimit(limitRow.modelData, modelData, text)
                        }
                    }
                }

                Label {
                    anchors.centerIn: parent
                    visible: limitList.count === 0
                    text: "Select a device first"
                    color: Theme.textMuted
                }
            }
        }
    }

    RowLayout {
        spacing: Theme.spacing

        Label {
            text: "3. Start"
            font.bold: true
        }

        TextField {
            id: operatorField

            placeholderText: "Operator"
            enabled: !page.session.running
            Layout.fillWidth: true
        }

        Button {
            text: "Start"
            enabled: !page.session.running
            onClicked: page.session.start(operatorField.text)
        }

        Button {
            text: "Stop"
            enabled: page.session.running
            onClicked: page.session.stop()
        }
    }

    Label {
        text: page.session.message
        wrapMode: Text.WordWrap
        Layout.fillWidth: true
    }

    Label {
        text: "Results saved in the service"
        font.bold: true
    }

    ListView {
        id: sessionList

        model: page.session.sessions
        clip: true
        Layout.fillWidth: true
        Layout.fillHeight: true

        delegate: Rectangle {
            id: row

            required property int index
            required property var modelData

            width: sessionList.width
            height: Theme.rowHeight
            color: index % 2 === 0 ? Theme.surface : Theme.surfaceAlt

            RowLayout {
                anchors.fill: parent
                anchors.leftMargin: Theme.spacing
                anchors.rightMargin: Theme.spacing
                spacing: Theme.spacing

                Label {
                    text: new Date(row.modelData.started_at).toLocaleString(Qt.locale(), "yyyy-MM-dd HH:mm:ss")
                }

                Label {
                    text: row.modelData.device_id
                    Layout.preferredWidth: Theme.columnWidth
                }

                Label {
                    text: row.modelData.operator_name
                    elide: Text.ElideRight
                    Layout.preferredWidth: Theme.columnWidth
                }

                Label {
                    text: row.modelData.status
                    color: Theme.statusColor(row.modelData.status)
                    font.bold: true
                }

                Label {
                    text: row.modelData.error_reason || ""
                    color: Theme.textMuted
                    elide: Text.ElideRight
                    Layout.fillWidth: true
                }
            }
        }

        Label {
            anchors.centerIn: parent
            visible: sessionList.count === 0
            text: page.session.serviceOnline ? "No results yet" : "The service is offline"
            color: Theme.textMuted
        }
    }
}
