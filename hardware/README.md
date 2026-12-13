# RC카 v1 설계와 출력 파일

[전체 설계·출력 ZIP](https://github.com/IRCVLab/ventuno-q-rc-car/releases/download/v1.0.0/RC-v1-MG996R-730.zip) · [차량 제원](vehicle-spec.md) · [부품표](bom.csv) · [12월 8일 설계 대비 수량 변화](purchase-changes.csv)

## 조립 파일

ZIP의 폴더 구조를 유지한 채 [RC_MG996R_v1_730.CATProduct](catia/RC_MG996R_v1_730.CATProduct)를 연다. 조립 파일은 `Parts`와 `Parts_NoShow_Planes` 아래 CATPart 80개를 참조한다. Git에서 내려받을 때도 [catia 폴더](catia/) 전체가 필요하다. 보드와 배선, 기준면은 기본 화면에서 숨겨 두었다.

[전체 조립 STEP](RC_MG996R_v1_730.stp) · [보기용 GLB](RC_MG996R_v1_730.glb) · [조향각과 보정](steering/README.md)

## 출력 파일

신규 한 대는 **본체 1개와 조향 5개**로 구성한다. 조향 판에는 좌우 너클, 타이로드, 푸시로드, 25T 혼이 들어 있다. 너클 한 쌍은 교체용이다.

| 플레이트 | P1S | P2S |
| --- | --- | --- |
| 본체 1개 | [편집용](print/3MF/P1S/RC_v1_본체_P1S.3mf) · [슬라이스](print/GCODE/P1S/RC_v1_본체_P1S.gcode.3mf) · 9시간 42분 | [편집용](print/3MF/P2S/RC_v1_본체_P2S.3mf) · [슬라이스](print/GCODE/P2S/RC_v1_본체_P2S.gcode.3mf) · 9시간 30분 |
| 조향 5개 | [편집용](print/3MF/P1S/RC_v1_조향5개_P1S.3mf) · [슬라이스](print/GCODE/P1S/RC_v1_조향5개_P1S.gcode.3mf) · 1시간 28분 | [편집용](print/3MF/P2S/RC_v1_조향5개_P2S.3mf) · [슬라이스](print/GCODE/P2S/RC_v1_조향5개_P2S.gcode.3mf) · 1시간 28분 |
| 너클 좌우 한 쌍 | [편집용](print/3MF/P1S/RC_v1_너클730_좌우_P1S.3mf) · [슬라이스](print/GCODE/P1S/RC_v1_너클730_좌우_P1S.gcode.3mf) · 46분 | [편집용](print/3MF/P2S/RC_v1_너클730_좌우_P2S.3mf) · [슬라이스](print/GCODE/P2S/RC_v1_너클730_좌우_P2S.gcode.3mf) · 47분 |

표의 시간은 Bambu Studio 예상값이다. 편집용 3MF와 기종별 G-code 3MF는 모두 **Generic PLA, Ø0.4 mm 노즐, 0.20 mm 레이어, Textured PEI, 베드 55°C, 자동 트리 서포트**를 사용한다. 다른 장비나 재료에는 편집용을 열어 다시 슬라이스한다. 밀폐 출력 관련 안내 `1000C001`은 이 설정에서 유지된다.

| 출력 부품 | CATIA | 교환 형식 | 메시 |
| --- | --- | --- | --- |
| 차체 | [CATPart](catia/Parts_NoShow_Planes/Chassis_MG996R_v1.CATPart) | [STEP](print/STEP/Chassis_MG996R_v1.stp) | [STL](print/STL/Chassis_MG996R_v1.stl) |
| 왼쪽 너클 | [CATPart](catia/Parts_NoShow_Planes/Knuckle_L_730_v1.CATPart) | [STEP](print/STEP/Knuckle_L_730_v1.stp) | [STL](print/STL/Knuckle_L_730_v1.stl) |
| 오른쪽 너클 | [CATPart](catia/Parts_NoShow_Planes/Knuckle_R_730_v1.CATPart) | [STEP](print/STEP/Knuckle_R_730_v1.stp) | [STL](print/STL/Knuckle_R_730_v1.stl) |
| 타이로드 | [CATPart](catia/Parts_NoShow_Planes/Tie_Rod_v1.CATPart) | [STEP](print/STEP/Tie_Rod_v1.stp) | [STL](print/STL/Tie_Rod_v1.stl) |
| 푸시로드 | [CATPart](catia/Parts_NoShow_Planes/Pushrod_Level_v1.CATPart) | [STEP](print/STEP/Pushrod_Level_v1.stp) | [STL](print/STL/Pushrod_Level_v1.stl) |
| 25T 서보 혼 | [CATPart](catia/Parts_NoShow_Planes/MG996R_25T_v1.CATPart) | [STEP](print/STEP/MG996R_25T_v1.stp) | [STL](print/STL/MG996R_25T_v1.stl) |

[각인 위치](steering/RC_v1_각인위치.png) · [각인 출력 경로](steering/RC_v1_각인_출력경로.png) · [너클과 차체 단면](steering/RC_v1_너클730_단면비교.png) · [FDM 설계 원칙](design/fdm-principles.md) · [검수 절차](design/fdm-validation.md)

## 전장과 조립

[배선도 PNG](single-battery-wiring.png) · [배선도 SVG](single-battery-wiring.svg) · [핀과 전원 한도](../README.md#차량과-회로)

- DXF 3S 한 팩을 J5에 연결하고 J8에서 MDD3A로 전원을 보낸다. 보드·서보·구동계가 동시에 작동할 때의 전류와 전압 강하는 실측 전이다.
- 서보 장착 귀 네 곳에 동봉 고무와 황동 부싱을 쓴다. 출력 혼은 중심 나사로 고정한다. 실물 스플라인 결합과 조향 끝점은 조립한 차량에서 확인한다.
- 전방 카메라는 왼쪽 CAMERA0, 오른쪽 CAMERA2를 사용한다. 중앙 후방 IMX577은 상단 두 점에 고정하고 CAMERA1에 연결한다.
- 부품표의 수량은 한 대의 조립 기준이다. 하네스는 세트로 묶고 동봉품을 구분했다. 수량 변화표는 보유 재고를 차감하기 전의 설계 비교다.

[Arduino Uno 일체형 신호등](traffic-signal-integral/사용법.md) · [이전 RC카 설계 자료](https://github.com/IRCVLab/ventuno-q-rc-car/tree/7e85ec62818d7478e8b770d9ea873eec311afe49/hardware) · [SolidCraft 원본](https://github.com/IRCVLab/ventuno-q-rc-car/releases/tag/hardware-2026.12.08)
