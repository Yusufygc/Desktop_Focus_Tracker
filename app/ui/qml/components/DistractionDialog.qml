import QtQuick
import QtQuick.Controls

// Odak Bozuldu popup: kategori seç/yönet + not, saved(category, note) sinyali gönderir
Popup {
    id: root

    signal saved(string category, string note)

    anchors.centerIn: Overlay.overlay; width: 380; padding: 24; modal: true
    Overlay.modal: Rectangle { color: Theme.overlayDim }

    onOpened: form.prepareOpen()

    enter: Transition {
        NumberAnimation { property: "opacity"; from: 0;   to: 1;   duration: 200 }
        NumberAnimation { property: "scale";   from: 0.9; to: 1.0; duration: 220; easing.type: Easing.OutBack }
    }
    exit: Transition { NumberAnimation { property: "opacity"; from: 1; to: 0; duration: 150 } }

    background: Rectangle {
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
        }
    }

    contentItem: DistractionForm {
        id: form
        width: root.availableWidth
        onSaved: (category, note) => {
            root.saved(category, note)
            root.close()
        }
        onCancelled: root.close()
    }
}
