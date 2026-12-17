# 산출물 목록 (register.md)

문서마다 맨 위에 머리말을 붙인다. 예: `D02 · 팀 차터 · 작성 [이름](PM) · 검토 팀 전원 · 상태 검토 · v1.0`

| ID | 산출물 | 실무 명칭 | 스테이지 | 작성 | 검토 | 상태 | 버전 | 파일 |
|---|---|---|---|---|---|---|---|---|
| D01 | 문제 정의서 | Problem Statement | 01 | 개인 → PM | 팀 전원 | 검토 | v2.2 | docs/problem.md |
| D02 | 팀 차터 | Project Charter | 01 | PM | 팀 전원 | 검토 | v1.1 | docs/charter.md |
| D03 | 요구사항 명세 | PRD / SRS | 02 | PM | QA | 검토 | v0.4 | docs/requirements.md (9일차 CR-01: 주문 1잔, 빌드 150초 · 셰이크 240초) |
| D04 | 요구사항 추적표 · 시험 목록 | Traceability Matrix / Test List | 02 | QA | 개발 | 검토 | v0.4 | docs/tests.md (v0.3은 docs/traceability.md) |
| D05 | 계획·WBS·위험 목록 | Project Plan / Risk Register | 02 | PM | 팀 전원 | 검토 | v1.0 | docs/plan.md(v0.2), docs/wbs.md(상세 WBS · 개발 기준) |
| D06 | 시스템 · 소프트웨어 구조 | System / Software Architecture | 03 | 개발 | 팀 전원 | 검토 | v1.0 | docs/software.md, src/*.py(빈 틀), tests/test_software.py (v0.4 초안은 docs/architecture.md) |
| D07 | 장면 구성표 | BOM 대응 | 03 | 시뮬레이션 | PM | 초안 | v0.6 | docs/scene.md, scenes/cocktail_bar.xml |
| D08 | 안전 개념 · 위험성 평가 | Safety Concept / Risk Assessment | 03 | QA | 팀 전원 | 작성 | v0.5 | docs/risk.md (v0.4 초안은 docs/architecture.md) |
| — | 기능 분해서 | Functional Decomposition | 03 | PM | QA | 작성 | v0.2 | docs/functions.md, docs/images/action_functions.png |
| — | 개념 설계서 | Concept Design | 03 | PM | 팀 전원 | 작성 | v0.2 | docs/concept.md, scripts/compare_forms.py |
| — | 기구 설계서 | Mechanical Design | 03 | 시뮬레이션 | 개발 · QA | 작성 | v0.3 | docs/mechanism.md, scripts/check_reach_v9.py, 시뮬레이터 v9 |
| — | 구동 · 전기 설계서 | Drive and Electrical Design | 03 | 개발 | 시뮬레이션 · QA | 작성 | v0.1 | docs/drive.md, scripts/drive_v9.py |
| — | 센서 설계서 | Sensor Design | 03 | 시뮬레이션 | 개발 · QA | 작성 | v0.1 | docs/sensors.md, scripts/sensors_v9.py |
| — | BOM 부품 목록 | Bill of Materials | 03 | PM | 팀 전원 | 작성 | v0.1 | docs/bom.md |
| — | 동작 설계서 | Behavior Design / State Machine | 03 | 개발 | 시뮬레이션 · QA | 작성 | v0.1 | docs/behavior.md, scripts/phase_times_v9.py |
| — | 개발 환경 명세 | Development Environment | 03 | 과정 공통 | 개발 | 승인 | — | docs/env.md, pyproject.toml, uv.lock |

상태: 작성 → 검토 → 승인. 팀 검토가 끝나면 상태를 '승인'으로 바꾼다.
**초안**은 근거가 다 갖춰지지 않아 고칠 것이 예정된 문서다. 4일차에 기구 · 시스템 구조 설계(③\~⑦)보다 먼저 만든 D06 · D07 · D08이 초안이었다. D08은 8일차, D06은 9일차에 갱신했다.
**개발 기준:** 9일차에 지금 판들을 개발 기준으로 묶었다([wbs.md](wbs.md)). 바꾸려면 변경 요청 → 영향 보기 → 팀 결정 → 판 번호를 올리고 여기에 기록한다.
개발 환경 명세는 과정에서 준 표를 그대로 옮겨서 '승인'으로 둔다.

| 초안 | 다음에 고칠 때 |
|---|---|
| D07 장면 구성표 | 6일차 기구(v9 반영 v0.5) · 7일차 구동 · 센서(v0.6) |
| D08 안전 개념 | 8일차 위험성 평가(끝, docs/risk.md) |
| D06 시스템 구조 | 9일차 시스템 · 소프트웨어 구조(끝, docs/software.md) |
