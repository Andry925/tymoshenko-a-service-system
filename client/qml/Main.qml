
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
                text: "Add result"

                onClicked: {
                    formStatus.text = ""
                    addDialog.open()
                }
            }

            Button {
                text: "Refresh"
                onClicked: root.applyFilters()
            }

            Button {
                text: "Delete result"

                onClicked: {
                    deleteStatus.text = ""
                    deleteDialog.open()
                }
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
                               ? "#ffffff"
                               : "#f5f5f5"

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

    Dialog {
        id: addDialog

        title: "Add test result"
        modal: true

        width: 400
        x: (parent.width - width) / 2
        y: (parent.height - height) / 2

        ColumnLayout {
            width: parent.width
            spacing: 10

            TextField {
                id: deviceField
                placeholderText: "Device type"
                Layout.fillWidth: true
            }

            TextField {
                id: operatorNameField
                placeholderText: "Operator name"
                Layout.fillWidth: true
            }

            TextField {
                id: testedAtField
                placeholderText: "YYYY-MM-DDTHH:MM:SS"
                Layout.fillWidth: true
            }

            CheckBox {
                id: passedField
                text: "Passed"
                checked: true
            }

            Label {
                id: formStatus
                text: ""
                wrapMode: Text.WordWrap
                Layout.fillWidth: true
            }

            RowLayout {
                Layout.alignment: Qt.AlignRight

                Button {
                    text: "Cancel"
                    onClicked: addDialog.close()
                }

                Button {
                    text: "Save"

                    onClicked: {
                        controller.add_test_result(
                            deviceField.text.trim(),
                            operatorNameField.text.trim(),
                            testedAtField.text.trim(),
                            passedField.checked
                        )
                    }
                }
            }
        }
    }

    Dialog {
        id: deleteDialog

        title: "Delete test result"
        modal: true

        width: 350
        x: (parent.width - width) / 2
        y: (parent.height - height) / 2

        ColumnLayout {
            width: parent.width
            spacing: 10

            Label {
                text: "Enter test result ID:"
            }

            SpinBox {
                id: deleteIdField
                from: 1
                to: 2147483647
                value: 1
                Layout.fillWidth: true
            }

            Label {
                id: deleteStatus
                text: ""
                wrapMode: Text.WordWrap
                Layout.fillWidth: true
            }

            RowLayout {
                Layout.alignment: Qt.AlignRight

                Button {
                    text: "Cancel"
                    onClicked: deleteDialog.close()
                }

                Button {
                    text: "Delete"

                    onClicked: {
                        controller.delete_test_result(deleteIdField.value)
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

            if (addDialog.visible) {
                formStatus.text = message
            }

            if (deleteDialog.visible) {
                deleteStatus.text = message
            }
        }

        function onResultCreated() {
            addDialog.close()

            deviceField.text = ""
            operatorNameField.text = ""
            testedAtField.text = ""
            passedField.checked = true

            root.applyFilters()
        }

        function onResultDeleted() {
            deleteDialog.close()
            root.applyFilters()
        }
    }
}
