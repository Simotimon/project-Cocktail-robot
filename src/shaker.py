"""셰이커 체결과 흔들기 인터록. 근거: docs/behavior.md 전이 13~17, docs/risk.md H-02 · H-07."""


def seated(pos_err: float, ang_err: float) -> bool:
    """거름 뚜껑이 셰이커에 제대로 끼워졌는지 본다.

    Args:
        pos_err: 끼운 위치 오차(m).
        ang_err: 끼운 각도 오차(rad).

    Returns:
        0.005 m · 5°(0.0873 rad) 안이면 True.
    """
    raise NotImplementedError


def interlock_ok(guard_clearance: float, clamp_closed: bool, curtain_ok: bool) -> bool:
    """흔들어도 되는지 본다.

    Args:
        guard_clearance: 팔과 가드 영역 사이 거리(m). 0 이하면 팔이 안에 있다.
        clamp_closed: 클램프가 잠겼는지.
        curtain_ok: 라이트 커튼이 끊기지 않았는지.

    Returns:
        셋 다 맞으면 True.
    """
    raise NotImplementedError
