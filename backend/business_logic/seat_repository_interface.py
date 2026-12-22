from abc import ABC, abstractmethod
from typing import Any


class SeatRepositoryInterface(ABC):
    """Kontrak akses data kursi."""

    @abstractmethod
    def get_active_place(self, place_id: int) -> Any | None: ...

    @abstractmethod
    def get_place(self, place_id: int) -> Any | None: ...

    @abstractmethod
    def get_seat_by_number(self, place_id: int, seat_number: str, exclude_id: int | None = None) -> Any | None: ...

    @abstractmethod
    def get_seat_by_id(self, seat_id: int, lock: bool = False) -> Any | None: ...

    @abstractmethod
    def get_seats_by_place(self, place_id: int) -> list[Any]: ...

    @abstractmethod
    def count_seats(self, place_id: int) -> int: ...

    @abstractmethod
    def has_checkin_history(self, seat_id: int) -> bool: ...

    @abstractmethod
    def add(self, entity: Any) -> None: ...

    @abstractmethod
    def delete(self, entity: Any) -> None: ...

    @abstractmethod
    def add_audit(self, actor_id: int | None, activity: str, description: str) -> None: ...

    @abstractmethod
    def flush(self) -> None: ...

    @abstractmethod
    def commit(self) -> None: ...

    @abstractmethod
    def refresh(self, entity: Any) -> None: ...

    @abstractmethod
    def rollback(self) -> None: ...
