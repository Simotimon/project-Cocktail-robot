# 개발 기록(dev_log)

에이전트에게 준 요청문과 받은 결과, 사람이 검토한 내용을 남긴다.

---

## 6일차 · 기구 설계

### 요청 1 · 모델 파일

```
docs/mechanism.md 의 관절 표와 치수 표대로 MuJoCo 모델 파일 models/rail_ur5e_v1.xml 을 만들어 줘.
레일(직선 관절) 위에 scenes/menagerie 의 UR5e 와 2F-85 를 붙이고, 표에 없는 관절이나 치수는 넣지 마.
손끝은 2F-85 의 pinch 사이트를 쓴다. 장면 scenes/cocktail_bar.xml 은 이 파일을 붙여 쓰게 바꿔 줘.
```

받은 것: `models/rail_ur5e_v1.xml`, `models/rail_ur5e_v2.xml`, 장면 연결, `scripts/make_home_key.py`(home 자세 다시 만들기)

| 검토 | 결과 |
|---|---|
| 치수 | xml을 열어 대조. 레일 반길이 1.0 → 1.1(2.2 m), 이동 ±0.8 → ±0.9, 설치 (0, 0.15, 0.9). `tests/test_mechanism.py` 가 같은 값을 확인 |
| 모양 | 뷰어와 렌더 그림(`docs/images/mechanism_v2.png`)으로 확인 |
| 문제 → 다시 요청 | 장면을 `<include>` 로 붙였더니 `scenes/cocktail_bar.xml` 처럼 상대 경로로 열 때 메시 경로가 깨졌다 → `<attach>` + 이름 앞 `robot_` 으로 바꿈(빈 이름 앞말은 MuJoCo 경고가 남) |

### 요청 2 · 닿는지 계산

```
models/rail_ur5e_v1.xml 로 mechanism.md 목표 표의 좌표마다 역기구학을 풀어,
닿지 못하면 모자란 거리를 mm 로 출력하는 scripts/check_reach.py 를 만들어 줘.
부딪힘, 팔 뻗음, 레일 소프트 한계, 팔과 주변 물체 사이 틈도 같이 보고, 그림도 png 로 저장해 줘.
```

받은 것: `scripts/check_reach.py`, `scripts/plot_reach.py`, `docs/images/reach_v1_v2.png`

| 검토 | 결과 |
|---|---|
| 계산 | 목표 28곳 + 검산 1곳 = 출력 29줄. 일부러 먼 점(0, 1.6, 1.0)은 2005 mm 모자람이 나온다 |
| 판정이 흔들림 | 처음엔 시작 자세 48개로 '자세 여유'만 봤더니 같은 배치에서도 8\~15%로 흔들려 판단이 안 됐다 → 시작 자세 96개, '틈(mm)' 지표를 더함 |
| 원인 찾기 | 틈 0 mm인 곳을 열어 보니 집게 손가락이 옆 잔에 2 mm 파고들었다. 셰이커 통은 실패 자세 대부분이 팔꿈치를 아래로 꺾다 작업대 · 레일에 부딪힘 |
| 고친 뒤 새 문제 | 뚜껑을 x 0.33으로 옮겼더니 픽업 칸 2 길을 막음(부딪힘) → x 0.97(머신 오른쪽)로 다시 옮김 |
| 결과 | v1 여유까지 21곳 → v2 27곳. 남은 1곳(셰이커 통 잡기)은 8일차 동작 설계로 넘김 |
