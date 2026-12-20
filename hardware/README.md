# RC카 최신 설계와 출력 파일

[최신 설계·출력 ZIP](https://github.com/IRCVLab/ventuno-q-rc-car/releases/latest/download/RC-design-current.zip) · [차량 제원](vehicle-spec.md) · [한 대 기준 부품표](bom.csv) · [실사 회로도](single-battery-wiring.png)

## 조립 파일

[분리 동작 3D](https://github.com/IRCVLab/ventuno-q-rc-car/releases/latest/download/RC-BISON.html) · [커버 네 방향](cover/RC-Bison.png) · [조향과 잠금부 단면](steering/steering-stop-sections.png)

- 바닥에 장공 3곳과 모서리를 둥글린 삼각형 2곳을 냈다. 배터리 아래 대각 지지대는 최소 6.07 mm다. MDD3A 기둥은 바닥부터 장착면까지 앞 Ø6.40 mm, 뒤 Ø7.50 mm다. 앞은 모터를 피하는 경사 연결부에 스냅을 두고 뒤는 카메라 받침을 겸한다.
- MG996R 좌우 받침 윗면 폭을 9.95 mm에서 7.25 mm로 줄였다. 나사 구멍 Ø2.10 mm 네 곳과 Ø5 mm 부싱 자리, 폭 12.6 mm의 전선 통로는 그대로다. 전선 통로 옆 2.65 mm 벽은 밑동만 5.20 mm로 넓혔다.
- 앞 12곳과 뒤 2곳에 M2 너트용 옆벽과 아래 받침을 넣었다. 고정판은 1.33 mm, 옆벽은 평행부 2.11 mm다. 대변 3.90 mm 너트의 평평한 면을 좌우 벽에 맞추고 차 안쪽에서 받침 위로 밀어 넣는다. 입구 5.38 mm에서 안쪽 4.38 mm로 좁아진다. 후방 M2×6 나사 두 개는 차 밖에서 끼운다.
- 섀시 일반부는 벽 4줄, 자이로이드 10%, 위아래 각 3층이다. 배터리 스프링, 모터, 조향, 서보, 인서트, 후방 카메라와 후륜 고리의 보강 영역 14곳에는 벽 5줄과 채움 35%를 지정했다. 이 설정은 편집용 3MF에 들어 있다. 실물 휨·충격과 너트 끼움은 미확인이다.
- 메인보드 M3 열압입 홀 4곳은 모두 Ø4.30 mm다. 앞은 깊이 5.30 mm와 하부 Ø3.45 mm 통과홀, 뒤는 깊이 7.20 mm를 유지한다.
- [푸시로드 홈](cover/RC-Pushrod-Mirror.png)은 아래쪽 양끝에서 같은 거리까지 파여 있다. 깊이는 2.75 mm, 중앙 두께는 2.25 mm다. 평평한 면을 위로 둔다. 양끝 Ø6.76 mm 중 아무 쪽이나 혼과 타이로드의 Ø6.50 mm 핀에 누른다. 핀 Ø7.00 mm를 쓰던 차량은 타이로드도 함께 교체한다. Ø6.50 mm 타이로드는 그대로 쓴다. 기존 혼은 그대로 쓴다.
- 차 왼쪽 앞에서부터 LAN, USB-A 2개, HDMI, USB-C와 DC 전원을 노출한다. 개별 플러그의 직선 삽입 경로와 LAN 탭 공간을 CAD에서 대조했다. 현물 부트와 손가락 여유는 확인이 필요하다.

ZIP을 전부 푼 뒤 [외장 포함 조립품](catia/RC_MG996R_v1_Bison50.CATProduct) 또는 [섀시 조립품](catia/RC_MG996R_v1_Turn50.CATProduct)을 연다. CATPart 80개를 포함한다. 원본의 구속 참조 끊김 21개는 남아 있으며 저장된 위치와 부품 파일 참조를 대조했다.

[커버 포함 STEP](RC_MG996R_v1_Bison50.stp) · [커버 포함 GLB](cover/RC_MG996R_v1_Bison50.glb) · [차체 STEP](RC_MG996R_v1_Turn50.stp) · [전체 조립 웹 뷰어](https://noritools.com/embedded-ai-ta)

## 출력 파일

섀시에 측면 고리 4곳, 후륜 메인보드 지지대 고리 2곳, 배터리 앞 중앙 고리 1곳과 왼쪽 J5 전용 고리 1곳을 함께 출력한다. 모두 아래쪽 원호의 내경은 9.0 mm이고 폭은 7곳 5.0 mm, J5 1곳 4.1 mm다. **배터리 중앙과 J5 쪽 두 곳**은 Ø2.4 mm 전원선을 위에서 눌러 끼우는 구조다. 진입부 폭은 4.77 mm, 목은 2.10 mm이고 둥근 턱의 반경은 1.35 mm다. 선 한 가닥이 가운데를 지날 때 두 팔은 설계상 각각 0.15 mm씩 벌어진다. 측면과 후륜 여섯 곳은 입구 폭 4.0 mm와 목 1.5 mm를 유지한다. 배선용 추가 출력물과 접착테이프, 케이블타이는 필요 없다. 신규 한 대는 **본체와 조향 5개 한 판**을 선택한다. 섀시, 좌우 너클, 타이로드, 푸시로드, 서보 혼이 들어 있다. BISON 커버와 PETG 범퍼는 별도다. 부품 교체 시에는 아래의 개별 판을 사용한다.

| 플레이트 | P1S | P2S |
| --- | --- | --- |
| **본체와 조향 5개 한 판** | [편집용 3MF](print/3MF/P1S/RC_IMX219_Complete_P1S_44C.3mf) · [슬라이스 3MF](print/GCODE/P1S/RC_IMX219_Complete_P1S_44C.gcode.3mf) · 219.76 g · 9시간 55분 | [편집용 3MF](print/3MF/P2S/RC_IMX219_Complete_P2S_44C.3mf) · [슬라이스 3MF](print/GCODE/P2S/RC_IMX219_Complete_P2S_44C.gcode.3mf) · 219.67 g · 9시간 48분 |
| 본체 1개 | [편집용 3MF](print/3MF/P1S/RC_IMX219_Chassis_P1S_44C.3mf) · [슬라이스 3MF](print/GCODE/P1S/RC_IMX219_Chassis_P1S_44C.gcode.3mf) · 192.90 g · 8시간 35분 | [편집용 3MF](print/3MF/P2S/RC_IMX219_Chassis_P2S_44C.3mf) · [슬라이스 3MF](print/GCODE/P2S/RC_IMX219_Chassis_P2S_44C.gcode.3mf) · 192.81 g · 8시간 28분 |
| 조향 5개 | [편집용 3MF](print/3MF/P1S/RC_IMX219_Steering_P1S_44C.3mf) · [슬라이스 3MF](print/GCODE/P1S/RC_IMX219_Steering_P1S_44C.gcode.3mf) · 26.95 g · 1시간 27분 | [편집용 3MF](print/3MF/P2S/RC_IMX219_Steering_P2S_44C.3mf) · [슬라이스 3MF](print/GCODE/P2S/RC_IMX219_Steering_P2S_44C.gcode.3mf) · 26.86 g · 1시간 28분 |
| 좌우 너클 교체용 | [편집용 3MF](print/3MF/P1S/RC_IMX219_Knuckles_P1S_44C.3mf) · [슬라이스 3MF](print/GCODE/P1S/RC_IMX219_Knuckles_P1S_44C.gcode.3mf) · 10.10 g · 0시간 46분 | [편집용 3MF](print/3MF/P2S/RC_IMX219_Knuckles_P2S_44C.3mf) · [슬라이스 3MF](print/GCODE/P2S/RC_IMX219_Knuckles_P2S_44C.gcode.3mf) · 10.01 g · 0시간 47분 |

출력 검수 조건은 Generic PLA, Ø0.4 mm 노즐, 0.20 mm 레이어, Textured PEI, 베드 44℃, 자동 트리 서포트다. 다른 재료나 장비에서는 편집용 3MF로 다시 슬라이스한다.

[차체 STEP](print/STEP/Chassis_MG996R_v1_Turn50.stp) · [차체 STL](print/STL/Chassis_MG996R_v1_Turn50.stl) · [나머지 STEP](print/STEP/) · [나머지 STL](print/STL/)

## 변경 부위와 조립

- 조향 스토퍼는 좌우 안쪽 50°에서 닿는다. 타이어와 섀시의 CAD 최소 여유는 1.075 mm다. 타이로드의 핀 중심 구멍은 바닥 2.70 mm가 남는 블라인드 홀이다. [PWM과 조향표](steering/README.md)
- 전방 카메라는 SMG IMX219 160° 8MP 두 대다. PCB 25×24 mm, 홀 피치 21×13.5 mm, 차체 홀 Ø2.4 mm를 적용했다. 볼트 자리까지 벽 1.33 mm를 적용했다. 양쪽 카메라에 4개씩 총 8개를 쓰고 중앙 4개 홀 사이에는 버튼이 있어 중앙 카메라는 함께 쓸 수 없다. 볼트는 앞에서 조인다. 카메라 아래 판에 4곳, 하단 경사판에 2곳을 비우고 V자 중앙부는 받침 밑까지 연장했다. [전면 버튼과 접합부 단면](steering/steering-stop-sections.png)
- 후방은 IMX577 B0488과 M2×6 나사 두 개를 사용한다. 전방 FFC 두 개는 300 mm 배치 기준이며 접점 방향과 핀맵은 실물 확인이 필요하다.
- ElectroCookie 푸시인 쉴드와 CH254의 실차 결선은 [회로도](single-battery-wiring.png)를 따른다.
- [FDM 설계 원칙](design/fdm-principles.md) · [검수 절차](design/fdm-validation.md)

## BISON 커버와 배선 정리

[변경 전후](cover/RC-Bison-Compare.png) · [커버 STEP](print/STEP/RC_Bison_Pickup.stp) · [커버 STL](print/STL/RC_Bison_Pickup.stl)

[선별 3D 경로](https://noritools.com/embedded-ai-ta/harness) · [단자와 중심선 길이](RC-wiring.csv) · [오프라인 3D](https://github.com/IRCVLab/ventuno-q-rc-car/releases/latest/download/RC-Harness.html)

커버와 앞뒤 범퍼를 한 덩어리로 출력한다. 외장 크기는 길이 249.3 × 폭 170.0 × 높이 106.45 mm다. 지붕 화살표와 세로 그릴이 앞, 열린 적재함이 뒤다. 측면은 바퀴 사이까지 열려 있다.

| 플레이트 | P1S | P2S |
| --- | --- | --- |
| 커버 1개 · PLA | [편집용](print/3MF/P1S/RC_Bison_Cover_P1S.3mf) · [슬라이스](print/GCODE/P1S/RC_Bison_Cover_P1S.gcode.3mf) · 158.79 g · 7시간 47분 | [편집용](print/3MF/P2S/RC_Bison_Cover_P2S.3mf) · [슬라이스](print/GCODE/P2S/RC_Bison_Cover_P2S.gcode.3mf) · 158.71 g · 7시간 32분 |

**외장 한 대분**은 P1S 158.79 g · 7시간 47분, P2S 158.71 g · 7시간 32분이다. 서포트와 브림을 포함한다. 후면을 바닥으로 두고 높이 249.3 mm가 되는 저장 방향을 사용한다. 자동 재배향 시 일부 레이어에 공중 시작이 생길 수 있다.

## 장착과 분리

1. 배터리를 분리한다. 메인보드를 얹기 전에 MDD3A 기판 앞쪽을 먼저 끼운다. 뒤 구멍을 위치 핀에 맞춰 양쪽 가장자리를 눌러 잠근다. 분리 시 커버를 벗기고 양쪽 탭을 바깥으로 밀어 기판 뒤부터 든다. 서보선 세 가닥은 서보 고정 전에 하부 통로에서 오른쪽 출구로 올린다. 메인보드를 얹기 전에 배선한다. Ø1.05 mm 인코더선과 Ø1.25 mm 제어선은 4.0 mm 곡면 입구를 따라 한 가닥씩 넣는다. 선 한 가닥은 목보다 가늘어 개별 고리에서 빠질 수 있다. 측면과 후륜의 엇갈린 고리에 차례로 끼운다. 측면과 후륜의 1.5 mm 목에 굵은 선을 밀어 넣지 않는다.
2. 양쪽 인코더선은 후륜 지지대 → 측면 뒤 → 측면 앞 고리의 아래쪽으로 보낸다. 오른쪽 위에는 드라이버 제어선 5가닥을 넣는다. 왼쪽 J8 전원선은 VB±에 연결할 자유단을 측면 뒤 → 후륜 지지대 순으로 고리 안에 통과시킨 후 연결한다. 후륜 지지대 고리는 왼쪽 6가닥, 오른쪽 9가닥을 잡는다. 모터 출력선은 뒤쪽 단자로 직결한다.
3. **XT60 → J5 전원선은 양끝에 단자가 달린 채로 끼운다.** 전원이 분리된 상태에서 메인보드를 얹기 전에 작업한다. 검정선 중간을 고리 축과 나란히 놓고 배터리 앞 중앙 고리 위에서 누른다. 왼쪽의 높은 J5 전용 고리에도 같은 방법으로 넣는다. 검정선을 바닥에 안착시킨 뒤 빨강선을 한 가닥씩 같은 순서로 넣는다. 두 턱이 원위치로 돌아왔는지 확인한다. 차량을 들어 올리고 오른쪽 배터리 탭 끝을 아래로 눌러 팩을 오른쪽에서 밀어 넣는다. 탭을 놓아 팩을 고정한다. 두 고리 사이와 J5 쪽에 전선이 처지지 않게 길이를 맞춘다. 분리할 때는 배터리 탭을 누른다. 전선은 인코더 Ø1.05 mm, 제어 Ø1.25 mm, 서보 Ø1.35 mm, 전원 Ø2.4 mm를 가정했다. 실물 외경과 고정력은 미확인이다. CSV는 여유분을 제외한 중심선 길이다. 남는 선은 조향부와 타이어에서 멀리 둔다.
4. 후면의 고리 두 개를 섀시 받침 앞에 둔다. 커버 앞을 약 9 mm 든 상태에서 뒤로 밀고, 전면 가이드가 들어가도록 내린다. 그릴 중앙 버튼이 돌아오고 앞뒤가 모두 잡히는지 확인한다.
5. 전원을 끄고 외부 케이블을 분리한다. 그릴 중앙 버튼을 뒤로 누른 채 앞을 약 9 mm 들고 커버를 앞으로 약 4.5 mm 옮겨 뒤 고리를 해제한다. 범퍼까지 한 번에 들어 올린다. 뒤 고리를 억지로 위로 당기지 않는다.

전면 걸림 1.45 mm, 뒤 고리 물림 2.50 mm는 설계값이다. 실물에서 버튼 복귀와 반복 내구성, 서포트 제거 뒤의 끼움, 충격 유지력은 검증 전이다.
