"""역기구학. 근거: docs/mechanism.md(레일 + UR5e, 손목2 +90° 고정)."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import numpy as np


def solve(target: tuple[float, float, float, float, float], reference: np.ndarray | None = None) -> np.ndarray | None:
    """손끝 목표에 닿는 관절 값을 구한다.

    Args:
        target: 손끝 목표 (x, y, z, yaw, pitch). x · y · z는 m, yaw · pitch는 rad.
        reference: 가까운 해를 고를 기준 관절 7개. None이면 home 자세.

    Returns:
        관절 7개. [0] 레일(m, 0~1.2), [1:7] 6축(rad). 닿지 않으면 None.
    """
    raise NotImplementedError
