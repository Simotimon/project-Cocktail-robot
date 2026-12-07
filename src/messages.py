"""모듈끼리 주고받는 형식(docs/software.md '주고받는 형식').

단위: 시각 s, 길이 m, 각도 rad, 무게 g.
"""

from dataclasses import dataclass, field

import numpy as np


@dataclass
class Obs:
    """시뮬레이터가 상태 기계에 주는 관측 한 스텝.

    Attributes:
        time: 시뮬레이션 시각(s).
        q: 관절 7개. [0]은 레일 위치(m), [1:7]은 UR5e 6축(rad).
        tcp: 손끝 위치 (x, y, z)(m).
        contacts: 닿은 물체 이름 쌍 목록.
        scale_g: 저울 읽은 값 {"glass": g, "shaker": g}.
        rgb: 손목 카메라 색 영상 240×320×3. 찍지 않은 스텝은 None.
        depth: 손목 카메라 깊이 240×320(m). 찍지 않은 스텝은 None.
        stop: 안전 감시가 낸 정지 이유. 없으면 None.
    """

    time: float
    q: np.ndarray
    tcp: np.ndarray
    contacts: list[tuple[str, str]] = field(default_factory=list)
    scale_g: dict[str, float] = field(default_factory=dict)
    rgb: np.ndarray | None = None
    depth: np.ndarray | None = None
    stop: str | None = None


@dataclass
class Command:
    """상태 기계가 한 스텝에 내는 명령.

    Attributes:
        state: 지금 상태 이름(S0~S11, SX). docs/behavior.md.
        q_target: 관절 목표 7개. [0] 레일(m), [1:7] 6축(rad).
        grip: 집게 0(열림)~1(닫힘).
        machine: 셰이킹 머신 "idle", "clamp", "shake".
        capture: 이번 스텝에 손목 카메라로 찍을지.
    """

    state: str
    q_target: np.ndarray
    grip: float = 0.0
    machine: str = "idle"
    capture: bool = False
