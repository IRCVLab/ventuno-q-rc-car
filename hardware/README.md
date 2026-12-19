# RC카 최신 설계와 출력 파일

[최신 설계·출력 ZIP](https://github.com/IRCVLab/ventuno-q-rc-car/releases/latest/download/RC-design-current.zip) · [차량 제원](vehicle-spec.md) · [한 대 기준 부품표](bom.csv) · [실사 회로도](single-battery-wiring.png)

## 조립 파일

**[드라이버 기둥과 서보 받침 전후](cover/RC-Light.png) · [DC 누름 고리와 조립 순서](cover/RC-Harness-compare.png) · [전선 장착 위치](cover/RC-Harness.png) · [조립부 3D](steering/camera-mount-sections.png)**

- 바닥에 장공 3곳과 모서리를 둥글린 삼각형 2곳을 냈다. 배터리 아래 대각 지지대는 최소 6.07 mm다. MDD3A 기둥은 바닥부터 장착면까지 앞 Ø6.40 mm, 뒤 Ø7.50 mm다. 앞은 모터를 피하는 경사 연결부에 스냅을 두고 뒤는 카메라 받침을 겸한다.
- MG996R 좌우 받침 윗면 폭을 9.95 mm에서 7.25 mm로 줄였다. 나사 구멍 Ø2.10 mm 네 곳과 Ø5 mm 부싱 자리, 폭 12.6 mm의 전선 통로는 그대로다. 전선 통로 옆 2.65 mm 벽은 밑동만 5.20 mm로 넓혔다.
- [MG996R의 6 V 정지 토크 11 kgf·cm](https://towerpro.com.tw/product/mg996R/)를 가정해 조향 ±42°를 0.2° 간격으로 비교했다. 볼트군 하중에 대해 외벽 1.68 mm와 내부 10%를 유효 단면으로 둔 근사 계산에서 좌우 받침 중 최대 등가응력은 44.1 → 21.6 MPa였다. 실물 허용응력이나 안전율은 알 수 없다. 체결부 뽑힘, 적층 방향, 발열, 충격에 따른 파손은 별도 확인이 필요하다.
- 전후 카메라 벽은 모두 1.33 mm다. 후방 M2 너트 두 개를 간격 4.24 mm의 옆벽 사이로 넣어 얇은 벽까지 밀착시킨 후 M2×6 나사를 조인다. 후방 모듈 위치는 유지했다.
- 섀시 일반부는 벽 4줄, 자이로이드 10%, 위아래 각 3층이다. 배터리 스프링, 모터, 조향, 서보, 인서트, 후방 카메라와 후륜 고리의 보강 영역 14곳에는 벽 5줄과 채움 35%를 지정했다. 이 설정은 편집용 3MF에 들어 있다. 실물 휨·충격과 너트 끼움은 미확인이다.
- 메인보드 M3 열압입 홀 4곳은 모두 Ø4.30 mm다. 앞은 깊이 5.30 mm와 하부 Ø3.45 mm 통과홀, 뒤는 깊이 7.20 mm를 유지한다.
- [푸시로드 홈](cover/RC-Pushrod-Mirror.png)은 아래쪽 양끝에서 같은 거리까지 파여 있다. 깊이는 2.75 mm, 중앙 두께는 2.25 mm다. 평평한 면을 위로 둔다. 양끝 Ø6.76 mm 중 아무 쪽이나 혼과 타이로드의 Ø6.50 mm 핀에 누른다. 핀 Ø7.00 mm를 쓰던 차량은 타이로드도 함께 교체한다. Ø6.50 mm 타이로드는 그대로 쓴다. 기존 혼은 그대로 쓴다.
- 왼쪽에서 차량 앞쪽부터 LAN, USB-A 두 개, HDMI, USB-C, DC 순서다. 왼쪽 인코더 4선을 HDMI와 USB-A 사이로 올리고 DC는 뒤쪽 별도 창을 이용한다. 플러그 몸체는 LAN 19×19, USB-A 각각 17×8.15, 세로 HDMI 13×22, USB-C 14×9, DC 13×13 mm로 직선 진입을 검사했다. 실제 몰딩 크기와 손가락 접근은 확인 전이다.

ZIP 전체를 풀고 [현재 CATProduct](catia/RC_MG996R_v1_PressDC.CATProduct)를 연다. 조립품이 참조하는 CATPart 80개가 두 하위 폴더에 있다. 원본 조립 구속 중 참조 끊김 21개가 남아 있다.

[전체 조립 STEP](RC_MG996R_v1_PressDC.stp) · [3D 모델 GLB](RC_MG996R_v1_PressDC.glb) · [전체 조립 웹 뷰어](https://noritools.com/embedded-ai-ta)

## 출력 파일

[차체 하부 변경 전후 3D](cover/RC-Wheel-Relief.png) · 앞바퀴 뒤의 계단을 반경 27.6 mm 곡선으로 깎았다. 곡선 중앙(Y 57.92 mm)에서 좌우 각각 9.90 mm를 제거했다. 킹핀 받침과 42° 스토퍼 위치는 유지했다.

섀시에 측면 고리 4곳, 후륜 메인보드 지지대 고리 2곳, 배터리 앞 중앙 고리 1곳과 왼쪽 J5 전용 고리 1곳을 함께 출력한다. 모두 아래쪽 원호의 내경은 9.0 mm이고 폭은 3.2 mm다. **배터리 중앙과 J5 쪽 두 곳**은 Ø2.4 mm 전원선을 위에서 눌러 끼우는 구조다. 진입부 폭은 4.77 mm, 목은 2.10 mm이고 둥근 턱의 반경은 1.35 mm다. 선 한 가닥이 가운데를 지날 때 두 팔은 설계상 각각 0.15 mm씩 벌어진다. 측면과 후륜 여섯 곳은 입구 폭 4.0 mm와 목 1.5 mm를 유지한다. 배선용 추가 출력물과 접착테이프, 케이블타이는 필요 없다. 신규 한 대는 **본체와 조향 5개 한 판**을 선택한다. 섀시, 좌우 너클, 타이로드, 푸시로드, 서보 혼이 들어 있다. MANTA 커버와 PETG 범퍼는 별도다. 부품 교체 시에는 아래의 개별 판을 사용한다.

| 플레이트 | P1S | P2S |
| --- | --- | --- |
| **본체와 조향 5개 한 판** | [편집용 3MF](print/3MF/P1S/RC_IMX219_Complete_P1S_44C.3mf) · [슬라이스 3MF](print/GCODE/P1S/RC_IMX219_Complete_P1S_44C.gcode.3mf) · 9시간 41분 · 218.26 g | [편집용 3MF](print/3MF/P2S/RC_IMX219_Complete_P2S_44C.3mf) · [슬라이스 3MF](print/GCODE/P2S/RC_IMX219_Complete_P2S_44C.gcode.3mf) · 9시간 34분 · 218.17 g |
| 본체 1개 | [편집용 3MF](print/3MF/P1S/RC_IMX219_Chassis_P1S_44C.3mf) · [슬라이스 3MF](print/GCODE/P1S/RC_IMX219_Chassis_P1S_44C.gcode.3mf) | [편집용 3MF](print/3MF/P2S/RC_IMX219_Chassis_P2S_44C.3mf) · [슬라이스 3MF](print/GCODE/P2S/RC_IMX219_Chassis_P2S_44C.gcode.3mf) |
| 조향 5개 | [편집용 3MF](print/3MF/P1S/RC_IMX219_Steering_P1S_44C.3mf) · [슬라이스 3MF](print/GCODE/P1S/RC_IMX219_Steering_P1S_44C.gcode.3mf) | [편집용 3MF](print/3MF/P2S/RC_IMX219_Steering_P2S_44C.3mf) · [슬라이스 3MF](print/GCODE/P2S/RC_IMX219_Steering_P2S_44C.gcode.3mf) |
| 좌우 너클 교체용 | [편집용 3MF](print/3MF/P1S/RC_IMX219_Knuckles_P1S_44C.3mf) · [슬라이스 3MF](print/GCODE/P1S/RC_IMX219_Knuckles_P1S_44C.gcode.3mf) | [편집용 3MF](print/3MF/P2S/RC_IMX219_Knuckles_P2S_44C.3mf) · [슬라이스 3MF](print/GCODE/P2S/RC_IMX219_Knuckles_P2S_44C.gcode.3mf) |

출력 검수 조건은 Generic PLA, Ø0.4 mm 노즐, 0.20 mm 레이어, Textured PEI, 베드 44℃, 자동 트리 서포트다. 다른 재료나 장비에서는 편집용 3MF로 다시 슬라이스한다.

[차체 STEP](print/STEP/Chassis_MG996R_v1_PressDC.stp) · [차체 STL](print/STL/Chassis_MG996R_v1_PressDC.stl) · [나머지 STEP](print/STEP/) · [나머지 STL](print/STL/)

## 변경 부위와 조립

- 조향 스토퍼는 좌우 안쪽 앞바퀴 **±42°**에서 접촉한다. [조향각·PWM 보정](steering/README.md) · [스토퍼 단면](steering/steering-stop-sections.png) · [서보 혼→바퀴각 CSV](steering/wheel-angles.csv) · [변경 전후 3D](https://github.com/IRCVLab/ventuno-q-rc-car/releases/latest/download/RC-3D-compare.html)
- 전방 카메라는 SMG IMX219 160° 8MP 두 대다. PCB 25×24 mm, 홀 피치 21×13.5 mm, 차체 홀 Ø2.4 mm를 적용했다. 볼트 자리까지 벽 1.33 mm를 적용했다. 평행면 3.90 mm 너트에 맞춘 간격 4.12 mm의 옆벽만 8쌍 둔다. 뒤에서 너트를 밀어 넣고 앞에서 조인다. [카메라와 조립 변경 전후 3D](steering/camera-mount-sections.png)
- 후방은 IMX577 B0488과 M2×6 나사 두 개를 사용한다. 전방 FFC 두 개는 300 mm 배치 기준이며 접점 방향과 핀맵은 실물 확인이 필요하다.
- ElectroCookie 푸시인 쉴드와 CH254의 실차 결선은 [회로도](single-battery-wiring.png)를 따른다.
- [FDM 설계 원칙](design/fdm-principles.md) · [검수 절차](design/fdm-validation.md)

## MANTA 커버와 배선 정리

[앞뒤 범퍼 전후 3D](cover/RC_MANTA_Front.png) · [조립 GLB](cover/RC_MG996R_v1_K151_Manta_PressDC.glb) · [커버 조립 CATProduct](catia/RC_MG996R_v1_K151_Manta_PressDC.CATProduct) · [커버 조립 STEP](RC_MG996R_v1_K151_Manta_PressDC.stp)

[선별 3D 경로](https://noritools.com/embedded-ai-ta/harness) · [단자와 중심선 길이](RC-wiring.csv) · [DC 전원선 누름 고리 전후](cover/RC-Harness-compare.png) · [오프라인 3D](https://github.com/IRCVLab/ventuno-q-rc-car/releases/latest/download/RC-Harness.html)

MANTA는 윗면을 V자로 열고 양쪽 날개와 옆면 핀을 한 번에 출력하는 커버다. 최고점 132.2 mm, 앞 중앙 124.4 mm, 하단 27 mm는 지면 기준이다. 상부 개구부로 케이블과 보드가 노출된다. FLOW 앞뒤 범퍼는 하단 윙 높이를 40.2 mm로 맞췄다. 뒤범퍼는 폭 164 mm로 커버의 지붕 경사와 양쪽 옆면을 잇고, 중앙 창으로 후방 카메라 시야를 확보한다. 뒤범퍼 하단은 렌즈보다 7.7 mm 뒤로 돌출한다.

스냅 체결과 왼쪽 단자 개방에는 현행 섀시, 커버, 왼쪽 앞범퍼를 함께 사용한다. 기존 오른쪽 앞범퍼와 뒤범퍼는 재사용할 수 있다. 뒤만 교체할 때는 **뒤 범퍼 1개**, 앞까지 이음새를 맞출 때는 **앞뒤 범퍼 3개 한 판**을 선택한다. 앞 중앙 상단과 뒤 외곽의 설계 간격은 0.55 mm, 앞 옆면 상부는 0.75 mm, 하단 착좌부 옆은 0.20 mm, 앞 좌우 분할선은 0.8 mm다. 기존 M3×22 볼트와 너트를 재사용한다. 앞 범퍼와 타이어의 최소 CAD 간격은 42° 조향 범위에서 7.2 mm다.

전방 IMX219 렌즈 두 개가 헤드램프 자리에 온다. 렌즈 중심은 X ±52 mm, Y 146.9 mm, Z 100.5 mm다. 보호턱은 렌즈 앞면보다 중앙에서 4.4 mm, 렌즈 바로 아래에서 3.0 mm 앞에 있다. 넓은 수직 평면에는 보호턱이 먼저 닿는다. 돌출물이나 비스듬한 충돌에는 렌즈가 노출될 수 있다. 대각 160° 등거리 모델에서 시야 간섭은 없고, 실제 화각과 충격 강도는 실물 확인이 필요하다. 이 외장은 렌즈 간격 104 mm인 섀시와 조립한다. 직진 시 펜더 바로 아래 간격은 앞 4.6 mm, 뒤 4.5 mm다. 조향 중 앞 타이어와 커버 사이 최소 거리는 CAD 기준 3.18 mm다.

| 플레이트 | P1S | P2S |
| --- | --- | --- |
| 커버 1개 · PLA | [편집용](print/3MF/P1S/RC_K151_Cover_P1S.3mf) · [슬라이스](print/GCODE/P1S/RC_K151_Cover_P1S.gcode.3mf) | [편집용](print/3MF/P2S/RC_K151_Cover_P2S.3mf) · [슬라이스](print/GCODE/P2S/RC_K151_Cover_P2S.gcode.3mf) |
| 뒤 범퍼 1개 · PETG HF | [편집용](print/3MF/P1S/RC_Manta_Rear_P1S.3mf) · [슬라이스](print/GCODE/P1S/RC_Manta_Rear_P1S.gcode.3mf) | [편집용](print/3MF/P2S/RC_Manta_Rear_P2S.3mf) · [슬라이스](print/GCODE/P2S/RC_Manta_Rear_P2S.gcode.3mf) |
| 앞 범퍼만 좌우 2개 · PETG HF | [편집용](print/3MF/P1S/RC_Manta_FrontPair_P1S.3mf) · [슬라이스](print/GCODE/P1S/RC_Manta_FrontPair_P1S.gcode.3mf) | [편집용](print/3MF/P2S/RC_Manta_FrontPair_P2S.3mf) · [슬라이스](print/GCODE/P2S/RC_Manta_FrontPair_P2S.gcode.3mf) |
| 앞 범퍼 좌우와 뒤 범퍼 · PETG HF | [편집용](print/3MF/P1S/RC_K151_Bumpers_P1S.3mf) · [슬라이스](print/GCODE/P1S/RC_K151_Bumpers_P1S.gcode.3mf) | [편집용](print/3MF/P2S/RC_K151_Bumpers_P2S.3mf) · [슬라이스](print/GCODE/P2S/RC_K151_Bumpers_P2S.gcode.3mf) |

**외장 한 대분은 커버와 앞뒤 범퍼 3개 한 판, 총 두 판으로 출력한다.** 아래 수치는 자동 트리 서포트와 브림을 포함한 Bambu Studio 예상량이다. 뒤범퍼 단독판과 앞범퍼 한 쌍은 교체용이다. 출력 시작 전 퍼지나 별도 보정에 쓰는 양은 달라질 수 있다.

| 프린터 | 커버 1개 · PLA | 앞뒤 범퍼 3개 · PETG HF | 두 판 합계 |
| --- | --- | --- | --- |
| P1S | 169.31 g · 9시간 12분 | 108.85 g · 6시간 27분 | **278.16 g** |
| P2S | 169.22 g · 8시간 48분 | 108.74 g · 6시간 17분 | **277.96 g** |

0.4 mm 노즐과 0.20 mm 레이어, 텍스처 PEI 기준이다. 커버는 44 °C, 범퍼는 65 °C로 출력한다. 일반부는 벽 2줄과 8% 격자 채움, 위아래 각 3층을 쓴다. 커버의 체결부 네 곳, 범퍼 연결부 네 곳과 후방 카메라 가로대에는 벽 4줄과 25% 채움을 적용했다. 편집용 3MF에서 보강용 설정 영역과 저장된 방향을 유지한다. STL만 불러오면 이 설정은 적용되지 않는다. 왼쪽 앞범퍼는 LAN 단자 쪽 걸쇠 끝을 줄여 M3 볼트가 고정한다. 실물 충격 강도와 반복 수명은 확인 전이다.

교체용 뒤범퍼 단독은 P1S 55.93 g, P2S 55.83 g이다. 앞범퍼 한 쌍은 P1S 53.01 g, P2S 52.91 g이다.

저장된 방향으로 출력하고 하단 윙과 걸쇠 아래 서포트를 떼어낸다. 관통 덕트, 후방 카메라 창, Ø3.4 mm 구멍과 걸쇠 사이에 남은 지지재를 제거한다.

1. 배터리를 분리한다. 서보선 세 가닥은 서보 고정 전에 하부 통로에서 오른쪽 출구로 올린다. 메인보드를 얹기 전에 배선한다. Ø1.05 mm 인코더선과 Ø1.25 mm 제어선은 4.0 mm 곡면 입구를 따라 한 가닥씩 넣는다. 선 한 가닥은 목보다 가늘어 개별 고리에서 빠질 수 있다. 측면과 후륜의 엇갈린 고리에 차례로 끼운다. 측면과 후륜의 1.5 mm 목에 굵은 선을 밀어 넣지 않는다.
2. 양쪽 인코더선은 후륜 지지대 → 측면 뒤 → 측면 앞 고리의 아래쪽으로 보낸다. 오른쪽 위에는 드라이버 제어선 5가닥을 넣는다. 왼쪽 J8 전원선은 VB±에 연결할 자유단을 측면 뒤 → 후륜 지지대 순으로 고리 안에 통과시킨 후 연결한다. 후륜 지지대 고리는 왼쪽 6가닥, 오른쪽 9가닥을 잡는다. 모터 출력선은 뒤쪽 단자로 직결한다.
3. **XT60 → J5 전원선은 양끝에 단자가 달린 채로 끼운다.** 전원이 분리된 상태에서 메인보드를 얹기 전에 작업한다. 검정선 중간을 고리 축과 나란히 놓고 배터리 앞 중앙 고리 위에서 누른다. 왼쪽의 높은 J5 전용 고리에도 같은 방법으로 넣는다. 검정선을 바닥에 안착시킨 뒤 빨강선을 한 가닥씩 같은 순서로 넣는다. 두 턱이 원위치로 돌아왔는지 확인한다. 차량을 들어 올리고 오른쪽 배터리 탭 끝을 아래로 눌러 팩을 오른쪽에서 밀어 넣는다. 탭을 놓아 팩을 고정한다. 두 고리 사이와 J5 쪽에 전선이 처지지 않게 길이를 맞춘다. 분리할 때는 배터리 탭을 누른다. 전선은 인코더 Ø1.05 mm, 제어 Ø1.25 mm, 서보 Ø1.35 mm, 전원 Ø2.4 mm를 가정했다. 실물 외경과 고정력은 미확인이다. CSV는 여유분을 제외한 중심선 길이다. 남는 선은 조향부와 타이어에서 멀리 둔다.
4. 앞 카메라 리본은 상부 슬롯을 따라 넘기고 뒤 범퍼를 커버에 먼저 고정한다. 앞뒤 받침에 1.5 mm 패드를 붙인다. 앞 범퍼는 분리한 채 커버와 뒤 범퍼를 함께 위에서 내린다. 양쪽을 고르게 눌러 스냅 4곳이 모두 걸렸는지 확인한다. 두 앞 범퍼를 렌즈에 맞춰 전방에서 수평으로 각각 밀어 넣는다. 왼쪽은 짧은 가이드와 M3 볼트로 고정한다. 오른쪽 걸쇠의 공칭 물림은 0.9 mm다.
5. 범퍼 네 곳에 M3×22와 풀림 방지 너트를 사용한다. 앞은 너트를 위에 놓고 아래에서 볼트를 넣는다. 앞바퀴를 달기 전에 체결하는 것이 편하다. 바퀴가 있으면 체결할 쪽 안쪽 바퀴를 약 30° 꺾어 볼트 길을 확보한다. 위쪽 너트를 잡을 때는 폭 13 mm, 두께 3.2 mm 이하의 얇은 공구를 뒤쪽에서 넣는다. 오른쪽 배선을 피해 중심보다 바깥쪽으로 약 2.5 mm 떨어져 진입한 뒤 너트 쪽으로 옮긴다. 분해할 때는 외부 케이블과 앞 잠금 볼트를 풀고 오른쪽 걸쇠를 누른다. 양쪽 앞범퍼를 앞으로 뺀 뒤 케이스 양옆을 잡고 조금씩 들어 올려 스냅을 푼다.

범퍼 포함 외장의 길이와 폭은 277.1×186.0 mm다. 외장 하단은 지면에서 27 mm, 최고점은 132.2 mm다. 기존 800 mm 타일에서 진입 중심 오프셋 235.0 mm, 조향 전이 75 mm의 90° 궤적을 계산했을 때 외장 포함 최소 CAD 차선 여유는 11.75 mm였다. 커버 무게를 포함한 실제 가속·제동, 걸쇠의 충격 및 반복 수명, 실차 배선의 여유는 실물 검증 대상이다.
