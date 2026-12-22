from abc import ABC, abstractmethod
from typing import Any


class ScoreRepositoryInterface(ABC):
    """Kontrak akses data penilaian tempat belajar."""

    @abstractmethod
    def get_place(self, place_id: int) -> Any | None: ...

    @abstractmethod
    def get_criteria(self, criteria_id: int) -> Any | None: ...

    @abstractmethod
    def get_score(self, place_id: int, criteria_id: int) -> Any | None: ...

    @abstractmethod
    def get_score_by_id(self, score_id: int) -> Any | None: ...

    @abstractmethod
    def get_scores_for_place(self, place_id: int) -> list[Any]: ...

    @abstractmethod
    def add(self, entity: Any) -> None: ...

    @abstractmethod
    def delete(self, entity: Any) -> None: ...

    @abstractmethod
    def add_audit(self, actor_id: int | None, activity: str, description: str) -> None: ...

    @abstractmethod
    def commit(self) -> None: ...

    @abstractmethod
    def refresh(self, entity: Any) -> None: ...

    @abstractmethod
    def rollback(self) -> None: ...
