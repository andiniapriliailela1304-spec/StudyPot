from abc import ABC, abstractmethod
from typing import Any


class SAWRepositoryInterface(ABC):
    """Kontrak pengambilan data untuk perhitungan SAW."""

    @abstractmethod
    def get_active_verified_places(self) -> list[Any]: ...

    @abstractmethod
    def get_verified_place(self, place_id: int) -> Any | None: ...

    @abstractmethod
    def get_criteria(self) -> list[Any]: ...

    @abstractmethod
    def get_scores(self, place_ids: list[int], criteria_ids: list[int]) -> list[Any]: ...
