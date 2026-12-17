"""형태 후보 비교 — 개념 설계서(docs/concept.md)의 숫자를 시뮬레이터 v9 장면에서 잰다.

사용법:
    uv run python scripts/compare_forms.py --sim C:/Users/<이름>/Desktop/cocktail_robot_v9   # 약 2분

v9 폴더(cocktail_robot.xml, cocktail_demo.py, meshes/)는 읽기만 한다.

① 고정 6축 팔: v9 의 레일(rail_x)을 가운데(0.6 m, 팔 몸통이 바 가운데)에 묶는다.
② 레일 위 6축 팔: v9 그대로.
③ 천장 직교 로봇: 모델이 없어서 장면 치수만 잰다(위에서 내려 집을 틈).

재는 것
- R-01: v9 --check-layout 과 같은 작업 자리 16곳(진열장 1 · 2단 10칸, 잔, 셰이커, 거름 뚜껑, 바 스푼, 캡,
  서빙 자리)에 닿는가. 줄마다(진열장 1단 · 2단, 작업대) 닿는 x 폭과 작업대에 놓을 물건 폭.
- R-06: 고른 자세에서 팔이 손님 쪽 경계(y 0.05 m, v9 의 손님 쪽 경계)를 넘는가.
역기구학은 레일 + 6관절의 감쇠 최소제곱이다. 손끝(tcp)의 위 방향만 세로로 맞추고, 다가가는 방향(수평)은 자유다.
"""

from __future__ import annotations

import argparse
import math
import os
import sys
from pathlib import Path

import mujoco as mj
import numpy as np

GUEST_Y = .05            # v9: 손님 쪽 경계(y 50 mm)
FIXED_RAIL = .6          # ① 고정 팔의 레일 위치(레일 0 ~ 1.2 m 가운데)
REACHED_MM, ANGLE_DEG = 1.0, 1.0
N_SEEDS = 48
STRUCTURE = ("floor", "guest_counter", "worktop", "front_cabinet", "rail_bed", "shelf_", "backbar_base")


