"""MuJoCo 시뮬레이터 연결. 근거: docs/scene.md, docs/sensors.md, docs/drive.md.

다른 모듈은 MuJoCo를 직접 만지지 않고 이 파일의 Obs · Command만 쓴다.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import mujoco
    import numpy as np

    from messages import Command, Obs


def observe(model: mujoco.MjModel, data: mujoco.MjData) -> Obs:
    """지금 MuJoCo 상태를 관측으로 바꾼다(카메라 영상은 넣지 않는다).

    Args:
        model: v9 장면 모델.
        data: 지금 상태.

    Returns:
        Obs. 시각 s, 관절(레일 m, 6축 rad), 손끝 m, 접촉, 저울 g.
    """
    raise NotImplementedError


def capture(model: mujoco.MjModel, data: mujoco.MjData, renderer: mujoco.Renderer) -> tuple[np.ndarray, np.ndarray]:
    """손목 카메라(320×240, fovy 65°)로 한 장 찍는다.

    Args:
        model: v9 장면 모델.
        data: 지금 상태.
        renderer: 240×320 렌더러.

    Returns:
        (rgb 240×320×3 uint8, depth 240×320 m).
    """
    raise NotImplementedError


def apply(data: mujoco.MjData, cmd: Command) -> None:
    """명령을 구동기 입력(ctrl)에 쓴다.

    Args:
        data: 지금 상태. ctrl이 바뀐다.
        cmd: 관절 목표(레일 m, 6축 rad), 집게 0~1, 머신 명령.
    """
    raise NotImplementedError
