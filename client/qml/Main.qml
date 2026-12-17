import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

ApplicationWindow {
    id: window

    required property var controller
    required property var session

    visible: true
    width: 1000
    height: 720
    title: "Station Console"

    header: TabBar {
        id: tabs

        TabButton {
            text: "Session"
        }

        TabButton {
            text: "Statistics"
        }
    }

    StackLayout {
        anchors.fill: parent
        anchors.margins: Theme.margin
        currentIndex: tabs.currentIndex

        SessionPage {
            session: window.session
        }

        StatisticsPage {
            id: statisticsPage

            controller: window.controller
        }
    }

    // The table follows the real work: new results in the service reload it.
    Connections {
        target: window.session

        function onSessionsChanged() {
            statisticsPage.applyFilters();
        }
    }

    Connections {
        target: tabs

        function onCurrentIndexChanged() {
            if (tabs.currentIndex === 1)
                statisticsPage.applyFilters();
        }
    }
}
