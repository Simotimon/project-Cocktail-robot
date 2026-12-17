"""구동 설계(docs/drive.md)의 숫자를 시뮬레이터 v9 로 잰다.

사용법:
    uv run python scripts/drive_v9.py --sim <v9 폴더>                 # 멈춘 자세만, 약 10초
    uv run python scripts/drive_v9.py --sim <v9 폴더> --run --plot    # 실제로 두 잔 만들며 재기, 약 5분

v9 폴더는 읽기만 한다(결과 파일을 쓰지 않는다).

1. 멈춘 자세에서 중력을 버티는 관절 토크(mj_forward 의 qfrc_bias, 속도 0)
   - 자세: v9 작업 자리 16곳 + 팔을 수평으로 끝까지 뻗은 자세
   - 손끝에 가장 무거운 병 1.2 kg 을 붙인다(집게 몸에 질량을 더함)
2. 실제로 움직일 때(--run): 진토닉(빌드, 2단 진) · 다이키리(셰이크, 2단 럼)를 v9 그대로 만들며
   관절 · 레일 · 셰이킹 머신 모터가 낸 힘의 최댓값, 레일 속도 · 가속도의 최댓값을 기록한다.
"""

from __future__ import annotations

import argparse
import math
import os
import sys
from pathlib import Path

import mujoco as mj
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
OUT_PNG = ROOT / "docs" / "images" / "drive_torque.png"
BOTTLE_KG = 1.2                       # v9 에서 가장 무거운 병(진 · 위스키 · 소다 등)
MARGIN = 2.0                          # 여유 배수: 가속, 모델과 실물 차이, 낡음
JOINTS = ["j1_pan", "j2_lift", "j3_elbow", "j4_wrist1", "j5_wrist2", "j6_wrist3"]
JOINT_KO = ["J1 몸통", "J2 어깨", "J3 팔꿈치", "J4 손목1", "J5 손목2", "J6 손목3"]
RUN_RECIPES = ("gin_tonic", "daiquiri")


def load(sim: Path):
    os.chdir(sim)
    if str(sim) not in sys.path:
        sys.path.insert(0, str(sim))
    sys.argv = sys.argv[:1]
    sys.dont_write_bytecode = True                 # v9 폴더에 __pycache__ 를 만들지 않는다(읽기만)
    import cocktail_demo as cd
    return cd


def with_bottle(m: mj.MjModel, mass: float) -> None:
    """손끝(tcp)에 점 질량을 더한다. 멈춘 자세의 중력 토크만 보므로 관성은 그대로 둔다."""
    tcp = m.site("tcp").id
    b = m.body("gripper").id
    d = mj.MjData(m)
    mj.mj_forward(m, d)
    R = d.xmat[b].reshape(3, 3)
    local = R.T @ (d.site_xpos[tcp] - d.xpos[b])
    m0 = m.body_mass[b]
    m.body_ipos[b] = (m0 * m.body_ipos[b] + mass * local) / (m0 + mass)
    m.body_mass[b] = m0 + mass


def static_torques(cd, xml_model: mj.MjModel):
    m = xml_model
    with_bottle(m, BOTTLE_KG)
    bar = cd.Bar(m)
    d = mj.MjData(m)
    dof = [m.joint(j).dofadr[0] for j in JOINTS]
    poses = {}
    for row in (1, 2):
        for col in range(1, 6):
            poses[f"{row}단 {col}칸"] = cd.Pose.for_site(bar.site(f"slot_{row}_{col}") + [0, 0, .11], cd.REAR)
    for name, label in (("glass", "잔"), ("shaker", "셰이커"), ("strainer_lid", "거름 뚜껑"), ("bar_spoon", "바 스푼")):
        poses[label] = cd.Pose.for_site(bar.site(f"{name}_grip"), cd.FRONT)
    poses["작은 캡"] = cd.Pose.for_site(bar.site("cap_station") + [0, 0, .023], cd.FRONT)
    poses["서빙 자리"] = cd.Pose.for_site(bar.site("serving_station") + [0, 0, .065], cd.FRONT)
    reach = None
    for r in np.arange(1.10, .5, -.005):          # 어깨 높이에서 공구를 수평으로 가장 멀리
        try:
            p = cd.Pose(0.7, cd.FRONT, float(r), cd.UR_SHOULDER_Z)
            bar.solve(p)
            reach = p
            break
        except ValueError:
            continue
    if reach is None:
        raise SystemExit("어깨 높이에서 수평으로 닿는 자세를 못 찾았다(v9 역기구학 확인)")
    poses[f"수평으로 끝까지 뻗음(r {reach.r:.3f} m)"] = reach
    out = {}
    for name, pose in poses.items():
        q = bar.solve(pose)
        d.qpos[:] = bar.d.qpos
        d.qpos[bar.arm_qpos] = q
        d.qvel[:] = 0
        mj.mj_forward(m, d)
        out[name] = np.abs(d.qfrc_bias[dof])
    return out


