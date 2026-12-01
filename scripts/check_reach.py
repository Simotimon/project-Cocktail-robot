"""닿는지 계산 — 기구 설계서(docs/mechanism.md)의 '닿아야 할 곳' 표를 모델로 확인한다.

사용법:
    uv run python scripts/check_reach.py                       # v1, 중간, v2 모두 표로
    uv run python scripts/check_reach.py --versions v2
    uv run python scripts/check_reach.py --plot docs/images/reach_v1_v2.png

버전마다 로봇 모델 파일(models/)과 장면 배치(잔 간격, 뚜껑 자리)가 다르다. 장면(scenes/cocktail_bar.xml)에
그 버전의 로봇 모델을 붙이고 배치를 맞춘 뒤, 목표마다 레일 + 팔 6관절의 역기구학을 96개 시작 자세에서 푼다.
목표 좌표는 장면의 물체 위치에서 읽는다(docs/scene.md 와 같은 값).

판정
- 닿음: 위치 오차 1 mm 미만, 방향 오차 1° 미만, 3 mm 넘게 겹치는 부딪힘 없음
- 모자람: 가장 가까이 간 자세에서 남은 거리(mm)
- 레일 끝: 레일이 D08 소프트 한계(이동 끝에서 2 cm 안쪽)를 넘어야 닿음
- 팔 여유 없음: 위팔 + 아래팔을 95% 넘게 뻗어야 닿음
- 자세 여유 없음: 96개 시작 자세 중 부딪힘 없이 닿은 비율이 10% 미만
- 틈 좁음: 고른 자세에서 팔 · 그리퍼와 주변 물체 사이 가장 가까운 거리가 20 mm 미만
"""

from __future__ import annotations

import argparse
import math
import re
from dataclasses import dataclass, field
from pathlib import Path

import mujoco
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
SCENE = ROOT / "scenes" / "cocktail_bar.xml"
P = "robot_"  # 장면에서 로봇 이름 앞에 붙는 말
ARM = ["shoulder_pan", "shoulder_lift", "elbow", "wrist_1", "wrist_2", "wrist_3"]
UPPER_PLUS_FOREARM = 0.425 + 0.392  # UR5e 위팔 + 아래팔 (m)
REACHED_MM = 1.0
ANGLE_DEG = 1.0
COLLIDE_MM = 3.0
SOFT_MARGIN_M = 0.02   # D08: 레일 소프트 한계 = 이동 끝에서 2 cm 안쪽
NO_MARGIN = 0.95
FEW_POSES = 0.10
TIGHT_MM = 20.0
CLEAR_MAX = 0.1        # 틈은 0.1 m 까지만 잰다
N_SEEDS = 96


@dataclass(frozen=True)
class Version:
    model: Path                       # 로봇 모델 파일
    layout: dict[str, float] = field(default_factory=dict)  # 장면에서 x 위치를 바꿀 물체(이름: x m)
    rack_half_x: float | None = None  # 잔 거치대 판 반길이(m). None 이면 장면 그대로
    tin_radius: float | None = None   # 셰이커 통 반지름(m). None 이면 장면 그대로


VERSIONS = {
    # v1: 레일 2.0 m(이동 ±0.8 m), 4일차 장면 배치(잔 간격 9 cm, 뚜껑이 통 옆 12 cm, 통 지름 8.6 cm)
    "v1": Version(ROOT / "models" / "rail_ur5e_v1.xml",
                  {"cup_0": -1.04, "cup_1": -0.95, "cup_2": -0.86, "shaker_lid": 0.41}, rack_half_x=0.13,
                  tin_radius=0.043),
    # 중간: v1 레일 그대로, 장면 배치만 고침(잔 간격 15 cm, 뚜껑을 셰이킹 머신 오른쪽 x 0.97)
    "중간": Version(ROOT / "models" / "rail_ur5e_v1.xml"),
    # v2: 레일 2.2 m(이동 ±0.9 m) + 고친 배치 — 장면 파일 그대로
    "v2": Version(ROOT / "models" / "rail_ur5e_v2.xml"),
}

