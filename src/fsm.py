"""상태 기계. 근거: docs/behavior.md(상태 S0~S11 · SX, 전이표 27줄)."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from messages import Command, Obs


class Fsm:
    """칵테일 한 잔을 만드는 상태 기계.

    Attributes:
        state: 지금 상태 이름(S0~S11, SX).
    """

    def __init__(self, targets: dict[str, float], kind: str) -> None:
        """주문 하나로 상태 기계를 만든다(시작 상태 S0).

        Args:
            targets: {재료: 목표량(ml)}. orders.recipe_targets()의 결과.
            kind: "build" 또는 "shake".
        """
        raise NotImplementedError

    def step(self, obs: Obs) -> Command:
        """관측 한 스텝을 받아 전이표대로 상태를 바꾸고 명령을 낸다.

        Args:
            obs: 이번 스텝 관측. obs.stop이 있으면 어느 상태든 SX(전이 26).

        Returns:
            Command(상태 이름, 관절 목표, 집게, 머신, 찍기).
        """
        raise NotImplementedError
