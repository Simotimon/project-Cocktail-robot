"""장면의 home 키프레임을 다시 만든다 — 로봇 모델이나 물체 위치를 바꾼 뒤에 돌린다.

    uv run python scripts/make_home_key.py

home: 레일 가운데(0), 그리퍼는 잔 자리 저울 위 0.26 m에서 아래를 본다. 다른 물체는 XML에 적힌 자리.
"""

from pathlib import Path
import re

import mujoco
import numpy as np

SCENE = Path(__file__).resolve().parents[1] / "scenes" / "cocktail_bar.xml"
ARM = ["shoulder_pan", "shoulder_lift", "elbow", "wrist_1", "wrist_2", "wrist_3"]
SEED = np.array([1.0, -2.29, 2.31, -1.59, -1.57, -0.57])
ABOVE_SCALE = 0.26  # m


def solve_home(m: mujoco.MjModel) -> np.ndarray:
    d = mujoco.MjData(m)
    qadr = [m.joint(f"robot_arm_{n}_joint").qposadr[0] for n in ARM]
    dadr = [m.joint(f"robot_arm_{n}_joint").dofadr[0] for n in ARM]
    pinch = m.site("robot_arm_gripper_pinch").id
    mujoco.mj_forward(m, d)
    target = d.site_xpos[m.site("pour_spot").id] + np.array([0, 0, ABOVE_SCALE])
    q = SEED.copy()
    jp = np.zeros((3, m.nv)); jr = np.zeros((3, m.nv))
    for _ in range(500):
        d.qpos[:] = m.qpos0; d.qpos[qadr] = q
        mujoco.mj_forward(m, d)
        R = d.site_xmat[pinch].reshape(3, 3)
        e = np.concatenate([target - d.site_xpos[pinch], np.cross(R[:, 2], [0, 0, -1.0])])
        if np.linalg.norm(e) < 1e-7:
            break
        mujoco.mj_jacSite(m, d, jp, jr, pinch)
        J = np.vstack([jp[:, dadr], jr[:, dadr]])
        q += 0.5 * (J.T @ np.linalg.solve(J @ J.T + 1e-4 * np.eye(6), e))
    assert np.linalg.norm(e[:3]) < 1e-4, "home 자세를 못 풀었다"
    return np.round(q, 4)


def main() -> None:
    xml = SCENE.read_text(encoding="utf-8")
    xml = re.sub(r"\n  <!-- home:.*?</keyframe>\n", "\n", xml, flags=re.S)
    SCENE.write_text(xml, encoding="utf-8")
    m = mujoco.MjModel.from_xml_path(str(SCENE))
    q = solve_home(m)
    qpos = m.qpos0.copy(); ctrl = np.zeros(m.nu)
    for n, v in zip(ARM, q):
        qpos[m.joint(f"robot_arm_{n}_joint").qposadr[0]] = v
        ctrl[m.actuator(f"robot_arm_{n}").id] = v
    fmt = lambda a: " ".join(f"{x:.6g}" for x in a)  # noqa: E731
    key = ("\n  <!-- home: 레일 가운데, 그리퍼는 잔 자리 저울 위 0.26 m. scripts/make_home_key.py 로 만든다 -->\n"
           "  <keyframe>\n"
           f'    <key name="home"\n      qpos="{fmt(qpos)}"\n      ctrl="{fmt(ctrl)}"/>\n'
           "  </keyframe>\n")
    assert xml.rstrip().endswith("</mujoco>")
    xml = xml.rstrip()[: -len("</mujoco>")].rstrip("\n") + "\n" + key + "</mujoco>\n"
    SCENE.write_text(xml, encoding="utf-8")
    print("home 관절:", q.tolist())


if __name__ == "__main__":
    main()
