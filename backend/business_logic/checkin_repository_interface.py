from abc import ABC, abstractmethod
from datetime import datetime
from typing import Any


class CheckinRepositoryInterface(ABC):
    """Kontrak akses data untuk proses sesi belajar."""

    @abstractmethod
    def get_student(self, user_id: int) -> Any | None: ...

    @abstractmethod
    def get_seat_by_qr(self, qr_token: str) -> Any | None: ...

    @abstractmethod
    def get_place(self, place_id: int) -> Any | None: ...

    @abstractmethod
    def get_active_for_user(self, user_id: int, now: datetime | None = None) -> Any | None: ...

    @abstractmethod
    def count_extensions(self, checkin_id: int) -> int: ...

    @abstractmethod
    def get_checkin_for_checkout(self, user_id: int) -> Any | None: ...

    @abstractmethod
    def get_expired(self, now: datetime) -> list[Any]: ...

    @abstractmethod
    def get_seat(self, seat_id: int) -> Any | None: ...

    @abstractmethod
    def add(self, entity: Any) -> None: ...

    @abstractmethod
    def add_audit(self, user_id: int, activity: str, description: str) -> None: ...

    @abstractmethod
    def commit(self) -> None: ...

    @abstractmethod
    def refresh(self, entity: Any) -> None: ...

    @abstractmethod
    def rollback(self) -> None: ...

    @abstractmethod
    def get_history(self, user_id: int) -> list[dict]: ...
