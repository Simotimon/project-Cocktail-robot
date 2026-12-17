"""저울 읽은 값 → 부피. 근거: docs/sensors.md(재료별 밀도)."""


def to_ml(grams: float, ingredient: str) -> float:
    """무게를 재료 밀도로 나눠 부피로 바꾼다.

    Args:
        grams: 저울이 잰 무게(g).
        ingredient: 재료 이름. 예: "gin".

    Returns:
        부피(ml).
    """
    raise NotImplementedError
