# 시스템 · 소프트웨어 구조 — 칵테일 제조 로봇팔

03 Design ⑦⑨ · D06 갱신 · 작성 [조준혁](개발) · 검토 팀 전원 · 상태 검토 · v1.0 · 시뮬레이터 v9

> 4일차 [시스템 구조(D06 v0.4)](architecture.md)는 설계 전 초안이었다. 7일차 센서 · 모터, 8일차 [동작 설계](behavior.md) · [위험성 평가](risk.md)가 정해진 지금 다시 그렸다.
> 지금 v9는 한 파일(`cocktail_demo.py`, `Bar` 클래스)에 다 들어 있다. 이 표대로 `src/` 파일로 나누고, 표의 'v9에서' 칸은 10일차에 어느 코드를 옮길지 알려 준다.

---

## 흐름

태블릿 주문 → **주문** → 상태 기계 / 손목 카메라(320×240 RGB-D) → **인식** → 상태 기계 / 저울(0.1 g) → **저울 · 붓기 판단** → 상태 기계 →
**역기구학** → **이동** · **집게** · **셰이커** → 관절 명령 → (mj_step) → 관절 각 · 접촉 · 저울 · 영상 → 상태 기계.
**안전 감시**는 매 스텝(0.002 s), **기록**은 상태가 바뀔 때마다, **판정**은 서빙 뒤 한 번.

```mermaid
flowchart LR
    ORD["주문 · orders.py"] -->|"목표 ml, 종류"| FSM
    CAM["손목 카메라 320×240"] -->|"rgb, depth m"| PER["인식 · perception.py"]
    PER -->|"위치 m, 색 비율"| FSM["상태 기계 · fsm.py"]
    SC["저울 0.1 g"] -->|"g"| SCL["저울 · scale.py"]
    SCL -->|"ml"| POUR["붓기 판단 · pour.py"]
    POUR -->|"세움 · 넘침"| FSM
    FSM -->|"손끝 목표 m, rad"| IK["역기구학 · ik.py"]
    IK -->|"관절 7개 m, rad"| MOT["이동 · motion.py"]
    FSM -->|"잡기 · 놓기"| GRP["집게 · gripper.py"]
    FSM -->|"체결 · 흔들기"| SHK["셰이커 · shaker.py"]
    MOT -->|"관절 목표"| SIM["MuJoCo · sim.py<br/>mj_step · 장면 v9"]
    GRP -->|"집게 명령"| SIM
    SHK -->|"머신 명령"| SIM
    SIM -->|"관절 각 · 접촉 · 시각"| FSM
    SIM -->|"매 스텝 손끝 · 토크 · 시각"| SAF["안전 감시 · safety.py"]
    SAF -->|"정지"| FSM
    FSM -->|"상태 바뀜"| LOG["기록 · logger.py"]
    FSM -->|"서빙 뒤 부은 양 · 시간"| JDG["판정 · judge.py"]
    JDG -->|"성공 · 실패"| LOG

    classDef sim fill:#2b2f36,stroke:#2b2f36,color:#ffffff
    classDef safe fill:#ffe27a,stroke:#b38f00,color:#000000
    class SIM sim
    class SAF safe
```

칸 = 모듈(파일) · 노란 칸 = 매 스텝 도는 안전 감시 · 검은 칸 = 시뮬레이터. 화살표 글자는 아래 표의 입력 · 출력 칸과 같다(카메라 · 저울은 시뮬레이터가 주는 값을 따로 그렸다).

---

## 모듈과 파일