def run_recipes(cd, m: mj.MjModel):
    bar = cd.Bar(m)
    acts = [m.actuator(i).name for i in range(m.nu)]
    rail_dof = m.joint("rail_x").dofadr[0]
    arm_dof = [m.joint(j).dofadr[0] for j in JOINTS]
    stat = {"force": np.zeros(m.nu), "rail_v": 0.0, "rail_a": 0.0, "joint_v": np.zeros(6), "time": {}}
    original = cd.Bar.step

    def step(self):
        original(self)
        d = self.d
        stat["force"] = np.maximum(stat["force"], np.abs(d.actuator_force))
        stat["rail_v"] = max(stat["rail_v"], abs(float(d.qvel[rail_dof])))
        stat["rail_a"] = max(stat["rail_a"], abs(float(d.qacc[rail_dof])))
        stat["joint_v"] = np.maximum(stat["joint_v"], np.abs(d.qvel[arm_dof]))

    cd.Bar.step = step
    base = m.opt.timestep
    try:
        for recipe in RUN_RECIPES:
            m.opt.timestep = bar.numeric("shake_recipe_timestep_s") if cd.RECIPE_KIND[recipe] == "shake" else base
            bar.reset(1, 0.0, 0.0)
            result = bar.run(recipe)
            stat["time"][recipe] = (result.get("serve_time_s"), result.get("judge_pass"))
    finally:
        cd.Bar.step = original
        m.opt.timestep = base
    stat["acts"] = acts
    return stat


