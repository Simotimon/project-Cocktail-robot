"""기구 설계서(docs/mechanism.md) 확인 테스트 — 기준 모델 v2와 닿는지 계산."""

import sys
from pathlib import Path

import mujoco
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import check_reach as cr  # noqa: E402

GRIPPER_MAX_M = 0.085  # Robotiq 2F-85 최대 벌림


def test_v2_model_dimensions_match_table():
    # 치수 표: 레일 2.2 m, 이동 ±0.9 m, 레일 위치 진열장 쪽 0.15 m · 작업대 위 0.9 m
    m = mujoco.MjModel.from_xml_path(str(ROOT / "models" / "rail_ur5e_v2.xml"))
    assert list(m.jnt_range[m.joint("rail").id]) == pytest.approx([-0.9, 0.9])
    assert m.geom("rail").size[0] * 2 == pytest.approx(2.2)
    assert list(m.body("base").pos) == pytest.approx([0, 0.15, 0.9])


def test_scene_uses_v2_model():
    m = mujoco.MjModel.from_xml_path(str(ROOT / "scenes" / "cocktail_bar.xml"))
    assert list(m.jnt_range[m.joint("robot_rail").id]) == pytest.approx([-0.9, 0.9])


def test_grasped_objects_fit_the_gripper():
    # 옆에서 잡는 물건(병 · 잔 · 셰이커 통) 지름이 집게 최대 벌림보다 5 mm 넘게 작아야 한다
    m = mujoco.MjModel.from_xml_path(str(ROOT / "scenes" / "cocktail_bar.xml"))
    names = [m.body(i).name for i in range(m.nbody)]
    grasped = [n for n in names if n.startswith(("bottle_", "cup_"))] + ["shaker_tin"]
    for n in grasped:
        body = m.body(n)
        widest = max(2 * m.geom_size[g][0] for g in range(body.geomadr[0], body.geomadr[0] + body.geomnum[0]))
        assert widest <= GRIPPER_MAX_M - 0.005, n


@pytest.fixture(scope="module")
def checker():
    return cr.Checker(cr.VERSIONS["v2"])


@pytest.mark.parametrize("name", ["잔 거치대 0", "뚜껑 잡기(위에서)", "3단 칸 x=-0.75", "픽업 칸 2"])
def test_v2_reaches_hard_targets(checker, name):
    t = next(t for t in cr.targets(checker.m) if t.name == name)
    r = checker.check(t, n_seeds=24)
    assert r.reached and not r.collisions, r.verdict
    assert abs(r.rail_m) <= r.soft_m


def test_far_point_is_reported_short(checker):
    # 검산: 일부러 먼 점은 '모자람'이 나와야 계산을 믿을 수 있다
    t = next(t for t in cr.targets(checker.m) if t.sanity)
    r = checker.check(t, n_seeds=8)
    assert not r.reached and r.err_mm > 1000
