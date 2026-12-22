from abc import ABC, abstractmethod
from typing import Any


class CriteriaRepositoryInterface(ABC):
    """Kontrak akses data kriteria tanpa ketergantungan pada ORM tertentu."""

    @abstractmethod
    def create(self, data: dict, actor_id: int | None = None) -> Any:
        raise NotImplementedError

    @abstractmethod
    def get_all(self) -> list[Any]:
        raise NotImplementedError

    @abstractmethod
    def update(self, criterion_id: int, data: dict, actor_id: int | None = None) -> Any | None:
        raise NotImplementedError

    @abstractmethod
    def delete(self, criterion_id: int, actor_id: int | None = None) -> bool:
        raise NotImplementedError