| 모듈 | 파일 · 함수 | 입력 → 출력 | 단위 | 근거 | v9에서 |
|---|---|---|---|---|---|
| 주문 | orders.py · recipe_targets(menu, custom) | 메뉴 이름, 맞춤 배율 {재료: 배율} → ({재료: 목표 ml}, "build" 또는 "shake") | ml | [requirements.md](requirements.md) 레시피, [functions.md](functions.md) F-01 | `RECIPES`, `RECIPE_KIND` |
| 시뮬레이터 연결 | sim.py · observe(model, data) | MuJoCo 상태 → Obs(관절 각, 손끝 위치, 접촉, 저울, 시각) | rad, m, g, s | [scene.md](scene.md) | `Bar.step`, `scan_contacts` |
| 시뮬레이터 연결 | sim.py · capture(model, data, renderer) | → (rgb 240×320×3, depth 240×320) | m | [sensors.md](sensors.md) | `Bar.capture` |
| 시뮬레이터 연결 | sim.py · apply(data, cmd) | Command(관절 목표, 집게, 머신) → 없음 | rad, m | [drive.md](drive.md) | `Bar.apply_control` |
| 인식 | perception.py · locate(rgb, depth, expected, colour) | 영상, 지도 위치, 기대 색 → (위치, 색 비율 0\~1) 또는 None(못 찾음 · 4.5 cm 넘음) | m | sensors.md(4.5 cm, 색 0.25) | `Bar.locate` |
| 저울 | scale.py · to_ml(grams, ingredient) | 무게, 재료 → 부피 | g → ml | sensors.md(밀도) | `DENSITY_G_PER_ML` |
| 붓기 판단 | pour.py · tail_ml(k, tilt) | 흐름 계수, 지금 기울기 → 세우는 동안 더 나올 양 | ml/(rad·s), rad → ml | sensors.md | `predicted_tail_ml` |
| 붓기 판단 | pour.py · should_stop(poured_ml, tail_ml, target_ml) | 받은 양, 더 나올 양, 목표 → True/False | ml | [behavior.md](behavior.md) 전이 7 | `pour_bottle` |
| 붓기 판단 | pour.py · overflow(poured_ml, target_ml) | 받은 양, 목표 → True(110% 넘음) | ml | behavior.md 전이 8, [risk.md](risk.md) H-06 | 없음(새로) |
| 역기구학 | ik.py · solve(target, reference) | 손끝 목표(x, y, z, yaw, pitch), 가까운 해 → 관절 7개(레일 + 6축) 또는 None | m, rad | [mechanism.md](mechanism.md)(손목2 +90°) | `Bar.solve` |
| 이동 | motion.py · move_to(q_now, q_goal, duration, max_speed) | 지금 관절, 목표 관절, 시간, 속도 한계 → 스텝마다 관절 목표 목록 | rad, s, rad/s | drive.md(병을 든 동안 170°/s = 2.97 rad/s) | `joint_move`(속도 한계 없음) |
| 집게 | gripper.py · grasp_ok(tcp, grip_point) | 손끝, 잡을 자리 → True(5 mm 안) | m | sensors.md, behavior.md 전이 6 | `Bar.grasp` |
| 집게 | gripper.py · holding(contacts, name) | 접촉 목록, 물체 이름 → True(양쪽 손가락이 닿음) | — | sensors.md | `held_set` |
| 셰이커 | shaker.py · seated(pos_err, ang_err) | 위치 오차, 각도 오차 → True(5 mm · 5° 안) | m, rad | behavior.md 전이 13\~15, risk.md H-07 | `Bar.seat` |
| 셰이커 | shaker.py · interlock_ok(guard_clearance, clamp_closed, curtain_ok) | 팔과 가드 거리, 클램프, 라이트 커튼 → True(흔들어도 됨) | m | risk.md H-02, behavior.md 전이 17 | `guard_clearance` |
| 상태 기계 | fsm.py · Fsm(targets, kind) | 목표 {재료: ml}, 종류 → 상태 기계(S0에서 시작) | ml | behavior.md | `Bar.reset` |
| 상태 기계 | fsm.py · Fsm.step(obs) | Obs → Command(명령과 상태 이름) | — | behavior.md 전이표 27줄 | `run_recipe` |
| 안전 | safety.py · predicted_stop_y(tcp_y, vy, stop_s) | 손끝 y, y 속도, 멈추는 시간 → 멈출 y | m, m/s, s → m | risk.md H-01 | `check_safety` |
| 안전 | safety.py · guest_ok(predicted_y) | 멈출 y → True(0.07 m 이상) | m | risk.md H-01 | `GUEST_STOP_M` |
| 안전 | safety.py · torque_ok(requested, limits) | 관절 토크, 한계 → True(모두 한계 아래) | N·m | drive.md | `check_safety` |
| 안전 | safety.py · state_timeout(state, elapsed) | 상태 이름, 지난 시간 → True(제한 넘음) | s | behavior.md 시간 제한, 전이 25 | 없음(새로) |
| 안전 | safety.py · Watchdog.ok(now, last_cmd, tracking_err, phase_s) | 시각, 마지막 명령 시각, 추종 오차, 한 단계 시간 → True(50 ms · 10 mm · 30 s 안) | s, m | risk.md H-08 | `check_safety` |
| 기록 | logger.py · log(event, path) | 사건 dict → `logs/events.jsonl` 한 줄 | — | requirements.md R-07, functions.md F-17 | 없음(새로) |
| 기록 | logger.py · write_result(row, path) | 결과 dict → `logs/results.csv` 한 줄 | — | requirements.md R-07 | `append_csv` |
| 판정 | judge.py · pour_ok(target_ml, poured_ml) | 목표, 부은 양 → True(±10% 안) | ml | requirements.md R-01 | 있음(3일차) |
| 판정 | judge.py · judge_episode(targets_ml, poured_ml, dropped, elapsed_s, kind) | 목표, 부은 양, 떨어뜨린 수, 서빙까지 시간, 종류 → True/False(빌드 150초 · 셰이크 240초) | ml, s | requirements.md R-01\~R-03(v0.4) | 있음(3일차, 9일차 CR-01로 kind 추가) |