UP, DOWN = np.array([0, 0, 1.0]), np.array([0, 0, -1.0])
TO_SHELF, TO_FRONT = np.array([0, 1.0, 0]), np.array([0, -1.0, 0])
BOTTLES = ["gin", "tonic", "whisky", "soda", "rum", "lime", "syrup"]
GRIP_ABOVE_SHELF = 0.13   # 병을 잡는 높이 = 선반 윗면 + 0.13 m
TIERS = {1: 0.95, 2: 1.30, 3: 1.65}  # 진열장 선반 윗면 z(m)


def tilted(deg: float) -> np.ndarray:
    """세운 병을 deg 만큼 기울였을 때 병 축(목 쪽) 방향. 목이 +x 쪽으로 기운다."""
    t = math.radians(deg)
    return np.array([math.sin(t), 0.0, math.cos(t)])


@dataclass
class Target:
    name: str
    func: str                         # 행동 기능 번호(docs/mechanism.md)
    pos: tuple[float, float, float]   # 손끝(pinch) 위치, m
    approach: np.ndarray              # 그리퍼가 다가가는 방향(그리퍼 z축)
    held_axis: np.ndarray | None = None  # 쥔 물체 축(그리퍼 x축). None 이면 돌림 자유
    ignore: tuple[str, ...] = ()      # 잡는 물체 — 부딪힘에서 뺀다
    sanity: bool = False              # 검산용(일부러 먼 점)


def pour_grip(tip, deg=120.0, reach=0.18):
    """주둥이 끝(tip)이 목표 위에 오도록, deg 기울인 병(손끝~주둥이 reach m)을 쥔 손끝 위치."""
    return tuple(np.asarray(tip, float) - reach * tilted(deg))


def targets(m: mujoco.MjModel) -> list[Target]:
    """닿아야 할 곳. 좌표는 장면 모델에서 읽는다."""
    pos = lambda body: m.body(body).pos.copy()  # noqa: E731
    pour = pos("scale_pour") + [0, 0, 0.012]          # 잔 자리 저울 윗면
    cup_h = 0.13                                       # 잔 높이
    t: list[Target] = []
    for b in BOTTLES:
        x, y, _ = pos(f"bottle_{b}")
        t.append(Target(f"1단 병 {b}", "F-02·F-04", (x, y, TIERS[1] + GRIP_ABOVE_SHELF), TO_SHELF, UP, (f"bottle_{b}",)))
    for tier in (2, 3):  # 2·3단: 병을 더 놓을 자리(v8 진열장)
        for x in (-0.75, 0.0, 0.55):
            t.append(Target(f"{tier}단 칸 x={x:+.2f}", "F-02·F-04", (x, 0.58, TIERS[tier] + GRIP_ABOVE_SHELF), TO_SHELF, UP))
    t.append(Target("잔에 붓기(병 120°)", "F-03", pour_grip(pour + [0, 0, cup_h + 0.03]), TO_FRONT, tilted(120)))
    dev = pos("shaker_device")
    t.append(Target("머신 셰이커에 붓기(병 120°)", "F-03", pour_grip(dev + [0, 0, 0.2]), TO_FRONT, tilted(120), ("shaker_device",)))
    t.append(Target("젓기(잔 위)", "F-05", tuple(pour + [0, 0, cup_h + 0.06]), DOWN))
    for i in range(3):
        c = pos(f"cup_{i}")
        t.append(Target(f"잔 거치대 {i}", "F-06", tuple(c), TO_FRONT, UP, (f"cup_{i}",)))
    t.append(Target("잔을 저울에 놓기", "F-06", tuple(pour + [0, 0, cup_h / 2]), TO_FRONT, UP))
    for i in range(3):
        s = pos(f"scale_pickup_{i}") + [0, 0, 0.012 + cup_h / 2]
        t.append(Target(f"픽업 칸 {i}", "F-08", tuple(s), TO_FRONT, UP))
    tin, lid = pos("shaker_tin"), pos("shaker_lid")
    t.append(Target("셰이커 통 잡기", "F-07", tuple(tin), TO_FRONT, UP, ("shaker_tin",)))
    t.append(Target("뚜껑 잡기(위에서)", "F-07", tuple(lid + [0, 0, 0.06]), DOWN, None, ("shaker_lid",)))
    t.append(Target("뚜껑 닫기(통 위)", "F-07", tuple(tin + [0, 0, 0.175]), DOWN, None, ("shaker_tin",)))
    t.append(Target("셰이커를 머신에 넣기", "F-07", tuple(dev + [0, 0, 0.09]), TO_FRONT, UP, ("shaker_device",)))
    t.append(Target("거름망으로 따르기(통 120°)", "F-07", pour_grip(pour + [0, 0, cup_h + 0.03], reach=0.1), TO_FRONT, tilted(120)))
    t.append(Target("검산: 일부러 먼 점", "—", (0.0, 1.6, 1.0), TO_SHELF, None, sanity=True))
    return t


