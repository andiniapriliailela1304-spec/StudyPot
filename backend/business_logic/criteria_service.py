from business_logic.criteria_repository_interface import CriteriaRepositoryInterface


def create_criterion(
    repository: CriteriaRepositoryInterface,
    data: dict,
    actor_id: int | None = None,
):
    return repository.create(data, actor_id=actor_id)


def get_criteria(repository: CriteriaRepositoryInterface):
    return repository.get_all()


def update_criterion(
    repository: CriteriaRepositoryInterface,
    criterion_id: int,
    data: dict,
    actor_id: int | None = None,
):
    return repository.update(criterion_id, data, actor_id=actor_id)


def delete_criterion(
    repository: CriteriaRepositoryInterface,
    criterion_id: int,
    actor_id: int | None = None,
) -> bool:
    return repository.delete(criterion_id, actor_id=actor_id)