class Arm:
    def __init__(self, sim: Path, rail_fixed: float | None):
        os.chdir(sim)                                  # 메시 경로가 xml 기준 상대 경로
        if str(sim) not in sys.path:
            sys.path.insert(0, str(sim))
        sys.argv = sys.argv[:1]
        sys.dont_write_bytecode = True                 # v9 폴더에 __pycache__ 를 만들지 않는다(읽기만)
        import cocktail_demo as cd                     # v9 코드: 잡는 물체 반지름(GRIP_RADII)만 빌려 쓴다
        self.cd = cd
        self.m = mj.MjModel.from_xml_path(str(sim / "cocktail_robot.xml"))
        self.d = mj.MjData(self.m)
        mj.mj_resetDataKeyframe(self.m, self.d, self.m.key("home").id)
        mj.mj_forward(self.m, self.d)
        self.qpos0 = self.d.qpos.copy()
        names = ["rail_x", "j1_pan", "j2_lift", "j3_elbow", "j4_wrist1", "j5_wrist2", "j6_wrist3"]
        self.qadr = np.array([self.m.joint(n).qposadr[0] for n in names])
        self.dadr = np.array([self.m.joint(n).dofadr[0] for n in names])
        self.lo = np.array([self.m.jnt_range[self.m.joint(n).id][0] for n in names])
        self.hi = np.array([self.m.jnt_range[self.m.joint(n).id][1] for n in names])
        if rail_fixed is not None:
            self.lo[0] = self.hi[0] = rail_fixed
        self.tcp = self.m.site("tcp").id
        root = self.m.body("rail_carriage").id
        self.arm = {b for b in range(self.m.nbody) if self._under(b, root)}
        self.home = np.clip(self.qpos0[self.qadr].copy(), self.lo, self.hi)

    def _under(self, b, root):
        while b > 0:
            if b == root:
                return True
            b = self.m.body_parentid[b]
        return False

    def site(self, name):
        return self.d.site(name).xpos.copy()

    def _set(self, q, jaw):
        self.d.qpos[:] = self.qpos0
        self.d.qpos[self.qadr] = q
        self.d.joint("jaw_left_slide").qpos = jaw
        self.d.joint("jaw_right_slide").qpos = jaw
        mj.mj_kinematics(self.m, self.d)
        mj.mj_comPos(self.m, self.d)

    def _err(self, xyz):
        R = self.d.site_xmat[self.tcp].reshape(3, 3)
        return xyz - self.d.site_xpos[self.tcp], np.cross(R[:, 2], [0, 0, 1.0])

    def solve(self, xyz, seed, jaw):
        q = seed.copy()
        jp, jr = np.zeros((3, self.m.nv)), np.zeros((3, self.m.nv))
        for _ in range(250):
            self._set(q, jaw)
            ep, er = self._err(xyz)
            if np.linalg.norm(ep) < 1e-5 and np.linalg.norm(er) < 1e-4:
                break
            mj.mj_jacSite(self.m, self.d, jp, jr, self.tcp)
            J = np.vstack([jp[:, self.dadr], jr[:, self.dadr]])
            e = np.concatenate([ep, er])
            q = np.clip(q + .5 * J.T @ np.linalg.solve(J @ J.T + 1e-4 * np.eye(6), e), self.lo, self.hi)
        return q

    def measure(self, xyz, q, jaw, held, structure_only):
        self._set(q, jaw)
        ep, er = self._err(xyz)
        mj.mj_forward(self.m, self.d)
        hits = []
        for c in self.d.contact[: self.d.ncon]:
            if c.dist >= 0:
                continue
            b1, b2 = self.m.geom_bodyid[c.geom1], self.m.geom_bodyid[c.geom2]
            a1, a2 = b1 in self.arm, b2 in self.arm
            if not (a1 or a2):
                continue
            if a1 and a2:
                hits.append("자기 몸")
                continue
            other, g = (b2, c.geom2) if a1 else (b1, c.geom1)
            name = self.m.geom(g).name or (self.m.body(other).name if other else "레일")
            if other == held:
                continue
            if structure_only and not (other == 0 and (name.startswith(STRUCTURE) or name == "레일")):
                continue
            hits.append(name)
        pts = [self.d.site_xpos[self.tcp]] + [self.d.xpos[b] for b in self.arm]
        min_y = min(float(p[1]) for p in pts)
        return float(np.linalg.norm(ep) * 1000), math.degrees(math.asin(min(1, np.linalg.norm(er)))), hits, min_y

    def check(self, xyz, held=None, structure_only=False, n=N_SEEDS):
        xyz = np.asarray(xyz, float)
        hid = self.m.body(held).id if held else -1
        jaw = .055 - self.cd.GRIP_RADII[held] if held in self.cd.GRIP_RADII else 0.0
        rng = np.random.default_rng(0)
        best = None
        for i in range(n):
            s = self.home.copy()
            s[0] = xyz[0] - .17
            if i:
                s[1:] += rng.uniform(-math.pi, math.pi, 6) * np.array([1, .6, .8, 1, 1, 1])
            q = self.solve(xyz, np.clip(s, self.lo, self.hi), jaw)
            err, ang, hits, min_y = self.measure(xyz, q, jaw, hid, structure_only)
            key = (not (err < REACHED_MM and ang < ANGLE_DEG), bool(hits), err)
            if best is None or key < best[0]:
                best = (key, err, ang, hits, min_y, q[0])
        _, err, ang, hits, min_y, rail = best
        return {"reached": err < REACHED_MM and ang < ANGLE_DEG, "err_mm": err, "hits": sorted(set(hits)),
                "min_y": min_y, "rail": rail}


def work_targets(arm: Arm):
    """v9 Bar.check_layout() 과 같은 작업 자리."""
    t = {}
    bottles = [b for b in arm.cd.GRIP_RADII if b.startswith("bottle")]
    for row in (1, 2):
        for col in range(1, 6):
            slot = arm.site(f"slot_{row}_{col}")
            held = min(bottles, key=lambda b: float(np.linalg.norm(arm.d.body(b).xpos - slot)))
            t[f"진열장 {row}단 {col}칸({held[7:]})"] = (slot + [0, 0, .11], held)
    labels = {"glass": "잔(잔 자리 저울)", "shaker": "셰이커(머신 받침)", "strainer_lid": "거름 뚜껑", "bar_spoon": "바 스푼"}
    for name, label in labels.items():
        t[label] = (arm.site(f"{name}_grip"), name)
    t["작은 캡"] = (arm.site("cap_station") + [0, 0, .023], "small_cap")
    t["서빙 자리(손님 카운터)"] = (arm.site("serving_station") + [0, 0, .065], None)
    return t


