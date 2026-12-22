from abc import ABC, abstractmethod
from typing import Any


class AuditRepositoryInterface(ABC):
    """Kontrak akses data audit yang digunakan business logic."""

    @abstractmethod
    def create(self, user_id: int | None, activity: str, description: str) -> Any:
        raise NotImplementedError

    @abstractmethod
    def get_all(self) -> list[Any]:
        raise NotImplementedError

    @abstractmethod
    def get_by_user(self, user_id: int) -> list[Any]:
        raise NotImplementedError

    @abstractmethod
    def get_request_logs(self) -> list[Any]:
        raise NotImplementedError
