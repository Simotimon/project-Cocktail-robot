"""붓다가 세울 때 정하기. 근거: docs/sensors.md, docs/behavior.md 전이 7 · 8."""


def tail_ml(k: float, tilt: float) -> float:
    """지금 기울기에서 병을 세우는 동안 더 나올 양.

    Args:
        k: 흐름 계수(ml/(rad·s)).
        tilt: 지금 병 기울기(rad).

    Returns:
        더 나올 양(ml).
    """
    raise NotImplementedError


def should_stop(poured_ml: float, tail_ml: float, target_ml: float) -> bool:
    """받은 양 + 더 나올 양이 목표에 닿으면 세운다.

    Args:
        poured_ml: 저울로 잰 받은 양(ml).
        tail_ml: 세우는 동안 더 나올 양(ml).
        target_ml: 목표량(ml).

    Returns:
        지금 세워야 하면 True.
    """
    raise NotImplementedError


def overflow(poured_ml: float, target_ml: float) -> bool:
    """넘침. 받은 양이 목표의 110%를 넘으면 True(전이 8 → 정지).

    Args:
        poured_ml: 받은 양(ml).
        target_ml: 목표량(ml).

    Returns:
        넘쳤으면 True.
    """
    raise NotImplementedError