def plot(static, run, limits, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib import font_manager
    fams = {f.name for f in font_manager.fontManager.ttflist}
    plt.rcParams["font.family"] = [f for f in ("Noto Sans CJK KR", "Noto Sans KR", "NanumGothic") if f in fams][:1] or ["sans-serif"]
    INK = "#222222"
    work = np.max([v for k, v in static.items() if not k.startswith("수평")], axis=0)
    horiz = [v for k, v in static.items() if k.startswith("수평")][0]
    need = MARGIN * np.maximum(np.maximum(work, horiz), run if run is not None else 0)
    x = np.arange(6)
    fig, ax = plt.subplots(figsize=(11, 5.2), dpi=140)
    w = .2
    ax.bar(x - 1.5 * w, work, w, color="#74c0fc", label="작업 자리 16곳 중 최대(멈춤, 병 1.2 kg)")
    ax.bar(x - .5 * w, horiz, w, color="#0c8599", label="수평으로 끝까지 뻗음(멈춤, 병 1.2 kg)")
    if run is not None:
        ax.bar(x + .5 * w, run, w, color="#e8590c", label="실제로 움직일 때 최대(진토닉 · 다이키리)")
    ax.bar(x + 1.5 * w, limits, w, color="#ced4da", label="UR5e 관절 한계(v9 모델)")
    for i in range(6):
        if need[i] < .5:
            continue
        ax.text(x[i] - .5 * w, need[i] + 2, f"필요 {need[i]:.1f}", ha="center", fontsize=8.5, color="#f08c00")
        ax.plot([x[i] - 2 * w, x[i] + w], [need[i]] * 2, color="#f08c00", lw=1.4, ls=(0, (3, 2)))
    ax.set_xticks(x, JOINT_KO)
    ax.set_ylabel("관절 토크 (N·m)")
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(frameon=False, fontsize=9, loc="upper right")
    ax.set_title("관절마다 필요한 토크 — 시뮬레이터 v9 (MuJoCo 3.17.0) · 노란 점선 = 필요(세 값 중 큰 값 × 2)",
                 loc="left", fontsize=12, color=INK)
    fig.tight_layout()
    fig.savefig(path, facecolor="white")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sim", type=Path, default=Path.home() / "Desktop" / "cocktail_robot_v9")
    ap.add_argument("--run", action="store_true")
    ap.add_argument("--plot", action="store_true")
    a = ap.parse_args()
    cd = load(a.sim.resolve())
    xml = (a.sim.resolve() / "cocktail_robot.xml")
    static = static_torques(cd, mj.MjModel.from_xml_path(str(xml)))
    m = mj.MjModel.from_xml_path(str(xml))
    limits = np.array([m.actuator_forcerange[m.actuator(n).id][1] for n in
                       ("a1_pan", "a2_lift", "a3_elbow", "a4_wrist1", "a5_wrist2", "a6_wrist3")])
    print(f"== 1. 멈춘 자세에서 중력을 버티는 토크(N·m), 손끝에 병 {BOTTLE_KG} kg")
    print("   자세".ljust(30) + "".join(f"{j:>10s}" for j in JOINT_KO))
    for k, v in static.items():
        print(f"   {k:28s}" + "".join(f"{t:10.1f}" for t in v))
    work = np.max([v for k, v in static.items() if not k.startswith("수평")], axis=0)
    horiz = [v for k, v in static.items() if k.startswith("수평")][0]
    print("   작업 자리 최대".ljust(30) + "".join(f"{t:10.1f}" for t in work))
    print(f"   필요(큰 값 × {MARGIN:g})".ljust(30) + "".join(f"{t:10.1f}" for t in MARGIN * np.maximum(work, horiz)))
    print("   UR5e 한계".ljust(30) + "".join(f"{t:10.1f}" for t in limits))
    run = None
    st = None
    if a.run:
        st = run_recipes(cd, m)
        f = dict(zip(st["acts"], st["force"]))
        run = np.array([f[n] for n in ("a1_pan", "a2_lift", "a3_elbow", "a4_wrist1", "a5_wrist2", "a6_wrist3")])
        print("== 2. 실제로 움직일 때 최댓값(진토닉 · 다이키리)")
        for r, (t, ok) in st["time"].items():
            print(f"   {r}: 서빙까지 {t} s, 판정 {ok}")
        print("   관절 토크(N·m) " + ", ".join(f"{k} {v:.1f}" for k, v in zip(JOINT_KO, run)))
        print("   관절 속도(°/s)  " + ", ".join(f"{k} {math.degrees(v):.0f}" for k, v in zip(JOINT_KO, st["joint_v"])))
        print(f"   레일: 힘 {f['rail_motor']:.0f} N (한계 {m.actuator_forcerange[m.actuator('rail_motor').id][1]:.0f}),"
              f" 속도 {st['rail_v']:.2f} m/s, 가속도 {st['rail_a']:.2f} m/s²")
        print(f"   셰이킹 머신 모터: 힘 {f['shaker_motor']:.0f} N (한계 {m.actuator_forcerange[m.actuator('shaker_motor').id][1]:.0f})")
        print(f"   집게: 힘 {f['jaw_motor']:.0f} N (한계 {m.actuator_forcerange[m.actuator('jaw_motor').id][1]:.0f})")
        rail_mass = float(m.body_subtreemass[m.body("rail_carriage").id])
        print(f"   레일에 실린 질량(대차 · 받침 · 팔 · 집게) {rail_mass:.1f} kg + 병 {BOTTLE_KG} kg")
        need = MARGIN * np.maximum(np.maximum(work, horiz), run)
        print("   필요(멈춤 · 움직임 중 큰 값 × 2) " + ", ".join(f"{k} {v:.1f}" for k, v in zip(JOINT_KO, need)))
    if a.plot:
        plot(static, run, limits, OUT_PNG)
        print("그림:", OUT_PNG)


if __name__ == "__main__":
    main()
