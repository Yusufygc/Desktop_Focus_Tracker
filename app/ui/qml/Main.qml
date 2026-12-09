import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "components"

ApplicationWindow {
    id: root
    width: AppConfig.windowDefaultWidth
    height: AppConfig.windowDefaultHeight
    minimumWidth: AppConfig.windowMinWidth
    minimumHeight: AppConfig.windowMinHeight
    visible: true
    title: Strings.appName

    background: Rectangle {
        color: Theme.surface0
    }

    function bringToFront() {
        if (miniWindow.visible) {
            miniWindow.show()
            miniWindow.raise()
            miniWindow.requestActivate()
            return
        }
        root.show()
        if (root.visibility === Window.Minimized) {
            root.showNormal()
        }
        root.raise()
        root.requestActivate()
    }

    function requestQuit() {
        if (sessionBridge.isActive) {
            if (miniWindow.visible) {
                root._restoreFromMini()
            } else {
                root.show()
                if (root.visibility === Window.Minimized) {
                    root.showNormal()
                }
            }
            root.raise()
            root.requestActivate()
            closeDialog.open()
            return
        }
        Qt.quit()
    }

    // Pencere kapatma (X): aktif seans yoksa uygulama tamamen kapanır.
    // Aktif seans varken önce onay diyaloğu açılır — "Kaydet & Çık" zaten Qt.quit() çağırıyor.
    onClosing: function(close) {
        if (sessionBridge.isActive) {
            close.accepted = false
            closeDialog.open()
            return
        }
        close.accepted = true
        Qt.quit()
    }

    function _isVirtualScreen(scr) {
        if (!scr || !scr.name) return false
        var n = scr.name.toLowerCase()
        return n.indexOf("vdd") !== -1 || n.indexOf("virtual") !== -1
    }

    function _getScreenBounds(win) {
        var target = win || root
        var cx = Math.round((target.x || 0) + (target.width || 0) / 2)
        var cy = Math.round((target.y || 0) + (target.height || 0) / 2)
        if (AppConfig && AppConfig.screenAvailableGeometry) {
            var g = AppConfig.screenAvailableGeometry(cx, cy)
            if (g && g.width > 0 && g.height > 0) {
                return g
            }
        }
        var scr = target.screen || root.screen
        var availW = (scr && scr.width > 0) ? scr.width : (Screen.width || 1920)
        var availH = (scr && scr.height > 0) ? scr.height : (Screen.height || 1080)
        var vx = (scr && scr.virtualX !== undefined) ? scr.virtualX : (Screen.virtualX || 0)
        var vy = (scr && scr.virtualY !== undefined) ? scr.virtualY : (Screen.virtualY || 0)
        return { x: vx, y: vy, width: availW, height: availH }
    }

    function _centerRootOnBounds(b) {
        var maxW = Math.max(400, b.width - 24)
        var maxH = Math.max(300, b.height - 64)
        var targetW = Math.min(Math.max(root.width, AppConfig.windowMinWidth), maxW)
        var targetH = Math.min(Math.max(root.height, AppConfig.windowMinHeight), maxH)
        if (root.width !== targetW) root.width = targetW
        if (root.height !== targetH) root.height = targetH
        root.x = b.x + Math.max(8, Math.round((b.width - targetW) / 2))
        root.y = b.y + Math.max(32, Math.round((b.height - targetH) / 2))
    }

    function _clampToScreen() {
        var primary = (Qt.application.screens && Qt.application.screens.length > 0) ? Qt.application.screens[0] : null
        if (primary && _isVirtualScreen(root.screen)) {
            root.screen = primary
        }

        if (root.visibility === Window.Maximized || root.visibility === Window.FullScreen) return

        var b = _getScreenBounds(root)
        var maxW = Math.max(AppConfig.windowMinWidth, b.width - 24)
        var maxH = Math.max(AppConfig.windowMinHeight, b.height - 48)
        if (root.width > maxW) root.width = Math.min(AppConfig.windowDefaultWidth, maxW)
        if (root.height > maxH) root.height = Math.min(AppConfig.windowDefaultHeight, maxH)

        if (root.x < b.x || root.x + root.width > b.x + b.width ||
            root.y < b.y + 24 || root.y + root.height + 38 > b.y + b.height) {
            root.x = b.x + Math.max(0, Math.round((b.width - root.width) / 2))
            root.y = b.y + Math.max(24, Math.round((b.height - root.height) / 2))
        }
    }

    Component.onCompleted: {
        _clampToScreen()
    }

    function _switchToMini() {
        if (root.screen) {
            miniWindow.screen = root.screen
        }
        var b = _getScreenBounds(root)
        var nx = root.x + Math.round((root.width - miniWindow.width) / 2)
        var ny = root.y + Math.round((root.height - miniWindow.height) / 2)
        if (nx < b.x) nx = b.x
        if (nx + miniWindow.width > b.x + b.width) nx = b.x + b.width - miniWindow.width
        if (ny < b.y) ny = b.y
        if (ny + miniWindow.height > b.y + b.height) ny = b.y + b.height - miniWindow.height
        miniWindow.x = nx
        miniWindow.y = ny
        root.hide()
        miniWindow.show()
    }

    function _restoreFromMini() {
        miniDistractionWindow.close()
        var b = _getScreenBounds(miniWindow)
        if (miniWindow.screen) {
            if (_isVirtualScreen(miniWindow.screen) && Qt.application.screens && Qt.application.screens.length > 0) {
                root.screen = Qt.application.screens[0]
            } else {
                root.screen = miniWindow.screen
            }
        }
        miniWindow.hide()
        if (root.visibility === Window.Maximized || root.visibility === Window.Minimized) {
            root.showNormal()
        }
        _centerRootOnBounds(b)
        root.show()
        root.raise()
        root.requestActivate()
        Qt.callLater(function() {
            if (root.visible && root.visibility !== Window.Maximized && root.visibility !== Window.FullScreen) {
                _centerRootOnBounds(b)
            }
        })
    }

    RowLayout {
        anchors.fill: parent
        spacing: 0

        Sidebar {
            id: sidebar
            objectName: "sidebar"
            Layout.preferredWidth: sidebar.collapsed ? 68 : 220
            Layout.fillHeight: true
            clip: true
            Behavior on Layout.preferredWidth {
                NumberAnimation { duration: 200; easing.type: Easing.OutCubic }
            }
            onTabChanged: function(index) { contentStack.currentIndex = index }
        }

        StackLayout {
            id: contentStack
            Layout.fillWidth: true
            Layout.fillHeight: true
            currentIndex: 0

            TrackerPage  { 
                id: trackerPage 
                onMiniModeRequested: root._switchToMini()
                onZenModeRequested:  zenOverlay.openZen()
                onTargetCompletedRequested: {
                    if (zenOverlay.visible) {
                        zenOverlay.closeZen()
                    }
                    if (miniWindow.visible) {
                        root._restoreFromMini()
                    }
                    root.raise()
                    root.requestActivate()
                }
            }
            AnalyticsPage {
                id: analyticsPage
                onVisibleChanged: if (visible) analyticsPage.reload()
            }
            FocusStatsPage {
                id: focusStatsPage
                onVisibleChanged: if (visible) focusStatsPage.reload()
            }
            HistoryPage {
                id: historyPage
                onVisibleChanged: if (visible) historyPage.reload()
            }
        }
    }

    FTDialog {
        id: closeDialog
        title: Strings.activeSessionTitle
        message: Strings.activeSessionMessage
        confirmText: Strings.saveAndExit
        cancelText: Strings.commonCancel
        onConfirmed: { sessionBridge.finishSessionSilent(); Qt.quit() }
    }

    MiniWindow {
        id: miniWindow
        onMaximizeRequested: {
            root._restoreFromMini()
        }
        onStartRequested: {
            sessionBridge.startSession(trackerPage.currentSubjectText)
        }
        onDistractionRequested: {
            if (miniDistractionWindow.visible) {
                miniDistractionWindow.close()
            } else {
                miniDistractionWindow.openNear(miniWindow, root._getScreenBounds(miniWindow))
            }
        }
        onFinishRequested: {
            root._restoreFromMini()
            trackerPage.triggerFinish()
        }
    }

    MiniDistractionWindow {
        id: miniDistractionWindow
        onSaved: (category, note) => sessionBridge.recordDistraction(category, note)
    }

    // ── Hata bildirimi ────────────────────────────────────────────
    Toast {
        id: errorToast
        anchors.fill: parent
    }

    Connections {
        target: sessionBridge
        function onErrorOccurred(msg) { errorToast.show(msg) }
        function onSessionFinished() { miniDistractionWindow.close() }
    }
    Connections { target: analyticsBridge; function onErrorOccurred(msg) { errorToast.show(msg) } }
    Connections { target: categoryBridge;  function onErrorOccurred(msg) { errorToast.show(msg) } }
    Connections { target: subjectBridge;   function onErrorOccurred(msg) { errorToast.show(msg) } }
    Connections { target: timerBridge;     function onErrorOccurred(msg) { errorToast.show(msg) } }
    Connections { target: focusStatsBridge; function onErrorOccurred(msg) { errorToast.show(msg) } }
    Connections { target: achievementBridge; function onErrorOccurred(msg) { errorToast.show(msg) } }

    UpdateDialog {
        id: updateDialog
    }

    ZenTimerOverlay {
        id: zenOverlay
        anchors.fill: parent
        z: 50
        timeText: trackerPage.currentClockText
        phaseLabel: trackerPage.currentPhaseLabel
        subtitleText: trackerPage.currentSubtitleText
        subjectName: trackerPage.currentSubjectText
        progress: trackerPage.currentProgress
        isCountdownMode: trackerPage.isCountdownMode
        isTimeUp: trackerPage.isTimeUp
        onStartRequested: sessionBridge.startSession(trackerPage.currentSubjectText)
        onDistractionRequested: trackerPage.openDistractionDialog()
        onFinishRequested: trackerPage.triggerFinish()
        onCustomizeRequested: trackerPage.openCustomizeDialog()
    }

    AppTrayIcon {
        mainWindow: root
    }
}
