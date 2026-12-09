"""
SessionBridge birim testleri.
SessionService/DistractionService constructor'dan enjekte edildiği için doğrudan Mock verilir.
"""

import os
import tempfile
import unittest
from unittest.mock import Mock

from app.bridge.session_bridge import SessionBridge
from app.core.models.models import Session


class TestSessionBridge(unittest.TestCase):

    def setUp(self):
        self.session_svc = Mock()
        self.distraction_svc = Mock()
        self.session_svc.has_active = False
        self._tmp_dir = tempfile.TemporaryDirectory()
        self._settings_path = os.path.join(self._tmp_dir.name, "test_settings.ini")
        self.bridge = SessionBridge(self.session_svc, self.distraction_svc, settings_path=self._settings_path)

    def tearDown(self):
        self._tmp_dir.cleanup()

    def test_start_session_calls_service_and_emits_sessionStarted(self):
        received = []
        self.bridge.sessionStarted.connect(lambda: received.append(True))

        self.bridge.startSession("Matematik")

        self.session_svc.start.assert_called_once_with("Matematik")
        self.assertEqual(len(received), 1)

    def test_start_session_defaults_empty_subject_to_genel(self):
        self.bridge.startSession("")
        self.session_svc.start.assert_called_once_with("Genel")

    def test_start_session_rejected_when_already_active(self):
        self.session_svc.has_active = True
        received_started = []
        received_error = []
        self.bridge.sessionStarted.connect(lambda: received_started.append(True))
        self.bridge.errorOccurred.connect(lambda msg: received_error.append(msg))

        self.bridge.startSession("Fizik")

        self.session_svc.start.assert_not_called()
        self.assertEqual(received_started, [])
        self.assertEqual(len(received_error), 1)

    def test_record_distraction_without_active_session_returns_empty(self):
        self.session_svc.active_session = None

        result = self.bridge.recordDistraction("Telefon", "not")

        self.assertEqual(result, "")
        self.distraction_svc.record.assert_not_called()

    def test_record_distraction_with_active_session_emits_distractionAdded(self):
        session = Session(subject="Matematik", id=1, total_distractions=1)
        self.session_svc.active_session = session
        received = []
        self.bridge.distractionAdded.connect(lambda count, cat, note: received.append((count, cat, note)))

        result = self.bridge.recordDistraction("Telefon", "not")

        self.distraction_svc.record.assert_called_once_with(1, "Telefon", "not")
        self.session_svc.increment_distraction_count.assert_called_once()
        self.assertEqual(result, "1")
        self.assertEqual(received, [(1, "Telefon", "not")])

    def test_finish_session_without_active_returns_empty_dict(self):
        self.session_svc.has_active = False

        result = self.bridge.finishSession("notlar")

        self.assertEqual(result, {})
        self.session_svc.finish.assert_not_called()

    def test_finish_session_with_active_emits_sessionFinished(self):
        session = Session(subject="Kimya", id=2, total_distractions=0)
        self.session_svc.has_active = True
        self.session_svc.active_session = session
        self.distraction_svc.get_for_session.return_value = []
        received = []
        self.bridge.sessionFinished.connect(lambda: received.append(True))

        result = self.bridge.finishSession("bitti")

        self.session_svc.finish.assert_called_once_with(notes="bitti")
        self.assertEqual(len(received), 1)
        self.assertEqual(result["subject"], "Kimya")

    def test_finish_session_uses_finished_session_duration_for_stats(self):
        from datetime import datetime, timedelta
        started = datetime(2026, 12, 9, 9, 0, 0)
        active = Session(subject="Fizik", id=9, started_at=started, last_paused_at=started + timedelta(minutes=10))
        finished = Session(subject="Fizik", id=9, started_at=started, ended_at=started + timedelta(minutes=10))
        self.session_svc.has_active = True
        self.session_svc.active_session = active
        self.session_svc.finish.return_value = finished
        self.distraction_svc.get_for_session.return_value = []

        result = self.bridge.finishSession("")

        self.assertEqual(result["durationSec"], 600)

    def test_pause_and_resume_session_emits_isPausedChanged(self):
        from datetime import datetime
        session = Session(subject="Tarih", id=3, last_paused_at=None)
        self.session_svc.has_active = True
        self.session_svc.active_session = session

        paused_changed = []
        self.bridge.isPausedChanged.connect(lambda: paused_changed.append(True))

        # Pause
        self.bridge.pauseSession()
        self.session_svc.pause.assert_called_once()
        self.assertEqual(len(paused_changed), 1)

        # Mock service updating paused state
        session.last_paused_at = datetime.now()
        self.assertTrue(self.bridge.isPaused)

        # Resume
        self.bridge.resumeSession()
        self.session_svc.resume.assert_called_once()
        self.assertEqual(len(paused_changed), 2)

        session.last_paused_at = None
        self.assertFalse(self.bridge.isPaused)

    def test_start_and_finish_session_emits_isPausedChanged(self):
        paused_changed = []
        self.bridge.isPausedChanged.connect(lambda: paused_changed.append(True))

        self.bridge.startSession("Biyoloji")
        self.assertEqual(len(paused_changed), 1)

        session = Session(subject="Biyoloji", id=4)
        self.session_svc.has_active = True
        self.session_svc.active_session = session
        self.distraction_svc.get_for_session.return_value = []

        self.bridge.finishSession("not")
        self.assertEqual(len(paused_changed), 2)

    def test_planned_minutes_countdown_emits_targetCompleted_and_pauses(self):
        from datetime import datetime, timedelta
        session = Session(
            subject="Matematik",
            id=5,
            started_at=datetime.now() - timedelta(seconds=60),
            last_paused_at=None,
        )
        self.session_svc.has_active = True
        self.session_svc.active_session = session

        self.bridge.setPlannedMinutes(1)
        self.assertEqual(self.bridge.plannedMinutes, 1)

        completed = []
        self.bridge.targetCompleted.connect(lambda: completed.append(True))

        self.bridge._elapsed = 59
        self.bridge._tick()

        self.assertEqual(self.bridge.elapsedSec, 60)
        self.session_svc.pause.assert_called_once()
        self.assertEqual(len(completed), 1)

    def test_planned_25min_target_completes_with_exact_1500_sec_after_pauses(self):
        from datetime import datetime, timedelta
        from unittest.mock import MagicMock
        from app.services.session_service import SessionService

        repo = MagicMock()
        repo.insert.return_value = 10
        svc = SessionService(repo)
        distraction_svc = MagicMock()
        distraction_svc.get_for_session.return_value = []
        bridge = SessionBridge(svc, distraction_svc, settings_path=self._settings_path)
        bridge.setPlannedMinutes(25)

        start_time = datetime.now() - timedelta(minutes=27, seconds=2)
        session = svc.start("Matematik")
        session.started_at = start_time
        session.total_paused_sec = 120  # 2 dk duraklatılmış, gerçek odak = 25 dk + 2 sn gecikme

        bridge._elapsed = 1499
        bridge._tick()

        self.assertEqual(bridge.elapsedSec, 1500)
        self.assertTrue(bridge.isPaused)
        self.assertEqual(bridge.peekStats()["durationSec"], 1500)
        result = bridge.finishSession("")
        self.assertEqual(result["durationSec"], 1500)

    def test_custom_pomodoro_durations_update_targets(self):
        self.bridge.setPomodoroFocusMinutes(50)
        self.bridge.setPomodoroShortBreakMinutes(10)
        self.bridge.setPomodoroLongBreakMinutes(20)

        self.assertEqual(self.bridge.pomodoroFocusMinutes, 50)
        self.assertEqual(self.bridge.pomodoroShortBreakMinutes, 10)
        self.assertEqual(self.bridge.pomodoroLongBreakMinutes, 20)

        self.bridge.isPomodoroMode = True
        self.assertEqual(self.bridge.pomodoroTarget, 50 * 60)

        self.bridge._pomodoro_state = "SHORT_BREAK"
        self.assertEqual(self.bridge.pomodoroTarget, 10 * 60)

        self.bridge._pomodoro_state = "LONG_BREAK"
        self.assertEqual(self.bridge.pomodoroTarget, 20 * 60)


if __name__ == "__main__":
    unittest.main()
