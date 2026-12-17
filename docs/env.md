# 개발 환경 명세 (세 팀 공통)

03 Design · 과정에서 정한 환경 · 모든 설계 · 개발은 이 환경을 기준으로 한다

| 항목 | 내용 |
|---|---|
| 운영 체제 | Windows (강의실 PC) |
| 파이썬 환경 | uv, 강의 예제(vol3)와 같은 pyproject |
| 시뮬레이터 | MuJoCo 3.17.0 (ROS 는 쓰지 않는다) |
| 주요 라이브러리 | numpy 2.5.4, matplotlib 3.11.2, scipy 1.18.1 |
| 모델 파일 | MJCF (MuJoCo 3.17 문법) |
| 코드 작성 | [과정에서 정한 AI 코딩 에이전트] |
| 저장소 | GitHub, 팀마다 하나 |

## 왜 설계 초기에 적어 두나

모델 파일 문법, 함수의 입력 · 출력 형식, 테스트 실행 방법이 모두 이 환경을 따른다. 에이전트에게 일을 맡길 때도 이 표를 함께 준다.

---

## 우리 저장소에서 맞춘 것

| 항목 | 우리 저장소 |
|---|---|
| 버전 고정 | `pyproject.toml`에 `mujoco==3.17.0`, `numpy==2.5.4`, `matplotlib==3.11.2`, `scipy==1.18.1`. 테스트 도구 pytest는 dev 그룹 |
| 파이썬 | 3.12 이상. numpy 2.5.4와 scipy 1.18.1이 3.12 이상을 요구한다(Windows용 설치 파일은 3.12 · 3.13 · 3.14 · 3.15) |
| 잠금 파일 | `uv.lock`을 저장소에 같이 올린다. `uv sync` 하면 팀원 모두 같은 버전이 깔린다 |
| 모델 파일 | `scenes/`, `models/`의 MJCF. MuJoCo 3.17.0에서 장면을 상대 경로로 열고 테스트를 돌려 확인했다 |
| 시뮬레이터 v9 | 같은 환경에서 `cocktail_demo.py --check-layout`과 하이볼 · 다이키리 한 잔씩이 돈다(둘 다 판정 통과) |
| 버전 확인 | `tests/test_env.py`가 이 문서의 버전 숫자, `pyproject.toml`, 실제 깔린 버전이 같은지 본다 |
| 바뀐 점 | 6일차까지는 `mujoco>=3.2`만 적어서 실제로는 4.0.1에서 돌렸다. 5일차에 이 표대로 고정했다 |

vol3 예제 pyproject를 받으면 이 표에 없는 칸(파이썬 버전 등)도 그것과 맞춘다.

## 실행

```
uv sync                                                   # 고정된 버전으로 설치
uv run pytest -q                                          # 테스트(버전 확인 포함)
uv run python -m mujoco.viewer --mjcf=scenes/cocktail_bar.xml   # 장면 보기(맥은 mjpython)
```