함수 26개 · 파일 13개(`tests/test_software.py`가 표와 `src/`가 같은지 본다). 주고받는 형식(Obs, Command)은 `src/messages.py`에 있다.

### 주고받는 형식

| 형식 | 칸 | 단위 |
|---|---|---|
| Obs | `time` 시각 · `q` 관절 7개(레일 m + 6축 rad) · `tcp` 손끝 위치(x, y, z) · `contacts` 닿은 물체 쌍 목록 · `scale_g` {잔 · 셰이커: g} · `rgb`, `depth` 카메라(찍을 때만) · `stop` 안전 감시가 낸 정지 이유(없으면 None) | s, m, rad, g |
| Command | `state` 상태 이름(S0\~S11, SX) · `q_target` 관절 목표 7개 · `grip` 집게 0(열림)\~1(닫힘) · `machine` 셰이킹 머신 "idle" · "clamp" · "shake" · `capture` 이번 스텝에 찍을지 | rad, m |

---

## 누가 만드나

| 일 | 누가 | 언제 |
|---|---|---|
| 이름 · 입력 · 출력 · 단위(이 표) | 팀 | 9일차(오늘) |
| 빈 파일 틀(`src/*.py`, 함수 이름 · docstring, 내용은 `raise NotImplementedError`) | 에이전트 | 9일차(오늘) |
| 테스트(U · S) | QA가 먼저 | 10일차 |
| 함수 내용 | 에이전트 | 10일차 |
| 검토 | 개발 담당 | 10일차 |

## 규칙

- 모듈끼리는 이 표의 입력 · 출력만 주고받는다. 상태 기계만 다른 모듈을 부른다(인식 · 붓기 판단 · 역기구학 · 이동 · 집게 · 셰이커 · 기록). 다른 모듈끼리는 서로 부르지 않는다.
- 단위는 m, rad, s, g, ml, N·m. 함수 이름에 단위를 붙이지 않고 docstring에 쓴다. 예외: 이미 있는 `judge.py`와 ml 값(`_ml`)은 그대로 둔다.
- 각도는 코드 안에서 rad. 문서와 로그에만 °를 쓴다(170°/s = 2.97 rad/s).
- 제어 주기는 MuJoCo 스텝 0.002 s. 안전 감시는 매 스텝, 상태 기계도 매 스텝 부른다.
- 장면 · 모델은 v9의 `cocktail_robot.xml` 하나. 10일차 전에 저장소 `sim/`에 넣는다([계획](plan.md) P-03).
- 숫자 기준은 지금 v9 값이다. CR-01은 승인되어 `judge.py`에 반영했다. 남은 변경 요청(CR-02 \~ CR-04)이 정해지면 `orders.py` · `judge.py`만 바뀐다.
