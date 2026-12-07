"""손목 카메라로 잔 · 병 찾기. 근거: docs/sensors.md(4.5 cm, 색 비율 0.25)."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import numpy as np


def locate(
    rgb: np.ndarray,
    depth: np.ndarray,
    expected: np.ndarray,
    colour: tuple[float, float, float],
) -> tuple[np.ndarray, float] | None:
    """지도 위치 근처에서 물체를 찾아 실제 위치와 색 일치 비율을 돌려준다.

    Args:
        rgb: 색 영상 240×320×3.
        depth: 깊이 240×320(m).
        expected: 지도 위치 (x, y, z)(m).
        colour: 기대 색 (r, g, b) 0~1.

    Returns:
        (위치 (x, y, z) m, 색 일치 비율 0~1). 못 찾거나 지도에서 0.045 m 넘게 벗어나면 None.
    """
    raise NotImplementedError
