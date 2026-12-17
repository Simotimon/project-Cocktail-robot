"""주문 → 재료별 목표량. 근거: docs/requirements.md 레시피, docs/functions.md F-01."""


def recipe_targets(menu: str, custom: dict[str, float] | None = None) -> tuple[dict[str, float], str]:
    """메뉴와 맞춤 배율로 재료별 목표량과 만드는 방식을 돌려준다.

    Args:
        menu: 메뉴 이름. 예: "cuba_libre", "daiquiri".
        custom: 맞춤 배율 {재료: 배율}. 예: {"syrup": 0.5}. None이면 기본 레시피.

    Returns:
        ({재료: 목표량(ml)}, "build" 또는 "shake").

    Raises:
        KeyError: 없는 메뉴나 레시피에 없는 재료.
    """
    raise NotImplementedError