def load(v: Version) -> mujoco.MjModel:
    """장면에 버전의 로봇 모델을 붙이고, 버전의 배치로 물체를 옮긴다."""
    xml = SCENE.read_text(encoding="utf-8")
    xml, n = re.subn(r'file="\.\./models/[^"]+"', f'file="{v.model.resolve()}"', xml)
    assert n == 1, "장면에서 로봇 모델 파일 줄을 찾지 못했다"
    spec = mujoco.MjSpec.from_string(xml)
    for body, x in v.layout.items():
        spec.body(body).pos[0] = x
    if v.rack_half_x is not None:
        rack = spec.geom("cup_rack")
        xs = [v.layout[f"cup_{i}"] for i in range(3)]
        rack.pos[0] = (min(xs) + max(xs)) / 2
        rack.size[0] = v.rack_half_x
    if v.tin_radius is not None:
        spec.body("shaker_tin").geoms[0].size[0] = v.tin_radius
    return spec.compile()


@dataclass
class Result:
    target: Target
    err_mm: float
    ang_deg: float
    stretch: float
    rail_m: float
    soft_m: float
    collisions: list[str] = field(default_factory=list)
    q: np.ndarray | None = None
    free_ratio: float = 0.0
    clearance_mm: float = CLEAR_MAX * 1000

    @property
    def reached(self) -> bool:
        return self.err_mm < REACHED_MM and self.ang_deg < ANGLE_DEG

    @property
    def verdict(self) -> str:
        if not self.reached:
            return f"{self.err_mm:.1f} mm 모자람"
        if self.collisions:
            return "닿지만 부딪힘: " + ", ".join(sorted(set(self.collisions)))
        if abs(self.rail_m) > self.soft_m:
            return f"닿음(레일 끝 {self.rail_m:+.2f} m)"
        if self.stretch > NO_MARGIN:
            return "닿음(팔 여유 없음)"
        if self.free_ratio < FEW_POSES:
            return "닿음(자세 여유 없음)"
        if self.clearance_mm < TIGHT_MM:
            return f"닿음(틈 좁음 {self.clearance_mm:.0f} mm)"
        return "닿음"