def spans(xs):
    if not xs:
        return "없음", 0.0
    out, a, p = [], xs[0], xs[0]
    for x in xs[1:]:
        if x - p > .051:
            out.append((a, p)); a = x
        p = x
    out.append((a, p))
    return ", ".join(f"{a:.2f}~{b:.2f}" for a, b in out), sum(b - a for a, b in out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sim", type=Path, default=Path.home() / "Desktop" / "cocktail_robot_v9")
    sim = ap.parse_args().sim.resolve()
    for label, fixed in (("① 고정 팔(레일 0.6 m에 묶음)", FIXED_RAIL), ("② 레일 위 팔(v9 그대로)", None)):
        arm = Arm(sim, fixed)
        arm._set(arm.home, 0)
        mj.mj_forward(arm.m, arm.d)
        where = f"팔 몸통 x {arm.d.body('ur_base').xpos[0]:.2f} m" if fixed is not None else f"레일 {arm.lo[0]:.1f}~{arm.hi[0]:.1f} m"
        print(f"\n== {label} · {where}")
        ok, worst_y = 0, 9.0
        for name, (xyz, held) in work_targets(arm).items():
            r = arm.check(xyz, held)
            good = r["reached"] and not r["hits"]
            ok += good
            if good:
                worst_y = min(worst_y, r["min_y"])
            verdict = ("닿음" if good else ("닿지만 부딪힘: " + ", ".join(r["hits"]) if r["reached"]
                                           else f"{r['err_mm']:.0f} mm 모자람"))
            print(f"   {name:24s} 레일 {r['rail']:.2f} m  {verdict}")
        print(f"-- 작업 자리 16곳 중 부딪힘 없이 닿음 {ok}곳 · 그 자세에서 팔이 가장 손님 쪽으로 온 y {worst_y:.3f} m"
              f" (경계 {GUEST_Y} m)")
        rows = {
            "진열장 1단": (np.round(np.arange(.10, 1.301, .05), 2), 1.0 + .11, 1.2),
            "진열장 2단": (np.round(np.arange(.10, 1.301, .05), 2), 1.38 + .11, 1.2),
            "작업대(잔 잡는 높이)": (np.round(np.arange(.05, 1.351, .05), 2), arm.site("glass_grip")[2], .425),
        }
        print("-- 줄마다 고정 구조물(작업대 · 진열장 · 레일)에 부딪히지 않고 닿는 x")
        for row, (xs, z, y) in rows.items():
            got = []
            for x in xs:
                r = arm.check((x, y, z), None, structure_only=True, n=24)
                if r["reached"] and not r["hits"]:
                    got.append(float(x))
            text, width = spans(got)
            print(f"   {row:18s} {text} (폭 {width:.2f} m)")
    m = arm.m
    spoon = [g for g in range(m.ngeom) if m.geom_bodyid[g] == m.body("spoon_holder").id][0]
    widths = {"바 스푼 거치대": 2 * m.geom_size[spoon][0], "잔": 2 * arm.cd.GRIP_RADII["glass"],
              "셰이킹 머신(가드 포함)": 2 * m.geom("shaker_guard").size[0], "뚜껑 · 캡 받침": 2 * m.geom("parts_stand").size[0]}
    print("-- 작업대에 놓을 물건 폭: " + ", ".join(f"{k} {v:.2f}" for k, v in widths.items())
          + f" → 합 {sum(widths.values()):.2f} m(틈 없이 붙였을 때)")
    print("\n== ③ 천장 직교 로봇: 위에서 내려 집을 틈(v9 장면 치수)")
    for row, above, z0 in ((1, "shelf_2", 1.0), (2, "shelf_3", 1.38)):
        under = m.geom(above).pos[2] - m.geom(above).size[2]
        tops = [arm.site(f"{b}_outlet")[2] for b in arm.cd.GRIP_RADII
                if b.startswith("bottle") and abs(arm.d.body(b).xpos[2] - z0) < .05]
        print(f"{row}단: 가장 높은 병 꼭대기 z {max(tops):.3f} m · 위 칸 판 밑면 z {under:.3f} m → 틈 {(under - max(tops)) * 100:.1f} cm")
    print(f"집게 길이(플랜지 ~ 손끝, v9 UR_TOOL_LENGTH - 0.100 m): {(arm.cd.UR_TOOL_LENGTH - .100) * 100:.1f} cm")


if __name__ == "__main__":
    main()
