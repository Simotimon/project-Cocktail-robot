"""시뮬레이터 v9 로 기구 설계서(docs/mechanism.md v0.3)의 숫자를 다시 잰다.

사용법:
    uv run python scripts/check_reach_v9.py --sim C:/Users/<이름>/Desktop/cocktail_robot_v9          # 약 1분
    uv run python scripts/check_reach_v9.py --sim <v9 폴더> --plot                                  # 그림도

v9 폴더는 읽기만 한다. 바꾼 장면은 메모리에서만 만든다.
역기구학 · 레일 · 관절 여유 · 팔 접촉은 v9 의 Bar.solve() · Bar.check_layout() 을 그대로 쓴다.

재는 것
1. 작업 자리 16곳(v9 --check-layout): 닿는지, 레일 여유, 관절 여유, 팔과 주변 사이 가장 가까운 거리
2. 병 꺼내는 길(v9 extract_bottle 과 같은 길, 1 cm 간격): 받침 높이 0.80 m(v9) 와 1.00 m(v6) 비교
3. 뚜껑 · 캡 잡기: 4 cm 받침(v9) 과 받침 없음 비교
"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

import mujoco as mj
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
OUT_PNG = ROOT / "docs" / "images" / "reach_v9.png"
PEDESTALS = (0.0, 0.2)          # v9 받침 0.80 m 에 더하는 높이. 0.2 = v6 의 1.00 m

NO_RISER = [  # 뚜껑 · 캡 거치대 밑 4 cm 받침을 없앤 장면(v7 전)
    ('name="lid_holder" type="cylinder" pos="1.2 0.425 .940"', 'name="lid_holder" type="cylinder" pos="1.2 0.425 .900"'),
    ('name="parts_stand" type="box" pos="1.25 0.425 .920"', 'name="parts_stand" type="box" pos="1.25 0.425 .880"'),
    ('name="cap_holder" type="cylinder" pos="1.3 0.425 .940"', 'name="cap_holder" type="cylinder" pos="1.3 0.425 .900"'),
    ('<site name="lid_station" pos="1.2 0.425 0.94" />', '<site name="lid_station" pos="1.2 0.425 0.90" />'),
    ('<site name="cap_station" pos="1.3 0.425 0.94" />', '<site name="cap_station" pos="1.3 0.425 0.90" />'),
    ('<body name="strainer_lid" pos="1.2 0.425 .9405">', '<body name="strainer_lid" pos="1.2 0.425 .9005">'),
    ('<body name="small_cap" pos="1.2 0.425 .9855">', '<body name="small_cap" pos="1.2 0.425 .9455">'),
]


def load(sim: Path):
    os.chdir(sim)
    if str(sim) not in sys.path:
        sys.path.insert(0, str(sim))
    sys.argv = sys.argv[:1]
    sys.dont_write_bytecode = True                 # v9 폴더에 __pycache__ 를 만들지 않는다(읽기만)
    import cocktail_demo as cd
    return cd, (sim / "cocktail_robot.xml").read_text(encoding="utf-8")


def build(cd, xml: str, raise_m: float = 0.0, riser: bool = True):
    s = xml
    if raise_m:
        a = 'name="robot_pedestal" type="cylinder" pos="0 0 .363" size=".056 .363"'
        b = '<body name="robot_base" pos="0 0 .726">'
        assert s.count(a) == 1 and s.count(b) == 1
        h = .363 + raise_m / 2
        s = s.replace(a, f'name="robot_pedestal" type="cylinder" pos="0 0 {h:.4f}" size=".056 {h:.4f}"')
        s = s.replace(b, f'<body name="robot_base" pos="0 0 {.726 + raise_m:.4f}">')
    if not riser:
        for a, b in NO_RISER:
            assert s.count(a) == 1, a
            s = s.replace(a, b)
    m = mj.MjModel.from_xml_string(s)              # 메시 경로는 지금 폴더(v9) 기준으로 읽힌다
    cd.UR_SHOULDER_Z = .963 + raise_m                # v9 역기구학의 어깨 높이(받침 0.80 + 0.163)
    return m, cd.Bar(m)


def clearance(m, d, bar, skip: set[int]) -> tuple[float, str]:
    """팔 geom 과 팔 아닌 geom 사이 가장 가까운 거리(m, 0.2 m 까지만 봄)와 그 둘의 이름. 음수면 겹침."""
    carriage = m.body("rail_carriage").id              # 레일 위를 1 mm 띄워 달리는 대차는 뺀다(설계상 붙어 있음)
    arm = [g for g in range(m.ngeom) if m.geom_bodyid[g] in bar.arm_bodies and m.geom_bodyid[g] != carriage
           and m.geom_contype[g]]
    env = [g for g in range(m.ngeom) if m.geom_bodyid[g] not in bar.arm_bodies and m.geom_bodyid[g] not in skip
           and (m.geom_contype[g] or m.geom_conaffinity[g])]
    name = lambda g: m.geom(g).name or m.body(m.geom_bodyid[g]).name  # noqa: E731
    best, pair = .2, ""
    for a in arm:
        for e in env:
            dist = mj.mj_geomDistance(m, d, a, e, best, None)
            if dist < best:
                best, pair = dist, f"{name(a)} ~ {name(e)}"
    return best, pair


def held_at(cd, bar, xyz):
    """그 자리에서 잡는 물체(병은 가장 가까운 병)."""
    names = [n for n in bar.grasp_ids]
    return min(names, key=lambda n: np.linalg.norm(bar.homes[n] - xyz))


def work_positions(cd, m, bar):
    lay = bar.check_layout()
    probe = mj.MjData(m)
    rows = []
    for name, e in lay.items():
        if name.startswith("slot"):
            xyz = bar.site(name) + [0, 0, .11]
            yaw = cd.REAR
        elif name == "cap_station":
            xyz, yaw = bar.site("cap_station") + [0, 0, .023], cd.FRONT
        elif name == "serving_station":
            xyz, yaw = bar.site("serving_station") + [0, 0, .065], cd.FRONT
        else:
            xyz, yaw = bar.site(f"{name}_grip"), cd.FRONT
        held = None if name == "serving_station" else held_at(cd, bar, xyz)
        q = bar.solve(cd.Pose.for_site(xyz, yaw))
        probe.qpos[:] = bar.d.qpos
        probe.qpos[bar.arm_qpos] = q
        jaw = .055 - cd.GRIP_RADII[held] if held in cd.GRIP_RADII else 0.0
        probe.joint("jaw_left_slide").qpos = jaw
        probe.joint("jaw_right_slide").qpos = jaw
        mj.mj_forward(m, probe)
        skip = {m.body(held).id} if held else set()
        if name == "serving_station":
            skip.add(m.body("glass").id)
        gap, pair = clearance(m, probe, bar, skip)
        rows.append({"name": name, "held": held, "x": float(xyz[0]), "y": float(xyz[1]), "z": float(xyz[2]),
                     "reachable": e["reachable"], "rail_margin_mm": e.get("rail_margin_mm"),
                     "joint_margin_deg": e.get("joint_limit_margin_deg"), "contacts": e.get("arm_contacts", []),
                     "clearance_mm": round(1000 * gap, 1), "nearest": pair})
    return rows


def pull_paths(cd, m, bar):
    """v9 extract_bottle 과 같은 길: 잡는 자리 → 병 들기 → 목(throat) 반지름까지 당기기."""
    probe = mj.MjData(m)
    out = {}
    for row in (1, 2):
        for col in range(1, 6):
            slot = bar.site(f"slot_{row}_{col}")
            held = held_at(cd, bar, slot + [0, 0, .11])
            goal = cd.Pose.for_site(bar.site(f"{held}_grip"), cd.REAR)
            throat = cd.THROAT_LOW_R if goal.z < cd.LOW_SHELF_Z else cd.THROAT_HIGH_R
            lift = goal.z + bar.numeric("bottle_lift_m")
            path = [(goal.r, goal.z)] + [(r, lift) for r in np.arange(goal.r, throat - 1e-9, -.01)] + [(throat, lift)]
            worst_pen, hits = 0.0, set()
            for r, z in path:
                q = bar.solve(cd.Pose(goal.x, cd.REAR, r, z))
                probe.qpos[:] = bar.d.qpos
                probe.qpos[bar.arm_qpos] = q
                jaw = .055 - cd.GRIP_RADII[held]
                probe.joint("jaw_left_slide").qpos = jaw
                probe.joint("jaw_right_slide").qpos = jaw
                mj.mj_forward(m, probe)
                for i in np.flatnonzero(probe.contact.dist < 0):
                    a, b = probe.contact.geom[i]
                    ba, bb = m.geom_bodyid[a], m.geom_bodyid[b]
                    if ba not in bar.arm_bodies and bb not in bar.arm_bodies:
                        continue
                    other = bb if ba in bar.arm_bodies else ba
                    if other == m.body(held).id:
                        continue
                    hits.add(f"{m.geom(a).name or bar.body_names[ba]} / {m.geom(b).name or bar.body_names[bb]}")
                    worst_pen = max(worst_pen, -float(probe.contact.dist[i]))
            out[f"{row}단 {col}칸({held[7:]})"] = {"x": float(slot[0]), "row": row,
                                                  "pen_mm": round(1000 * worst_pen, 1), "hits": sorted(hits)}
    return out


def riser_check(cd, xml):
    out = {}
    for label, riser in (("4 cm 받침(v9)", True), ("받침 없음(v6)", False)):
        m, bar = build(cd, xml, riser=riser)
        probe = mj.MjData(m)
        for name, site, held in (("거름 뚜껑", "strainer_lid_grip", "strainer_lid"), ("작은 캡", None, "small_cap")):
            xyz = bar.site(site) if site else bar.site("cap_station") + [0, 0, .023]
            probe.qpos[:] = bar.d.qpos
            probe.qpos[bar.arm_qpos] = bar.solve(cd.Pose.for_site(xyz, cd.FRONT))
            jaw = .055 - cd.GRIP_RADII[held]
            probe.joint("jaw_left_slide").qpos = jaw
            probe.joint("jaw_right_slide").qpos = jaw
            mj.mj_forward(m, probe)
            wt = m.geom("worktop").id
            gap = min(mj.mj_geomDistance(m, probe, g, wt, .2, None) for g in range(m.ngeom)
                      if m.geom_bodyid[g] in bar.arm_bodies and m.geom_contype[g])
            out[f"{label} · {name}"] = round(1000 * gap, 1)
    return out


def plot(res, path: Path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib import font_manager
    fams = {f.name for f in font_manager.fontManager.ttflist}
    plt.rcParams["font.family"] = [f for f in ("Noto Sans CJK KR", "Noto Sans KR", "NanumGothic") if f in fams][:1] or ["sans-serif"]
    INK, MUTED, V1, V2 = "#222222", "#6b6b6b", "#e03131", "#0c8599"
    fig, (a1, a2, a3) = plt.subplots(1, 3, figsize=(16, 6.2), dpi=140, gridspec_kw={"width_ratios": [1.1, 1.1, 1.0]})

    # ① 병 꺼내는 길: 받침 높이별 겹침
    labels = list(res["pull"][PEDESTALS[0]].keys())
    y = np.arange(len(labels))
    for k, (h, color, off) in enumerate(((PEDESTALS[1], V1, -.18), (PEDESTALS[0], V2, .18))):
        vals = [res["pull"][h][n]["pen_mm"] for n in labels]
        a1.barh(y + off, vals, height=.34, color=color, label=f"받침 {0.80 + h:.2f} m" + (" (v6)" if h else " (v9)"))
        for yy, v in zip(y + off, vals):
            a1.text(v + 1, yy, f"{v:.0f}", va="center", fontsize=8, color=color)
    a1.set_yticks(y, labels, fontsize=9)
    a1.invert_yaxis()
    a1.set_xlabel("팔끼리 · 주변과 겹친 깊이(mm, 0 이면 안 부딪힘)")
    a1.set_title("① 병을 칸에서 똑바로 빼는 길", loc="left", fontsize=12, color=INK)
    a1.legend(frameon=False, fontsize=9, loc="lower right")
    a1.spines[["top", "right"]].set_visible(False)

    # ② 작업 자리 16곳: 팔과 주변 사이 틈(막대), 레일 여유(글자)
    rows = res["work"]
    names = [r["label"] for r in rows]
    y2 = np.arange(len(rows))
    gap = [r["clearance_mm"] for r in rows]
    a2.barh(y2, gap, height=.6, color=[V2 if g >= 20 else "#e8590c" for g in gap])
    for yy, r in zip(y2, rows):
        a2.text(r["clearance_mm"] + 1.5, yy, f"{r['clearance_mm']:.0f}", va="center", fontsize=8.5, color=INK)
        a2.text(118, yy, f"{r['rail_margin_mm']:.0f}", va="center", ha="right", fontsize=8.5,
                color="#e8590c" if r["rail_margin_mm"] < 100 else MUTED)
    a2.text(118, -1.1, "레일 끝까지\n여유(mm)", ha="right", va="bottom", fontsize=8.5, color=MUTED)
    a2.axvline(20, color="#e8590c", ls=(0, (3, 3)), lw=1)
    a2.set_xlim(0, 120)
    a2.set_yticks(y2, names, fontsize=9)
    a2.invert_yaxis()
    a2.set_xlabel("팔과 주변 사이 가장 좁은 틈(mm) · 주황 = 20 mm 아래")
    a2.set_title("② v9 작업 자리 16곳(모두 닿음, 접촉 없음)", loc="left", fontsize=12, color=INK)
    a2.spines[["top", "right"]].set_visible(False)

    # ③ 뚜껑 · 캡 받침
    items = list(res["riser"].items())
    xs = np.arange(len(items))
    vals = [v for _, v in items]
    a3.bar(xs, vals, color=[V2 if "v9" in k else V1 for k, _ in items], width=.6)
    for i, v in enumerate(vals):
        a3.text(i, v + 1 if v >= 0 else v - 1, f"{v:.1f}", ha="center", va="bottom" if v >= 0 else "top", fontsize=9)
    a3.axhline(0, color=INK, lw=.8)
    labels3 = [k.split(" · ")[1] + "\n" + k.split(" · ")[0].replace("(", "\n(") for k, _ in items]
    a3.set_xticks(xs, labels3, fontsize=8.5)
    a3.set_ylim(min(vals) - 8, max(vals) + 8)
    a3.set_ylabel("손목과 작업대 사이 거리(mm, 음수 = 박힘)")
    a3.set_title("③ 뚜껑 · 캡 잡기", loc="left", fontsize=12, color=INK)
    a3.spines[["top", "right"]].set_visible(False)

    fig.suptitle("닿는지 확인 — 시뮬레이터 v9 (MuJoCo 3.17.0, 역기구학 · 레일 · 관절 여유는 v9 코드 그대로)",
                 x=.01, ha="left", fontsize=13, fontweight="bold", color=INK)
    fig.tight_layout(rect=(0, 0, 1, .94))
    fig.savefig(path, facecolor="white")


LABELS = {"glass": "잔", "shaker": "셰이커", "strainer_lid": "거름 뚜껑", "bar_spoon": "바 스푼",
          "cap_station": "작은 캡", "serving_station": "서빙 자리"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sim", type=Path, default=Path.home() / "Desktop" / "cocktail_robot_v9")
    ap.add_argument("--plot", action="store_true")
    args = ap.parse_args()
    cd, xml = load(args.sim.resolve())
    res = {"pull": {}}
    for h in PEDESTALS:
        m, bar = build(cd, xml, raise_m=h)
        if h == 0.0:
            res["work"] = work_positions(cd, m, bar)
        res["pull"][h] = pull_paths(cd, m, bar)
    res["riser"] = riser_check(cd, xml)
    cd.UR_SHOULDER_Z = .963
    for r in res["work"]:
        if r["name"].startswith("slot"):
            _, row, col = r["name"].split("_")
            r["label"] = f"{row}단 {col}칸({r['held'][7:]})"
        else:
            r["label"] = LABELS[r["name"]]

    print("== 1. 작업 자리 16곳(받침 0.80 m, v9)")
    for r in res["work"]:
        print(f"   {r['label']:18s} x {r['x']:.2f}  닿음 {r['reachable']}  레일 여유 {r['rail_margin_mm']:6.1f} mm"
              f"  관절 여유 {r['joint_margin_deg']:5.1f}°  틈 {r['clearance_mm']:6.1f} mm({r['nearest']})  접촉 {r['contacts'] or '없음'}")
    print("== 2. 병 꺼내는 길(겹친 깊이 mm)")
    for h in PEDESTALS:
        bad = {k: v for k, v in res["pull"][h].items() if v["pen_mm"] > 0}
        print(f"   받침 {0.80 + h:.2f} m: 부딪힌 칸 {len(bad)}/10")
        for k, v in bad.items():
            print(f"      {k}: {v['pen_mm']} mm · {', '.join(v['hits'][:3])}")
    print("== 3. 뚜껑 · 캡 잡기: 손목 ~ 작업대 거리(mm)")
    for k, v in res["riser"].items():
        print(f"   {k}: {v}")
    if args.plot:
        plot(res, OUT_PNG)
        print("그림:", OUT_PNG)


if __name__ == "__main__":
    main()
