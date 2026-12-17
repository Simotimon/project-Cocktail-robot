"""D03 v0.4 요구사항 R-01~R-03 판정 테스트.

주문 하나 = 칵테일 1잔(CR-01). 빌드 150초 · 셰이크 240초 안에 서빙.
키는 "레시피/재료", 값은 ml.
"""

import pytest

from judge import judge_episode

# 기본 레시피 목표량 (docs/requirements.md '레시피와 목표량')
HIGHBALL = {"highball/whisky": 45.0, "highball/soda": 120.0}
DAIQUIRI = {"daiquiri/rum": 45.0, "daiquiri/lime": 20.0, "daiquiri/syrup": 15.0}

# 맞춤 주문: 다이키리 "덜 달게" → 설탕 시럽 50%
CUSTOM = {**DAIQUIRI, "daiquiri/syrup": 7.5}


# R-01 목표량 ±10% 이내 -------------------------------------------------

def test_exact_pour_is_success():
    assert judge_episode(DAIQUIRI, dict(DAIQUIRI), dropped=0, elapsed_s=200.0, kind="shake")
    assert judge_episode(HIGHBALL, dict(HIGHBALL), dropped=0, elapsed_s=120.0, kind="build")


def test_error_exactly_10_percent_is_success():
    assert judge_episode(DAIQUIRI, {**DAIQUIRI, "daiquiri/syrup": 16.5}, dropped=0, elapsed_s=200.0, kind="shake")
    assert judge_episode(HIGHBALL, {**HIGHBALL, "highball/soda": 108.0}, dropped=0, elapsed_s=120.0, kind="build")


def test_error_over_10_percent_is_fail():
    poured = {**DAIQUIRI, "daiquiri/syrup": 16.6}
    assert not judge_episode(DAIQUIRI, poured, dropped=0, elapsed_s=200.0, kind="shake")


def test_missing_ingredient_is_fail():
    poured = {k: v for k, v in DAIQUIRI.items() if k != "daiquiri/lime"}
    assert not judge_episode(DAIQUIRI, poured, dropped=0, elapsed_s=200.0, kind="shake")


def test_custom_order_is_judged_by_custom_target():
    assert judge_episode(CUSTOM, dict(CUSTOM), dropped=0, elapsed_s=200.0, kind="shake")


def test_custom_order_with_standard_amount_is_fail():
    # 맞춤 주문(시럽 7.5ml)인데 기본량(15ml)을 부으면 실패
    assert not judge_episode(CUSTOM, dict(DAIQUIRI), dropped=0, elapsed_s=200.0, kind="shake")


def test_empty_order_is_fail():
    assert not judge_episode({}, {}, dropped=0, elapsed_s=100.0, kind="build")


# R-02 낙하 0 ------------------------------------------------------------

def test_drop_is_fail():
    assert not judge_episode(DAIQUIRI, dict(DAIQUIRI), dropped=1, elapsed_s=200.0, kind="shake")


# R-03 한 잔 빌드 150초 · 셰이크 240초 이내 -------------------------------

def test_build_exactly_150s_is_success():
    assert judge_episode(HIGHBALL, dict(HIGHBALL), dropped=0, elapsed_s=150.0, kind="build")


def test_build_over_150s_is_fail():
    assert not judge_episode(HIGHBALL, dict(HIGHBALL), dropped=0, elapsed_s=150.1, kind="build")


def test_shake_exactly_240s_is_success():
    assert judge_episode(DAIQUIRI, dict(DAIQUIRI), dropped=0, elapsed_s=240.0, kind="shake")


def test_shake_over_240s_is_fail():
    assert not judge_episode(DAIQUIRI, dict(DAIQUIRI), dropped=0, elapsed_s=240.1, kind="shake")


def test_unknown_kind_is_error():
    with pytest.raises(KeyError):
        judge_episode(HIGHBALL, dict(HIGHBALL), dropped=0, elapsed_s=100.0, kind="stir")
