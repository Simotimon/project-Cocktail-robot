"""닿는지 확인 그림 — scripts/check_reach.py 결과를 위에서 본 배치와 옆에서 본 단면으로 그린다."""

from __future__ import annotations

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import mujoco  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib import font_manager  # noqa: E402
from matplotlib.patches import Circle, Rectangle  # noqa: E402

for f in font_manager.findSystemFonts():
    if "NotoSansCJK" in f or "NanumGothic" in f:
        font_manager.fontManager.addfont(f)
_have = {f.name for f in font_manager.fontManager.ttflist}
plt.rcParams["font.family"] = [n for n in ("Noto Sans CJK KR", "Noto Sans CJK JP", "NanumGothic", "Malgun Gothic",
                                           "AppleGothic") if n in _have] + ["DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False

TEAL, RED, ORANGE, GRAY, BROWN = "#0F6E56", "#C0392B", "#D9822B", "#888780", "#8C6A4A"


def reach_radius(m: mujoco.MjModel, n: int = 20000) -> tuple[np.ndarray, float]:
    """어깨 관절에서 손끝(pinch)까지 가장 먼 거리를 관절을 무작위로 돌려 잰다."""
    d = mujoco.MjData(m)
    names = [f"robot_arm_{j}_joint" for j in ["shoulder_pan", "shoulder_lift", "elbow", "wrist_1", "wrist_2", "wrist_3"]]
    adr = [m.joint(j).qposadr[0] for j in names]
    lo = np.array([m.jnt_range[m.joint(j).id][0] for j in names]); hi = np.array([m.jnt_range[m.joint(j).id][1] for j in names])
    rng = np.random.default_rng(1); pinch = m.site("robot_arm_gripper_pinch").id
    best = 0.0; shoulder = None
    for _ in range(n):
        d.qpos[:] = m.qpos0; d.qpos[adr] = rng.uniform(lo, hi); mujoco.mj_kinematics(m, d)
        shoulder = d.body("robot_arm_upper_arm_link").xpos.copy()
        best = max(best, float(np.linalg.norm(d.site_xpos[pinch] - shoulder)))
    return shoulder, best


def plot(results: dict, out: Path) -> None:
    import check_reach as cr
    m = cr.load(cr.VERSIONS["v2"])
    shoulder, R = reach_radius(m)
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(15, 6.2), gridspec_kw={"width_ratios": [1.55, 1]})

    # ① 위에서 본 배치
    ax = ax1
    ax.add_patch(Rectangle((-1.2, -0.4), 2.4, 0.8, fc="#EFE6DA", ec=BROWN, lw=1))
    ax.add_patch(Rectangle((-1.0, 0.47), 2.0, 0.3, fc="#D8C8B4", ec=BROWN, lw=1))
    ax.text(0, 0.72, "진열장(3단)", ha="center", fontsize=9, color=BROWN)
    for x in (-0.3, 0.0, 0.3):
        ax.add_patch(Rectangle((x - 0.15, -0.4), 0.3, 0.18, fc="#DDE8F2", ec=GRAY, lw=0.8))
    ax.text(0, -0.37, "픽업 칸 3개", ha="center", fontsize=8, color=GRAY)
    ax.add_patch(Rectangle((0.65, -0.2), 0.2, 0.2, fc="#CFEBDF", ec=TEAL, lw=0.8))
    ax.text(0.75, -0.23, "셰이킹 머신", ha="center", fontsize=8, color=TEAL)
    ax.add_patch(Rectangle((-1.1, -0.19), 0.4, 0.14, fc="#E6E6E6", ec=GRAY, lw=0.8))
    ax.text(-0.9, -0.24, "잔 거치대", ha="center", fontsize=8, color=GRAY)
    # 레일 이동 범위
    ax.plot([-0.8, 0.8], [0.165, 0.165], color=RED, ls="--", lw=2.2, label="v1 레일 이동 ±0.8 m (2.0 m)")
    ax.plot([-0.9, 0.9], [0.135, 0.135], color=TEAL, lw=2.6, label="v2 레일 이동 ±0.9 m (2.2 m)")
    # v1 자리(옛 배치)
    for x in (-1.04, -0.95, -0.86):
        ax.add_patch(Circle((x, -0.12), 0.035, fc="none", ec=RED, ls="--", lw=1))
    ax.add_patch(Circle((0.41, -0.1), 0.045, fc="none", ec=RED, ls="--", lw=1))
    ax.annotate("v1 잔 간격 9 cm:\n손가락이 옆 잔에 닿음(틈 0 mm)", (-0.95, -0.085), (-1.18, 0.33), fontsize=8.5, color=RED,
                arrowprops=dict(arrowstyle="->", color=RED, lw=0.8))
    ax.annotate("v1 뚜껑: 통 옆 12 cm\n(틈 3 mm)", (0.41, -0.06), (0.15, 0.33), fontsize=8.5, color=RED,
                arrowprops=dict(arrowstyle="->", color=RED, lw=0.8))
    # v2 목표
    v2 = results.get("v2", [])
    first = {"ok": True, "warn": True}
    for r in v2:
        if r.target.sanity:
            continue
        x, y, _ = r.target.pos
        ok = r.verdict == "닿음"
        key = "ok" if ok else "warn"
        ax.scatter([x], [y], marker="o" if ok else "^", s=46 if ok else 70, color=TEAL if ok else ORANGE,
                   edgecolor="white", lw=0.6, zorder=5,
                   label=("v2 닿음(여유 있음)" if ok else "v2 닿음, 여유 부족") if first[key] else None)
        first[key] = False
    mid = {r.target.name: r for r in results.get("중간", [])}
    v2d = {r.target.name: r for r in v2}
    if "잔 거치대 0" in mid and "잔 거치대 0" in v2d:
        a, b = mid["잔 거치대 0"], v2d["잔 거치대 0"]
        ax.annotate(f"왼쪽 끝 잔: 레일 2.0 m면 팔 {a.stretch*100:.0f}% 뻗음\n→ 2.2 m면 {b.stretch*100:.0f}%",
                    (-1.05, -0.12), (-1.18, -0.62), fontsize=8.5, color=TEAL, arrowprops=dict(arrowstyle="->", color=TEAL, lw=0.8))
    if "뚜껑 잡기(위에서)" in mid and "뚜껑 잡기(위에서)" in v2d:
        a, b = mid["뚜껑 잡기(위에서)"], v2d["뚜껑 잡기(위에서)"]
        ax.annotate(f"오른쪽 끝 뚜껑: 레일 {a.rail_m:+.2f} m(한계까지 {(a.soft_m-abs(a.rail_m))*100:.0f} cm)\n"
                    f"→ {b.rail_m:+.2f} m(한계까지 {(b.soft_m-abs(b.rail_m))*100:.0f} cm)",
                    (0.97, -0.1), (0.35, -0.62), fontsize=8.5, color=TEAL, arrowprops=dict(arrowstyle="->", color=TEAL, lw=0.8))
    ax.set_xlim(-1.25, 1.25); ax.set_ylim(-0.72, 0.82); ax.set_aspect("equal")
    ax.set_xlabel("레일 방향 x (m) · 손님이 볼 때 왼쪽 -"); ax.set_ylabel("앞뒤 y (m) · 위쪽이 진열장")
    ax.set_title("위에서 본 배치: 레일 길이와 물건 자리(v1 → v2)", fontsize=11)
    ax.legend(loc="upper right", fontsize=8, framealpha=0.9)
    ax.grid(alpha=0.25)

    # ② 옆에서 본 단면(x = 0)
    ax = ax2
    ax.add_patch(Rectangle((-0.4, 0), 0.8, 0.9, fc="#EFE6DA", ec=BROWN, lw=1))
    ax.text(-0.38, 0.86, "작업대 0.9 m", fontsize=8, color=BROWN)
    ax.add_patch(Rectangle((0.47, 0), 0.3, 0.95, fc="#D8C8B4", ec=BROWN, lw=1))
    for z in (0.95, 1.30, 1.65):
        ax.plot([0.47, 0.77], [z, z], color=BROWN, lw=2)
    ax.add_patch(Rectangle((0.755, 0.95), 0.02, 1.0, fc=BROWN, ec=BROWN))
    ax.text(0.5, 1.93, "진열장 3단", fontsize=8, color=BROWN)
    ax.add_patch(Rectangle((-0.4, 0.9), 0.18, 0.21, fc="#DDE8F2", ec=GRAY, lw=0.8))
    ax.text(-0.39, 1.14, "픽업 칸", fontsize=8, color=GRAY)
    ax.add_patch(Rectangle((0.11, 0.9), 0.08, 0.03, fc=GRAY))
    ax.add_patch(Circle((shoulder[1], shoulder[2]), R, fc="none", ec=TEAL, lw=1.6))
    ax.scatter([shoulder[1]], [shoulder[2]], color="black", s=30, zorder=5)
    ax.text(shoulder[1] + 0.03, shoulder[2] - 0.05, "어깨 관절", fontsize=8)
    for r in v2:
        if r.target.sanity:
            continue
        _, y, z = r.target.pos
        ok = r.verdict == "닿음"
        ax.scatter([y], [z], marker="o" if ok else "^", s=40 if ok else 64, color=TEAL if ok else ORANGE,
                   edgecolor="white", lw=0.6, zorder=5)
    ax.set_xlim(-0.75, 1.05); ax.set_ylim(0.0, 2.25); ax.set_aspect("equal")
    ax.set_xlabel("앞뒤 y (m) · 오른쪽이 진열장"); ax.set_ylabel("높이 z (m)")
    ax.set_title(f"옆에서 본 단면: 원 안이 손끝이 닿는 곳(반지름 {R:.2f} m)", fontsize=11)
    ax.grid(alpha=0.25)

    fig.suptitle("닿는지 확인 — 목표 28곳(scripts/check_reach.py, MuJoCo " + mujoco.__version__ + ")", fontsize=12)
    fig.tight_layout()
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, dpi=140)
    plt.close(fig)
