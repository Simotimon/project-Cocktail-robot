# 칵테일 바 로봇팔 (MuJoCo 시뮬레이션)

작은 칵테일 바를 무인으로 운영하도록 칵테일 제조를 로봇팔이 맡아, 매번 같은 양으로 만들 수 있음을 MuJoCo 시뮬레이션으로 입증하는 팀프로젝트.

- 팀 차터: [docs/charter.md](docs/charter.md)
- 산출물 목록: [docs/register.md](docs/register.md)
- 문제 정의서: [docs/problem.md](docs/problem.md)
- 요구사항 명세: [docs/requirements.md](docs/requirements.md)
- 장면 구성표: [docs/scene.md](docs/scene.md)
- 시스템 구조·안전 개념: [docs/architecture.md](docs/architecture.md)
- 기능 분해서: [docs/functions.md](docs/functions.md)
- 개념 설계서: [docs/concept.md](docs/concept.md)
- 기구 설계서: [docs/mechanism.md](docs/mechanism.md)
- 개발 환경 명세: [docs/env.md](docs/env.md)
- 구동·전기 설계서: [docs/drive.md](docs/drive.md)
- 센서 설계서: [docs/sensors.md](docs/sensors.md)
- BOM 부품 목록: [docs/bom.md](docs/bom.md)
- 동작 설계서(상태 기계): [docs/behavior.md](docs/behavior.md)
- 위험성 평가서: [docs/risk.md](docs/risk.md)
- 계획 · 위험 목록: [docs/plan.md](docs/plan.md)
- 시스템 · 소프트웨어 구조: [docs/software.md](docs/software.md)
- 시험 목록 v2: [docs/tests.md](docs/tests.md)
- 상세 WBS · 개발 기준: [docs/wbs.md](docs/wbs.md)

## 폴더

| 폴더 | 들어갈 것 |
|---|---|
| scenes/ | MuJoCo 장면 XML |
| models/ | 로봇 기구 모델(레일 + UR5e + 2F-85) v1 · v2 |
| scripts/ | v9 계산(`--sim <v9 폴더>`): 닿는지 `check_reach_v9.py`, 토크 `drive_v9.py`, 카메라 `sensors_v9.py`, 상태별 시간 `phase_times_v9.py` · 형태 후보 비교, home 자세 만들기 |
| src/ | 로봇 프로그램(9일차: 모듈 표대로 빈 틀, 10일차에 내용) |
| tests/ | 테스트 |
| docs/ | 산출물 문서 |
| logs/ | 실행 기록 |

## 환경

MuJoCo 3.17.0, numpy 2.5.4, matplotlib 3.11.2, scipy 1.18.1, 파이썬 3.12 이상([개발 환경 명세](docs/env.md)).

```
git clone https://github.com/Simotimon/project-Cocktail-robot.git
uv sync
uv run pytest -q
uv run python -m mujoco.viewer --mjcf=scenes/cocktail_bar.xml   # 맥은 mjpython
```
