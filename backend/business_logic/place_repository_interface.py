from abc import ABC, abstractmethod
from typing import Any


class PlaceRepositoryInterface(ABC):
    """Kontrak penyimpanan data tempat belajar."""

    @abstractmethod
    def create(self, place_data: dict, actor_id: int | None = None) -> Any:
        raise NotImplementedError

    @abstractmethod
    def get_all_active(self) -> list[Any]:
        raise NotImplementedError

    @abstractmethod
    def get_all(self) -> list[Any]:
        raise NotImplementedError

    @abstractmethod
    def get_active_by_id(self, place_id: int) -> Any | None:
        raise NotImplementedError

    @abstractmethod
    def update(
        self, place_id: int, place_data: dict, actor_id: int | None = None
    ) -> Any | None:
        raise NotImplementedError

    @abstractmethod
    def deactivate(self, place_id: int, actor_id: int | None = None) -> Any | None:
        raise NotImplementedError
