import math

from business_logic.saw_repository_interface import SAWRepositoryInterface


def calculate_saw_details(repository: SAWRepositoryInterface) -> list[dict]:
    places = repository.get_active_verified_places()
    if not places:
        return []

    criteria = repository.get_criteria()
    if not criteria:
        raise ValueError("Kriteria rekomendasi belum tersedia")

    weight_total = sum(criterion.weight for criterion in criteria)
    if not math.isclose(weight_total, 1.0, rel_tol=0, abs_tol=1e-6):
        raise ValueError("Total bobot kriteria harus sama dengan 1.0")
    if any(criterion.weight <= 0 for criterion in criteria):
        raise ValueError("Bobot setiap kriteria harus lebih besar dari nol")
    if any(criterion.type.lower() not in {"benefit", "cost"} for criterion in criteria):
        raise ValueError("Jenis kriteria harus berupa benefit atau cost")

    place_ids = [place.id for place in places]
    criterion_ids = [criterion.id for criterion in criteria]
    scores = repository.get_scores(place_ids, criterion_ids)
    score_matrix: dict[tuple[int, int], float] = {}
    for score in scores:
        key = (score.place_id, score.criteria_id)
        if key in score_matrix:
            raise ValueError("Terdapat skor kriteria duplikat")
        if score.score <= 0:
            raise ValueError("Seluruh skor kriteria harus lebih besar dari nol")
        score_matrix[key] = score.score

    normalized_by_criterion: dict[int, dict[int, float]] = {}
    for criterion in criteria:
        values = {
            place.id: score_matrix.get((place.id, criterion.id))
            for place in places
        }
        missing_place = next(
            (place for place in places if values[place.id] is None),
            None,
        )
        if missing_place is not None:
            raise ValueError(
                f"Nilai {criterion.name} untuk {missing_place.name} belum lengkap"
            )

        criterion_type = criterion.type.lower()
        if criterion_type == "benefit":
            best_value = max(values.values())
            normalized_by_criterion[criterion.id] = {
                place_id: value / best_value
                for place_id, value in values.items()
            }
        else:
            best_value = min(values.values())
            normalized_by_criterion[criterion.id] = {
                place_id: best_value / value
                for place_id, value in values.items()
            }

    details = []
    for place in places:
        criteria_details = []
        preference = 0.0
        for criterion in criteria:
            score = score_matrix[(place.id, criterion.id)]
            normalized_score = normalized_by_criterion[criterion.id][place.id]
            contribution = normalized_score * criterion.weight
            preference += contribution
            criteria_details.append({
                "name": criterion.name,
                "type": criterion.type,
                "weight": criterion.weight,
                "score": score,
                "normalized_score": normalized_score,
                "contribution": contribution,
            })

        details.append({
            "place_id": place.id,
            "name": place.name,
            "address": place.address,
            "category": place.category,
            "score": round(preference, 4),
            "criteria": criteria_details,
        })

    details.sort(key=lambda result: result["score"], reverse=True)
    return details


def calculate_saw(repository: SAWRepositoryInterface) -> list[dict]:
    return [
        {key: value for key, value in result.items() if key != "criteria"}
        for result in calculate_saw_details(repository)
    ]
