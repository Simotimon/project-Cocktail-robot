"""관절 이동 궤적. 근거: docs/drive.md(병을 든 동안 170°/s = 2.97 rad/s)."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import numpy as np


def move_to(q_now: np.ndarray, q_goal: np.ndarray, duration: float, max_speed: float = 2.97) -> list[np.ndarray]:
    """지금 관절에서 목표 관절까지 스텝(0.002 s)마다 관절 목표를 만든다.

    속도 한계를 넘으면 duration을 늘린다.

    Args:
        q_now: 지금 관절 7개(레일 m, 6축 rad).
        q_goal: 목표 관절 7개(레일 m, 6축 rad).
        duration: 원하는 이동 시간(s).
        max_speed: 6축 관절 속도 한계(rad/s).

    Returns:
        스텝마다 관절 목표 목록. 마지막 값은 q_goal.
    """
    raise NotImplementedError
