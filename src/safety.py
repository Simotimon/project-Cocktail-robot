"""안전 감시(매 스텝). 근거: docs/risk.md H-01 · H-08, docs/drive.md, docs/behavior.md 전이 25 · 26."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import numpy as np


def predicted_stop_y(tcp_y: float, vy: float, stop_s: float) -> float:
    """지금 멈추기 시작하면 손끝이 설 y 위치(속도를 0까지 고르게 줄인다고 본다).

    Args:
        tcp_y: 손끝 y(m). 손님 쪽이 작다.
        vy: 손끝 y 속도(m/s).
        stop_s: 멈추는 데 걸리는 시간(s).

    Returns:
        멈출 y(m). 손님 쪽으로 움직일 때만 줄어든다.
    """
    raise NotImplementedError


def guest_ok(predicted_y: float) -> bool:
    """멈출 자리가 손님 쪽 경계에서 충분히 떨어졌는지 본다.

    Args:
        predicted_y: 멈출 y(m).

    Returns:
        0.07 m 이상이면 True.
    """
    raise NotImplementedError


def torque_ok(requested: np.ndarray, limits: np.ndarray) -> bool:
    """관절마다 요구 토크가 한계 아래인지 본다.

    Args:
        requested: 6축 요구 토크(N·m).
        limits: 6축 토크 한계(N·m). UR5e 150 · 150 · 150 · 28 · 28 · 28.

    Returns:
        모두 한계 아래면 True.
    """
    raise NotImplementedError


def state_timeout(state: str, elapsed: float) -> bool:
    """상태가 시간 제한을 넘었는지 본다(behavior.md 상태 표).

    Args:
        state: 상태 이름. 예: "S3".
        elapsed: 그 상태에 들어온 뒤 지난 시간(s).

    Returns:
        제한을 넘었으면 True. 제한이 없는 상태(S0, S11, SX)는 늘 False.
    """
    raise NotImplementedError


class Watchdog:
    """명령 끊김 · 추종 오차 · 한 단계 시간을 본다."""

    def ok(self, now: float, last_cmd: float, tracking_err: float, phase_s: float) -> bool:
        """와치독 세 조건을 모두 지키는지 본다.

        Args:
            now: 지금 시각(s).
            last_cmd: 마지막 명령 시각(s).
            tracking_err: 명령한 손끝과 실제 손끝 거리(m).
            phase_s: 지금 단계가 이어진 시간(s).

        Returns:
            명령 간격 0.05 s 이하, 추종 오차 0.010 m 이하, 단계 30 s 이하면 True.
        """
        raise NotImplementedError
