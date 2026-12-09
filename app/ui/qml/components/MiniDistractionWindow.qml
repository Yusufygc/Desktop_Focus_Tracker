import QtQuick
import QtQuick.Controls

// Mini moddayken ana pencereyi açmadan odak bozulması girmek için bağımsız pencere.
Window {
    id: miniDistWin

    signal saved(string category, string note)

    readonly property int fixedWidth: 380
    readonly property int targetHeight: Math.min(460, Math.max(360, form.implicitHeight + 48))

    width: fixedWidth
    height: targetHeight
    minimumWidth: fixedWidth
    maximumWidth: fixedWidth
    minimumHeight: targetHeight
    maximumHeight: targetHeight
    flags: Qt.Window | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint
    color: "transparent"

    onScreenChanged: {
        width = fixedWidth
        height = targetHeight
    }
    onWidthChanged: {
        if (width !== fixedWidth) width = fixedWidth
    }
    onHeightChanged: {
        if (height !== targetHeight) height = targetHeight
    }

    function openNear(anchorWin, bounds) {
        if (anchorWin && anchorWin.screen) {
            miniDistWin.screen = anchorWin.screen
        }
        form.prepareOpen()

        var winW = fixedWidth
        var winH = targetHeight
        var nx = bounds.x + Math.round((bounds.width - winW) / 2)
        var ny = bounds.y + Math.round((bounds.height - winH) / 2)

        if (anchorWin) {
            nx = anchorWin.x + Math.round((anchorWin.width - winW) / 2)
            var belowY = anchorWin.y + anchorWin.height + 8
            if (belowY + winH <= bounds.y + bounds.height) {
                ny = belowY
            } else {
                ny = anchorWin.y - winH - 8
            }
        }

        if (nx < bounds.x) nx = bounds.x
        if (nx + winW > bounds.x + bounds.width) nx = bounds.x + bounds.width - winW
        if (ny < bounds.y) ny = bounds.y
        if (ny + winH > bounds.y + bounds.height) ny = bounds.y + bounds.height - winH

        miniDistWin.x = nx
        miniDistWin.y = ny
        miniDistWin.show()
        miniDistWin.raise()
        miniDistWin.requestActivate()
    }

    Shortcut {
        sequences: [StandardKey.Cancel]
        enabled: miniDistWin.visible
        onActivated: miniDistWin.close()
    }

    Rectangle {
        anchors.fill: parent
        radius: 16
        gradient: Gradient {
            orientation: Gradient.Horizontal
            GradientStop { position: 0.0; color: Theme.danger }
            GradientStop { position: 1.0; color: Theme.primary }
        }

        Rectangle {
            anchors.fill: parent
            anchors.margins: 1
            radius: 15
            color: Theme.surface1

            MouseArea {
                anchors.fill: parent
                onPressed: (mouse) => {
                    if (mouse.button === Qt.LeftButton) {
                        miniDistWin.startSystemMove()
                    }
                }
            }

            DistractionForm {
                id: form
                anchors {
                    left: parent.left
                    right: parent.right
                    top: parent.top
                    margins: 24
                }
                onSaved: (category, note) => {
                    miniDistWin.saved(category, note)
                    miniDistWin.close()
                }
                onCancelled: miniDistWin.close()
            }
        }
    }
}
