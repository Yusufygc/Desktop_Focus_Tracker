"""
Session service.
"""
from datetime import datetime
from typing import Optional, List
from app.core.models.models import Session
from app.core.repositories.session_repo import SessionRepository

from app.core.exceptions import SessionError

class SessionService:
    def __init__(self, session_repo: SessionRepository):
        self._repo = session_repo
        self._active: Optional[Session] = None
        self._pause_remainder_sec: float = 0.0

    @property
    def active_session(self) -> Optional[Session]:
        return self._active

    @property
    def has_active(self) -> bool:
        return self._active is not None

    def start(self, subject: str) -> Session:
        if self.has_active:
            raise SessionError("Aktif seans zaten var.")
        session = Session(subject=subject)
        session.id = self._repo.insert(session)
        self._active = session
        self._pause_remainder_sec = 0.0
        return session

    def finish(self, notes: str = "") -> Session:
        if not self.has_active:
            raise SessionError("Aktif seans yok.")
        if self._active.is_paused:
            self._active.ended_at = max(self._active.started_at, self._active.last_paused_at)
            self._active.last_paused_at = None
        else:
            self._active.ended_at = datetime.now()
        self._active.notes = notes
        self._repo.update_end(
            self._active.id,
            self._active.ended_at,
            notes,
            self._active.total_distractions,
            total_paused_sec=self._active.total_paused_sec,
        )
        finished = self._active
        self._active = None
        self._pause_remainder_sec = 0.0
        return finished

    def increment_distraction_count(self) -> None:
        if self._active:
            self._active.total_distractions += 1

    def get_all_sessions(self) -> List[Session]:
        return self._repo.get_all()

    def get_sessions_since(self, since: datetime) -> List[Session]:
        return self._repo.get_since(since)

    def update_info(self, session_id: int, subject: str, notes: str) -> None:
        self._repo.update_info(session_id, subject, notes)

    def delete(self, session_id: int) -> None:
        self._repo.delete(session_id)

    def pause(self, at: Optional[datetime] = None) -> None:
        if not self.has_active or self._active.is_paused:
            return
        self._active.last_paused_at = at or datetime.now()
        self._repo.update_pause(self._active.id, self._active.total_paused_sec, self._active.last_paused_at)

    def resume(self) -> None:
        if not self.has_active or not self._active.is_paused:
            return
        raw_pause = max(0.0, (datetime.now() - self._active.last_paused_at).total_seconds())
        total_with_rem = raw_pause + self._pause_remainder_sec
        pause_dur = int(total_with_rem)
        self._pause_remainder_sec = total_with_rem - pause_dur
        self._active.total_paused_sec += pause_dur
        self._active.last_paused_at = None
        self._repo.update_pause(self._active.id, self._active.total_paused_sec, None)
