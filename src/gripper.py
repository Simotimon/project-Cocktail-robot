"""집게 확인. 근거: docs/sensors.md, docs/behavior.md 전이 6."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import numpy as np


def grasp_ok(tcp: np.ndarray, grip_point: np.ndarray) -> bool:
    """잡을 때 손끝이 잡을 자리에서 5 mm 안인지 본다.

    Args:
        tcp: 손끝 위치 (x, y, z)(m).
        grip_point: 물체의 잡을 자리 (x, y, z)(m).

    Returns:
        0.005 m 안이면 True.
    """
    raise NotImplementedError


def holding(contacts: list[tuple[str, str]], name: str) -> bool:
    """양쪽 손가락이 모두 물체에 닿아 있는지 본다.

    Args:
        contacts: 닿은 물체 이름 쌍 목록.
        name: 물체 이름. 예: "bottle_gin".

    Returns:
        두 손가락이 모두 닿아 있으면 True.
    """
    raise NotImplementedError
