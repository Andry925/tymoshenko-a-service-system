import QtQuick 2.15
import QtQuick.Controls 2.15
import QtQuick.Layouts 1.15

ApplicationWindow {
    id: root

    visible: true
    width: 900
    height: 600
    title: "Device Testing Manager"

    property var statistics: []

    function applyFilters() {
    controller.load_statistics(
        operatorField.text.trim(),
        deviceTypeField.text.trim(),
        dateFromField.text.trim(),
        dateToField.text.trim()
    )
}

    ColumnLayout {
        anchors.fill: parent
        anchors.margins: 20
        spacing: 15

        RowLayout {
            Layout.fillWidth: true

            Label {
                text: "Device Testing Statistics"
                font.pixelSize: 24
                Layout.fillWidth: true
            }

           Button {
                text: "Refresh"
                onClicked: root.applyFilters()
}
        }

        Label {
            id: statusLabel
            text: "Statistics not loaded yet"
        }
        RowLayout {
    Layout.fillWidth: true
    spacing: 10

    TextField {
        id: operatorField
        placeholderText: "Operator"
        Layout.fillWidth: true
    }

    TextField {
        id: deviceTypeField
        placeholderText: "Device type"
        Layout.fillWidth: true
    }

    TextField {
        id: dateFromField
        placeholderText: "From: YYYY-MM-DD"
        Layout.fillWidth: true
    }

    TextField {
        id: dateToField
        placeholderText: "To: YYYY-MM-DD"
        Layout.fillWidth: true
    }

    Button {
        text: "Apply"
        onClicked: root.applyFilters()
    }
}

        Rectangle {
            Layout.fillWidth: true
            Layout.fillHeight: true
            color: "#f5f5f5"
            radius: 8

            ColumnLayout {
                anchors.fill: parent
                anchors.margins: 12
                spacing: 0

                // Table header
                RowLayout {
                    Layout.fillWidth: true
                    Layout.preferredHeight: 40

                    Label {
                        text: "Device type"
                        font.bold: true
                        Layout.fillWidth: true
                    }

                    Label {
                        text: "Total"
                        font.bold: true
                        Layout.preferredWidth: 100
                    }

                    Label {
                        text: "Passed"
                        font.bold: true
                        Layout.preferredWidth: 100
                    }

                    Label {
                        text: "Failed"
                        font.bold: true
                        Layout.preferredWidth: 100
                    }
                }

                ListView {
                    id: statisticsList

                    Layout.fillWidth: true
                    Layout.fillHeight: true
                    clip: true

                    model: root.statistics

                    delegate: Rectangle {
                        width: statisticsList.width
                        height: 45

                        color: index % 2 === 0
                               ? "#ffffff" : "#f5f5f5"

                        RowLayout {
                            anchors.fill: parent

                            Label {
                                text: modelData.device_type
                                Layout.fillWidth: true
                            }

                            Label {
                                text: modelData.total_tests
                                Layout.preferredWidth: 100
                            }

                            Label {
                                text: modelData.successful_tests
                                Layout.preferredWidth: 100
                            }

                            Label {
                                text: modelData.failed_tests
                                Layout.preferredWidth: 100
                            }
                        }
                    }
                }
            }
        }
    }

    Connections {
        target: controller

        function onStatisticsLoaded(data) {
            root.statistics = data
            statusLabel.text = "Loaded " + data.length + " device types"
        }

        function onStatusChanged(message) {
            statusLabel.text = message
        }
    }
}