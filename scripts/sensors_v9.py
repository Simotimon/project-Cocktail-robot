"""센서 설계(docs/sensors.md)의 확인 숫자와 그림을 시뮬레이터 v9 로 만든다.

사용법:
    uv run python scripts/sensors_v9.py --sim <v9 폴더> --plot      # 진토닉 한 잔, 약 2분

v9 폴더는 읽기만 한다. v9 가 진토닉을 만드는 동안 손목 카메라가 실제로 찍은 프레임
(잔 · 진 · 토닉을 찾을 때)을 가로채 저장하고, 같은 순간의 물체 분할 영상으로
- 물체가 화면에서 몇 픽셀 폭인지
- 픽셀 하나가 실제로 몇 mm 인지(거리 × 화각)
를 잰다. 위치 오차와 저울 값은 v9 결과(vision, scale)를 그대로 쓴다.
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
OUT_PNG = ROOT / "docs" / "images" / "sensors_v9.png"
RECIPE = "gin_tonic"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sim", type=Path, default=Path.home() / "Desktop" / "cocktail_robot_v9")
    ap.add_argument("--plot", action="store_true")
    a = ap.parse_args()
    sim = a.sim.resolve()
    os.chdir(sim)
    sys.path.insert(0, str(sim))
    sys.argv = sys.argv[:1]
    sys.dont_write_bytecode = True                 # v9 폴더에 __pycache__ 를 만들지 않는다(읽기만)
    import cocktail_demo as cd

    m = mj.MjModel.from_xml_path(str(sim / "cocktail_robot.xml"))
    bar = cd.Bar(m)
    frames = []
    original = cd.Bar.capture

    def capture(self):
        rgb, depth = original(self)
        seg_r = mj.Renderer(self.m, cd.WRIST_CAM_H, cd.WRIST_CAM_W)
        seg_r.enable_segmentation_rendering()
        seg_r.update_scene(self.d, camera=self.cam_id)
        seg = seg_r.render()[..., 0].copy()            # geom id 마다
        seg_r.close()
        name = self.phase.replace("look for ", "")
        frames.append({"name": name, "rgb": rgb, "depth": depth, "seg": seg,
                       "cam": self.d.cam_xpos[self.cam_id].copy(), "obj": self.d.body(name).xpos.copy()})
        return rgb, depth

    cd.Bar.capture = capture
    try:
        bar.reset(1, 0.0, 0.0)
        result = bar.run(RECIPE)
    finally:
        cd.Bar.capture = original

    fovy = float(m.cam_fovy[m.camera("wrist_cam").id])
    H, W = cd.WRIST_CAM_H, cd.WRIST_CAM_W
    rows = []
    for f in frames:
        body = m.body(f["name"]).id
        mask = np.isin(f["seg"], [g for g in range(m.ngeom) if m.geom_bodyid[g] == body])
        if not mask.any():
            rows.append((f["name"], 0, 0, 0, 0)); continue
        ys, xs = np.nonzero(mask)
        mid = int(np.median(ys))
        row = np.nonzero(mask[mid])[0]
        width_px = int(row.max() - row.min() + 1)
        dist = float(np.median(f["depth"][mask]))      # 카메라 축 방향 거리(m)
        mm_per_px = 1000 * 2 * dist * math.tan(math.radians(fovy) / 2) / H
        rows.append((f["name"], dist, width_px, mm_per_px, int(mask.sum())))
        f["mask"] = mask
        f["box"] = (xs.min(), xs.max(), ys.min(), ys.max())

    print(f"== 손목 카메라 {W}×{H}, 세로 화각 {fovy:.0f}° (v9 진토닉 실행 중 실제 프레임)")
    vis = result.get("vision") or {}
    for name, dist, wpx, mmpx, n in rows:
        v = vis.get(name, {})
        print(f"   {name:14s} 거리 {dist:.3f} m · 폭 {wpx} px · 픽셀 하나 {mmpx:.2f} mm · 물체 픽셀 {n}"
              f" · 위치 오차 {v.get('error_mm')} mm · 지도에서 벗어남 {v.get('offset_from_map_mm')} mm · 색 일치 {v.get('colour_match')}")
    print("== 저울(v9 결과): " + ", ".join(f"{k} 저울 {s['scale_ml']} ml / 진짜 {s['true_ml']} ml"
                                      for k, s in (result.get("scale") or {}).items()))
    print(f"== 판정 {result.get('judge_pass')}, 서빙까지 {result.get('serve_time_s')} s")

    if a.plot and frames:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        from matplotlib import font_manager
        from matplotlib.patches import Rectangle
        fams = {f.name for f in font_manager.fontManager.ttflist}
        plt.rcParams["font.family"] = [f for f in ("Noto Sans CJK KR", "Noto Sans KR", "NanumGothic") if f in fams][:1] or ["sans-serif"]
        ko = {"glass": "잔(잔 자리)", "bottle_gin": "진(2단)", "bottle_tonic": "토닉(1단)"}
        n = len(frames)
        fig, axes = plt.subplots(2, n, figsize=(4.4 * n, 7.0), dpi=140)
        axes = np.atleast_2d(axes).reshape(2, n)
        for i, (f, r) in enumerate(zip(frames, rows)):
            ax = axes[0, i]
            ax.imshow(f["rgb"])
            if "box" in f:
                x0, x1, y0, y1 = f["box"]
                ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fill=False, ec="#ffd43b", lw=1.6))
            ax.set_title(f"{ko.get(f['name'], f['name'])}: 폭 {r[2]} px · 1 px ≈ {r[3]:.2f} mm", fontsize=11, loc="left")
            ax.axis("off")
            ax2 = axes[1, i]
            dd = np.where(f["depth"] > 1.5, np.nan, f["depth"])
            im = ax2.imshow(dd, cmap="viridis")
            ax2.set_title(f"깊이(m) · 물체까지 {r[1]:.3f} m", fontsize=11, loc="left")
            ax2.axis("off")
            fig.colorbar(im, ax=ax2, fraction=.035, pad=.02)
        fig.suptitle(f"손목 RGB-D 카메라가 실제로 찍은 프레임 — v9 진토닉, {W}×{H}, 세로 화각 {fovy:.0f}°, 노란 상자 = 찾는 물체",
                     x=.01, ha="left", fontsize=12.5, fontweight="bold")
        fig.tight_layout(rect=(0, 0, 1, .94), h_pad=3.0)
        fig.savefig(OUT_PNG, facecolor="white")
        print("그림:", OUT_PNG)


if __name__ == "__main__":
    main()