class Checker:
    def __init__(self, v: Version):
        self.v = v
        self.m = m = load(v)
        self.d = mujoco.MjData(m)
        names = [f"{P}rail"] + [f"{P}arm_{n}_joint" for n in ARM]
        self.qadr = np.array([m.joint(n).qposadr[0] for n in names])
        self.dadr = np.array([m.joint(n).dofadr[0] for n in names])
        self.lo = np.array([m.jnt_range[m.joint(n).id][0] for n in names])
        self.hi = np.array([m.jnt_range[m.joint(n).id][1] for n in names])
        self.soft = self.hi[0] - SOFT_MARGIN_M
        self.pinch = m.site(f"{P}arm_gripper_pinch").id
        # 움직이는 로봇 몸(팔 · 그리퍼 · 레일 대차). 레일 자체는 주변 물체로 본다
        self.robot_bodies = {i for i in range(m.nbody)
                             if m.body(i).name.startswith(f"{P}arm_") or m.body(i).name == f"{P}rail_carriage"}
        self.gripper_bodies = {i for i in self.robot_bodies if m.body(i).name.startswith(f"{P}arm_gripper_")}
        collidable = [g for g in range(m.ngeom) if m.geom_contype[g] or m.geom_conaffinity[g]]
        self.robot_geoms = [g for g in collidable if m.geom_bodyid[g] in self.robot_bodies]
        self.env_geoms = [g for g in collidable if m.geom_bodyid[g] not in self.robot_bodies
                          and m.geom(g).name not in (f"{P}rail", "floor")]
        self.qpos0 = m.qpos0.copy()  # 물체는 XML 자리(버전마다 다름)
        self.home = m.key_qpos[m.key("home").id][self.qadr].copy()  # 시작 자세 씨앗

    def _set(self, q):
        self.d.qpos[:] = self.qpos0
        self.d.qpos[self.qadr] = q
        mujoco.mj_kinematics(self.m, self.d)
        mujoco.mj_comPos(self.m, self.d)

    def _error(self, t: Target):
        R = self.d.site_xmat[self.pinch].reshape(3, 3)
        e_pos = np.asarray(t.pos) - self.d.site_xpos[self.pinch]
        if t.held_axis is None:
            e_rot = np.cross(R[:, 2], t.approach)
        else:
            x, z = t.held_axis, t.approach
            y = np.cross(z, x)
            e_rot = 0.5 * (np.cross(R[:, 0], x) + np.cross(R[:, 1], y) + np.cross(R[:, 2], z))
        return e_pos, e_rot

    def _solve(self, t: Target, seed: np.ndarray) -> np.ndarray:
        q = seed.copy()
        jp = np.zeros((3, self.m.nv)); jr = np.zeros((3, self.m.nv))
        for _ in range(300):
            self._set(q)
            e_pos, e_rot = self._error(t)
            if np.linalg.norm(e_pos) < 1e-5 and np.linalg.norm(e_rot) < 1e-4:
                break
            mujoco.mj_jacSite(self.m, self.d, jp, jr, self.pinch)
            J = np.vstack([jp[:, self.dadr], 0.5 * jr[:, self.dadr]])
            e = np.concatenate([e_pos, 0.5 * e_rot])
            dq = J.T @ np.linalg.solve(J @ J.T + 1e-4 * np.eye(6), e)
            q = np.clip(q + 0.5 * dq, self.lo, self.hi)
        return q

    def _measure(self, t: Target, q) -> Result:
        self._set(q)
        e_pos, e_rot = self._error(t)
        ang = math.degrees(math.asin(min(1.0, np.linalg.norm(e_rot))))
        shoulder = self.d.body(f"{P}arm_upper_arm_link").xpos
        wrist = self.d.body(f"{P}arm_wrist_1_link").xpos
        stretch = float(np.linalg.norm(wrist - shoulder) / UPPER_PLUS_FOREARM)
        mujoco.mj_forward(self.m, self.d)
        hits = []
        ignore = {self.m.body(n).id for n in t.ignore}
        for c in self.d.contact[: self.d.ncon]:
            if c.dist > -COLLIDE_MM / 1000:
                continue
            b1, b2 = self.m.geom_bodyid[c.geom1], self.m.geom_bodyid[c.geom2]
            r1, r2 = b1 in self.robot_bodies, b2 in self.robot_bodies
            if not (r1 or r2):
                continue
            if r1 and r2:  # 팔끼리 부딪힘(그리퍼 안쪽 부품끼리는 뺀다)
                if not (b1 in self.gripper_bodies and b2 in self.gripper_bodies):
                    hits.append("자기 몸")
                continue
            other = b2 if r1 else b1
            if other in ignore:
                continue
            g = c.geom2 if r1 else c.geom1
            hits.append(self.m.geom(g).name or self.m.body(other).name)
        return Result(t, float(np.linalg.norm(e_pos) * 1000), ang, stretch, float(q[0]), self.soft,
                      hits, q.copy())

    def clearance(self, t: Target, q) -> float:
        """고른 자세에서 로봇과 주변 물체 사이 가장 가까운 거리(mm). 잡는 물체는 뺀다."""
        self._set(q)
        mujoco.mj_forward(self.m, self.d)
        ignore = {self.m.body(n).id for n in t.ignore}
        fromto = np.zeros(6)
        best = CLEAR_MAX
        for g2 in self.env_geoms:
            if self.m.geom_bodyid[g2] in ignore:
                continue
            for g1 in self.robot_geoms:
                best = min(best, mujoco.mj_geomDistance(self.m, self.d, g1, g2, CLEAR_MAX, fromto))
        return max(best, 0.0) * 1000

    def check(self, t: Target, n_seeds: int = N_SEEDS) -> Result:
        rng = np.random.default_rng(0)
        seeds = []
        for pan in (0.0, math.pi / 2, -math.pi / 2, math.pi):
            s = self.home.copy(); s[0] = t.pos[0]; s[1] += pan; seeds.append(np.clip(s, self.lo, self.hi))
        while len(seeds) < n_seeds:
            s = self.home.copy(); s[0] = t.pos[0] + rng.uniform(-0.3, 0.3)
            s[1:] += rng.uniform(-math.pi, math.pi, 6) * np.array([1, 0.6, 0.8, 1, 1, 1])
            seeds.append(np.clip(s, self.lo, self.hi))

        def rank(r: Result):
            # 닿는 해 중에서는 부딪힘 없는 것 → 레일 소프트 한계 안 → 팔을 덜 뻗은 것
            if r.reached:
                return (0, bool(r.collisions), abs(r.rail_m) > r.soft_m, r.stretch)
            return (1, bool(r.collisions), False, r.err_mm + r.ang_deg)
        results = [self._measure(t, self._solve(t, s)) for s in seeds]
        best = min(results, key=rank)
        best.free_ratio = sum(r.reached and not r.collisions for r in results) / len(results)
        best.clearance_mm = self.clearance(t, best.q)
        return best


