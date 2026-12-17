pragma Singleton

import QtQuick

QtObject {
    readonly property color surface: "#ffffff"
    readonly property color surfaceAlt: "#f5f5f5"
    readonly property color textMuted: "#666666"
    readonly property color good: "#2e7d32"
    readonly property color bad: "#c62828"
    readonly property color warning: "#b26a00"

    readonly property int spacing: 12
    readonly property int margin: 20
    readonly property int radius: 8
    readonly property int rowHeight: 40
    readonly property int columnWidth: 100
    readonly property int panelHeight: 310
    readonly property int sideWidth: 280
    readonly property int fieldWidth: 70
    readonly property int titleSize: 24
    readonly property int animationMs: 250

    function statusColor(status: string): color {
        if (status === "passed")
            return good;
        if (status === "failed")
            return bad;
        return status === "error" ? warning : textMuted;
    }
}
