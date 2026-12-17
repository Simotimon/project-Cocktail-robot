# 칵테일 바 로봇팔 (MuJoCo 시뮬레이션)

작은 칵테일 바를 무인으로 운영하도록 칵테일 제조를 로봇팔이 맡아, 매번 같은 양으로 만들 수 있음을 MuJoCo 시뮬레이션으로 입증하는 팀프로젝트.

- 산출물 목록(문서 판 · 상태): [docs/register.md](docs/register.md)
- 개발 기록(요청문과 검토): [docs/dev_log.md](docs/dev_log.md)
- 기준 시뮬레이터: 팀 시뮬레이터 v9(`cocktail_demo.py`). 5일차부터 모든 숫자는 v9로 쟀다.

## 일차별 산출물

| 일차 | 스테이지 | 문서 | 코드 · 그림 | 커밋 |
|---|---|---|---|---|
| 1일차 | 01 Discovery | [문제 정의서 D01](docs/problem.md) | — | [a31901c](https://github.com/Simotimon/project-Cocktail-robot/commit/a31901c) |
| 2일차 | 01 Discovery | [팀 차터 D02](docs/charter.md) | — | [c95b375](https://github.com/Simotimon/project-Cocktail-robot/commit/c95b375) |
| 3일차 | 02 Requirements | [요구사항 명세 D03](docs/requirements.md) · [추적표 D04](docs/traceability.md) | `src/judge.py` · `tests/test_judge.py` | [f65cb1c](https://github.com/Simotimon/project-Cocktail-robot/commit/f65cb1c) |
| 4일차 | 03 Design | [장면 구성표 D07](docs/scene.md) · [시스템 구조 · 안전 개념 D06 · D08 초안](docs/architecture.md) | `scenes/menagerie/`(UR5e · 2F-85 에셋) | [f4c78e8](https://github.com/Simotimon/project-Cocktail-robot/commit/f4c78e8) |
| 5일차 | 03 Design | [기능 분해서](docs/functions.md) · [개념 설계서](docs/concept.md) · [개발 환경 명세](docs/env.md) | `scripts/compare_forms.py` · `tests/test_env.py` · `pyproject.toml` | [d621e6e](https://github.com/Simotimon/project-Cocktail-robot/commit/d621e6e) |
| 6일차 | 03 Design | [기구 설계서](docs/mechanism.md) | `models/` · `scenes/cocktail_bar.xml` · `tests/test_scene.py` · `scripts/check_reach_v9.py` · `check_reach.py` · `plot_reach.py` · `make_home_key.py` · `tests/test_mechanism.py` | [e9ff614](https://github.com/Simotimon/project-Cocktail-robot/commit/e9ff614) |
| 7일차 | 03 Design | [구동 · 전기 설계서](docs/drive.md) · [센서 설계서](docs/sensors.md) · [BOM](docs/bom.md) | `scripts/drive_v9.py` · `sensors_v9.py` | [0e2365f](https://github.com/Simotimon/project-Cocktail-robot/commit/0e2365f) |
| 8일차 | 03 Design | [동작 설계서](docs/behavior.md) · [위험성 평가서 D08](docs/risk.md) · [계획 · 위험 목록 D05](docs/plan.md) | `scripts/phase_times_v9.py` | [dfda423](https://github.com/Simotimon/project-Cocktail-robot/commit/dfda423) |
| 9일차 | 03 Design | [소프트웨어 구조서 D06](docs/software.md) · [시험 목록 v2 D04](docs/tests.md) · [상세 WBS · 개발 기준](docs/wbs.md) | `src/*.py`(빈 틀) · `tests/test_software.py` | [afddd6e](https://github.com/Simotimon/project-Cocktail-robot/commit/afddd6e) |
| 10일차\~ | 04 Development | 예정([상세 WBS](docs/wbs.md)) | | |

- 커밋은 일차마다 하나다. 그날 산출물의 지금 판이 들어 있다(뒤에 고친 내용 포함).
- 장면 파일(`scenes/cocktail_bar.xml`)은 6일차 로봇 모델 v2를 쓰므로 6일차 커밋에 넣었다.
- 처음 올린 순서대로의 기록(수정 커밋 포함)은 [backup/before-reorder](https://github.com/Simotimon/project-Cocktail-robot/commits/backup/before-reorder) 브랜치에 있다.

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