def run(v: Version) -> list[Result]:
    ck = Checker(v)
    return [ck.check(t) for t in targets(ck.m)]


def report(name: str, results: list[Result]) -> None:
    print(f"\n== {name}")
    print(f"{'목표':26s} {'기능':10s} {'레일':>6s} {'뻗음':>5s} {'자세':>5s} {'틈':>6s}  판정")
    for r in results:
        print(f"{r.target.name:26s} {r.target.func:10s} {r.rail_m:+.2f}m {r.stretch*100:4.0f}% "
              f"{r.free_ratio*100:4.0f}% {r.clearance_mm:4.0f}mm  {r.verdict}")
    real = [r for r in results if not r.target.sanity]
    ok = sum(r.verdict == "닿음" for r in real)
    reached = sum(r.reached and not r.collisions for r in real)
    sanity = [r.verdict for r in results if r.target.sanity][0]
    print(f"-- 목표 {len(real)}곳: 부딪힘 없이 닿음 {reached}곳, 여유까지 있음 {ok}곳 · 검산(먼 점): {sanity}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--versions", nargs="+", default=list(VERSIONS), choices=list(VERSIONS))
    ap.add_argument("--plot", type=Path, default=None, help="확인 그림 png 경로")
    args = ap.parse_args()
    all_results = {}
    for name in args.versions:
        res = run(VERSIONS[name])
        report(f"{name}: {VERSIONS[name].model.name}", res)
        all_results[name] = res
    if args.plot:
        import sys
        sys.path.insert(0, str(Path(__file__).parent))
        from plot_reach import plot
        plot(all_results, args.plot)
        print(f"\n그림 저장: {args.plot}")


if __name__ == "__main__":
    main()
