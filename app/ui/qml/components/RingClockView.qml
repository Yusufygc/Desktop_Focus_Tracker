import QtQuick
import QtQuick.Layouts

// Özelleştirilebilir dairesel halka saat görünümü (kart ve Zen tam ekran modu destekli).
Item {
    id: root
    clip: true

    property string timeText: "25:00"
    property string phaseLabel: "ODAK"
    property string subtitleText: ""
    property real progress: 0.0
    property bool isCountdownMode: true
    property bool isBreakPhase: false
    property bool isTimeUp: false
    property bool showCheckIcon: false
    property bool isZenMode: false

    readonly property real dialSize: Math.max(
        150,
        Math.min(width - 16, height - 16, isZenMode ? 480 : 280)
    )
    readonly property color resolvedDigitColor: timerSettings ? timerSettings.digitColor : Theme.primary
    readonly property color resolvedRingColor: timerSettings ? timerSettings.ringColor : Theme.primary
    readonly property color resolvedTrackColor: timerSettings ? timerSettings.ringTrackColor : Theme.surface3
    readonly property color resolvedBackdropColor: timerSettings ? timerSettings.backdropColor : "#0b0c0e"
    readonly property string resolvedFontFamily: timerSettings ? timerSettings.fontFamily : "Consolas"

    function requestRepaint() {
        if (arc.visible) arc.requestPaint()
    }

    onProgressChanged: requestRepaint()
    onIsCountdownModeChanged: requestRepaint()
    onIsBreakPhaseChanged: requestRepaint()
    onWidthChanged: requestRepaint()
    onHeightChanged: requestRepaint()

    Connections {
        target: Theme
        function onThemeChanged() { root.requestRepaint() }
    }

    Connections {
        target: timerSettings
        function onTimerSettingsChanged() { root.requestRepaint() }
    }

    Item {
        id: dialBox
        anchors.centerIn: parent
        width: root.dialSize
        height: root.dialSize

        Canvas {
            id: arc
            anchors.fill: parent
            visible: root.visible
            onVisibleChanged: if (visible) requestPaint()

            onPaint: {
                var ctx = getContext("2d")
                ctx.clearRect(0, 0, width, height)

                var cx = width / 2
                var cy = height / 2
                var lineW = Math.max(12, Math.round(width * (root.isCountdownMode ? 0.068 : 0.16)))
                var r = Math.max(40, (Math.min(width, height) / 2) - lineW - 4)

                // Normal kart modunda açık temada bile koyu preset rakamlarının okunabilmesi için iç disk
                if (!root.isZenMode) {
                    ctx.beginPath()
                    ctx.arc(cx, cy, r + lineW * 0.65, 0, Math.PI * 2)
                    ctx.fillStyle = root.resolvedBackdropColor
                    ctx.fill()
                }

                if (root.isCountdownMode) {
                    var startA = -Math.PI / 2

                    ctx.beginPath()
                    ctx.arc(cx, cy, r, 0, Math.PI * 2)
                    ctx.strokeStyle = root.resolvedTrackColor
                    ctx.lineWidth = lineW
                    ctx.stroke()

                    if (root.progress > 0) {
                        ctx.beginPath()
                        ctx.arc(cx, cy, r, startA, startA + 2 * Math.PI * Math.min(1.0, root.progress))
                        var grad = ctx.createLinearGradient(0, 0, width, height)
                        if (root.isBreakPhase) {
                            grad.addColorStop(0, Theme.success)
                            grad.addColorStop(1, Theme.info)
                        } else {
                            grad.addColorStop(0, root.resolvedRingColor)
                            grad.addColorStop(1, Qt.lighter(root.resolvedRingColor, 1.18))
                        }
                        ctx.strokeStyle = grad
                        ctx.lineWidth = lineW
                        ctx.lineCap = "round"
                        ctx.stroke()
                    }
                } else {
                    ctx.save()
                    ctx.beginPath()
                    ctx.arc(cx, cy, r, 0, Math.PI * 2)
                    ctx.strokeStyle = root.resolvedRingColor
                    ctx.lineWidth = lineW
                    ctx.globalAlpha = 0.22
                    ctx.stroke()
                    ctx.restore()
                }
            }
        }

        ColumnLayout {
            anchors.centerIn: parent
            width: dialBox.width * 0.72
            spacing: root.isZenMode ? 6 : 2

            Text {
                Layout.alignment: Qt.AlignHCenter
                text: root.phaseLabel
                color: root.resolvedDigitColor
                opacity: 0.68
                font.pixelSize: Math.max(12, Math.round(root.dialSize * 0.052))
                font.letterSpacing: 3
            }

            Text {
                id: timerLabel
                Layout.alignment: Qt.AlignHCenter
                text: root.timeText
                color: root.isBreakPhase ? Theme.success : (root.isTimeUp ? Theme.dangerMuted : root.resolvedDigitColor)
                font.pixelSize: {
                    var factor = root.timeText.length > 5 ? 0.145 : 0.195
                    return Math.max(24, Math.round(root.dialSize * factor))
                }
                font.weight: Font.Bold
                font.family: root.resolvedFontFamily
            }

            RowLayout {
                Layout.alignment: Qt.AlignHCenter
                visible: root.subtitleText !== "" && (root.isCountdownMode || root.isZenMode)
                spacing: 4

                AppIcon {
                    name: "check"
                    size: root.isZenMode ? 14 : 12
                    color: root.resolvedDigitColor
                    opacity: 0.68
                    visible: root.showCheckIcon
                }

                Text {
                    text: root.subtitleText
                    color: root.resolvedDigitColor
                    opacity: 0.68
                    font.pixelSize: Math.max(12, Math.round(root.dialSize * 0.046))
                }
            }
        }
    }
}
