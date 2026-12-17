"""동작 설계서(docs/behavior.md)의 상태별 시간을 시뮬레이터 v9 로 잰다.

사용법:
    uv run python scripts/phase_times_v9.py --sim <v9 폴더>                       # 쿠바 리브레 · 다이키리, 약 5분
    uv run python scripts/phase_times_v9.py --sim <v9 폴더> --recipes highball      # 다른 메뉴

v9 폴더는 읽기만 한다. v9 의 run_recipe() 와 같은 순서로 부르면서 단계 사이의 시뮬레이션 시각을 적는다.
상태 이름은 docs/behavior.md 와 같다. 재료가 3개인 메뉴가 빌드 · 셰이크에서 가장 오래 걸린다(재료 수가 최대).
"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

import mujoco as mj

STATES = {
    "S1": "잔 찾기", "S2": "병 꺼내기", "S3": "붓기", "S4": "병 돌려놓기", "S5": "젓기",
    "S6": "셰이커 닫기", "S7": "흔들기", "S8": "캡 열고 거르기", "S9": "서빙", "S10": "셰이커 정리",
}


def timed_run_recipe(cd):
    def run_recipe(self, recipe):
        log = self._state_log = []
        t = lambda: float(self.d.time)  # noqa: E731
        mark = lambda s, start: log.append((s, t() - start))  # noqa: E731
        target = "shaker" if cd.RECIPE_KIND[recipe] == "shake" else "glass"
        s = t(); self.look_for_glass(); mark("S1", s)
        for ingredient, amount in cd.RECIPES[recipe]:
            name = f"bottle_{ingredient}"
            s = t()
            self.change(x=self.turn_x(float(self.homes[name][0])), seconds=.9)
            self.turn(cd.REAR)
            self.extract_bottle(name); mark("S2", s)
            s = t(); self.turn(cd.FRONT); self.pour_bottle(name, ingredient, target, amount); mark("S3", s)
            s = t(); self.turn(cd.REAR); self.return_bottle(name); mark("S4", s)
        s = t(); self.turn(cd.FRONT)
        if target == "shaker":
            self.pick_front("strainer_lid", high=1.29)
            self.seat("seal_body_lid", "lid_body_seal", "body_lid_seal"); mark("S6", s)
            s = t(); self.machine_shake(); mark("S7", s)
            s = t(); self.remove_cap(); self.strain(); mark("S8", s)
        else:
            self.stir(); mark("S5", s)
        s = t(); self.serve(); mark("S9", s)
        if target == "shaker":
            s = t(); self.cleanup_shaker(); mark("S10", s)
        return self.report(recipe)
    return run_recipe


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sim", type=Path, default=Path.home() / "Desktop" / "cocktail_robot_v9")
    ap.add_argument("--recipes", nargs="+", default=["cuba_libre", "daiquiri"])
    a = ap.parse_args()
    sim = a.sim.resolve()
    os.chdir(sim)
    sys.path.insert(0, str(sim))
    sys.argv = sys.argv[:1]
    sys.dont_write_bytecode = True                 # v9 폴더에 __pycache__ 를 만들지 않는다(읽기만)
    import cocktail_demo as cd

    m = mj.MjModel.from_xml_path(str(sim / "cocktail_robot.xml"))
    bar = cd.Bar(m)
    original = cd.Bar.run_recipe
    cd.Bar.run_recipe = timed_run_recipe(cd)
    base = m.opt.timestep
    try:
        for recipe in a.recipes:
            m.opt.timestep = bar.numeric("shake_recipe_timestep_s") if cd.RECIPE_KIND[recipe] == "shake" else base
            bar.reset(1, 0.0, 0.0)
            result = bar.run(recipe)
            log = getattr(bar, "_state_log", [])
            kind = cd.RECIPE_KIND[recipe]
            print(f"== {recipe}({kind}, 재료 {len(cd.RECIPES[recipe])}개): 서빙까지 {result.get('serve_time_s')} s,"
                  f" 판정 {result.get('judge_pass')}")
            per = {}
            for s, dt in log:
                per.setdefault(s, []).append(dt)
            for s, dts in per.items():
                each = " · ".join(f"{d:.1f}" for d in dts)
                print(f"   {s:4s} {STATES[s]:10s} {sum(dts):6.1f} s  ({len(dts)}번: {each})")
            print(f"   합 {sum(dt for _, dt in log):.1f} s")
    finally:
        cd.Bar.run_recipe = original
        m.opt.timestep = base


if __name__ == "__main__":
    main()
