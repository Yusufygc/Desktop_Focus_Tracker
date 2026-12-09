"""
SessionService unit testleri.
Repository katmanı mock'lanır; gerçek DB bağlantısı gerekmez.
"""

import unittest
from datetime import datetime, timedelta
from unittest.mock import patch, MagicMock

from app.core.models.models import Session
from app.services.session_service import SessionService
from app.core.exceptions import SessionError


class TestSessionServiceStart(unittest.TestCase):
    def setUp(self):
        self.mock_repo = MagicMock()


    def test_start_creates_active_session(self):
        self.mock_repo.insert.return_value = 1
        svc = SessionService(self.mock_repo)

        session = svc.start("Matematik")

        self.assertTrue(svc.has_active)
        self.assertEqual(svc.active_session.subject, "Matematik")
        self.assertEqual(session.id, 1)
        self.mock_repo.insert.assert_called_once()

    def test_start_when_already_active_raises(self):
        self.mock_repo.insert.return_value = 1
        svc = SessionService(self.mock_repo)
        svc.start("Matematik")

        with self.assertRaises(SessionError):
            svc.start("Fizik")

    def test_has_active_false_initially(self):
        svc = SessionService(self.mock_repo)
        self.assertFalse(svc.has_active)
        self.assertIsNone(svc.active_session)


class TestSessionServiceFinish(unittest.TestCase):
    def setUp(self):
        self.mock_repo = MagicMock()


    def test_finish_without_active_raises(self):
        svc = SessionService(self.mock_repo)
        with self.assertRaises(SessionError):
            svc.finish()

    def test_finish_clears_active_session(self):
        self.mock_repo.insert.return_value = 1
        svc = SessionService(self.mock_repo)
        svc.start("Kimya")

        svc.finish(notes="tamamlandı")

        self.assertFalse(svc.has_active)
        self.assertIsNone(svc.active_session)
        self.mock_repo.update_end.assert_called_once()

    def test_finish_returns_finished_session_with_notes(self):
        self.mock_repo.insert.return_value = 7
        svc = SessionService(self.mock_repo)
        svc.start("Fizik")

        finished = svc.finish(notes="iyi geçti")

        self.assertEqual(finished.id, 7)
        self.assertEqual(finished.notes, "iyi geçti")
        self.assertIsNotNone(finished.ended_at)

    def test_finish_passes_total_distractions_to_repo(self):
        self.mock_repo.insert.return_value = 3
        svc = SessionService(self.mock_repo)
        svc.start("Biyoloji")
        svc.increment_distraction_count()
        svc.increment_distraction_count()

        svc.finish(notes="")

        args, kwargs = self.mock_repo.update_end.call_args
        session_id, ended_at, notes, total_distractions = args
        self.assertEqual(session_id, 3)
        self.assertEqual(total_distractions, 2)
        self.assertEqual(kwargs.get("total_paused_sec"), 0)

    def test_finish_while_paused_caps_ended_at_to_last_paused_at(self):
        self.mock_repo.insert.return_value = 11
        svc = SessionService(self.mock_repo)
        session = svc.start("Matematik")
        session.started_at = datetime(2026, 12, 9, 10, 0, 0)
        paused_at = datetime(2026, 12, 9, 10, 20, 0)
        svc.pause()
        session.last_paused_at = paused_at

        finished = svc.finish(notes="duraklatılmışken bitti")

        self.assertEqual(finished.ended_at, paused_at)
        self.assertIsNone(finished.last_paused_at)
        self.assertEqual(finished.duration_seconds, 20 * 60)
        _, kwargs = self.mock_repo.update_end.call_args
        self.assertEqual(kwargs.get("total_paused_sec"), 0)

    def test_session_duration_subtracts_unclosed_pause_even_when_ended_at_set(self):
        started = datetime(2026, 12, 9, 9, 0, 0)
        paused = started + timedelta(minutes=15)
        ended = started + timedelta(hours=3)
        legacy_broken = Session(
            subject="Tarih",
            started_at=started,
            ended_at=ended,
            last_paused_at=paused,
            total_paused_sec=0,
        )

        self.assertEqual(legacy_broken.duration_seconds, 15 * 60)

    def test_fractional_pauses_accumulate_without_truncation_drift(self):
        self.mock_repo.insert.return_value = 12
        svc = SessionService(self.mock_repo)
        base = datetime(2026, 12, 9, 10, 0, 0)
        session = svc.start("Programlama")
        session.started_at = base

        for i in range(10):
            pause_at = base + timedelta(minutes=i * 2)
            resume_at = pause_at + timedelta(seconds=12, milliseconds=900)
            with patch("app.services.session_service.datetime") as mock_dt:
                mock_dt.now.return_value = pause_at
                svc.pause()
            with patch("app.services.session_service.datetime") as mock_dt:
                mock_dt.now.return_value = resume_at
                svc.resume()

        self.assertEqual(session.total_paused_sec, 129)

    def test_pause_accepts_explicit_timestamp_for_exact_target_cap(self):
        self.mock_repo.insert.return_value = 13
        svc = SessionService(self.mock_repo)
        session = svc.start("Fizik")
        exact_at = datetime(2026, 12, 9, 10, 25, 0)

        svc.pause(at=exact_at)

        self.assertEqual(session.last_paused_at, exact_at)


class TestSessionServiceDistractionCount(unittest.TestCase):
    def setUp(self):
        from unittest.mock import MagicMock
        self.mock_repo = MagicMock()


    def test_increment_increases_active_session_count(self):
        self.mock_repo.insert.return_value = 1
        svc = SessionService(self.mock_repo)
        svc.start("Tarih")

        svc.increment_distraction_count()
        svc.increment_distraction_count()

        self.assertEqual(svc.active_session.total_distractions, 2)

    def test_increment_noop_without_active_session(self):
        svc = SessionService(self.mock_repo)
        # Aktif seans yokken çağrılırsa exception fırlatmamalı, sessizce geçmeli.
        svc.increment_distraction_count()
        self.assertFalse(svc.has_active)


class TestSessionServiceHistory(unittest.TestCase):
    def setUp(self):
        from unittest.mock import MagicMock
        self.mock_repo = MagicMock()


    def test_get_all_sessions_delegates_to_repo(self):
        expected = ["session1", "session2"]
        self.mock_repo.get_all.return_value = expected
        svc = SessionService(self.mock_repo)

        result = svc.get_all_sessions()

        self.assertEqual(result, expected)
        self.mock_repo.get_all.assert_called_once()

    def test_get_sessions_since_delegates_to_repo(self):
        from datetime import datetime
        since = datetime(2026, 1, 1, 0, 0)
        expected = ["session1"]
        self.mock_repo.get_since.return_value = expected
        svc = SessionService(self.mock_repo)

        result = svc.get_sessions_since(since)

        self.assertEqual(result, expected)
        self.mock_repo.get_since.assert_called_once_with(since)


if __name__ == "__main__":
    unittest.main()
