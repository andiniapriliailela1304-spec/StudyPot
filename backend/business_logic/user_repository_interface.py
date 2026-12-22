from abc import ABC, abstractmethod
from typing import Any


class UserRepositoryInterface(ABC):
    """Kontrak penyimpanan dan pencatatan aktivitas pengguna."""

    @abstractmethod
    def get_by_email(self, email: str) -> Any | None:
        raise NotImplementedError

    @abstractmethod
    def get_by_id(self, user_id: int) -> Any | None:
        raise NotImplementedError

    @abstractmethod
    def create_user(
        self, name: str, email: str, password_hash: str
    ) -> Any:
        raise NotImplementedError

    @abstractmethod
    def record_login(self, user: Any) -> None:
        raise NotImplementedError
