from business_logic.place_repository_interface import PlaceRepositoryInterface


def create_place(
    repository: PlaceRepositoryInterface,
    place_data: dict,
    actor_id: int | None = None,
):
    return repository.create(place_data, actor_id)


def get_all_places(repository: PlaceRepositoryInterface):
    return repository.get_all_active()


def get_all_places_for_admin(repository: PlaceRepositoryInterface):
    return repository.get_all()


def get_place_by_id(repository: PlaceRepositoryInterface, place_id: int):
    return repository.get_active_by_id(place_id)


def update_place(
    repository: PlaceRepositoryInterface,
    place_id: int,
    place_data: dict,
    actor_id: int | None = None,
):
    return repository.update(place_id, place_data, actor_id)


def delete_place(
    repository: PlaceRepositoryInterface,
    place_id: int,
    actor_id: int | None = None,
):
    # Penghapusan dilakukan secara soft delete melalui repository.
    return repository.deactivate(place_id, actor_id)
