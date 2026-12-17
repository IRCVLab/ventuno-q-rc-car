# RC카 최신 설계와 출력 파일

[최신 설계·출력 ZIP](https://github.com/IRCVLab/ventuno-q-rc-car/releases/latest/download/RC-design-current.zip) · [차량 제원](vehicle-spec.md) · [한 대 기준 부품표](bom.csv) · [실사 회로도](single-battery-wiring.png)

## 조립 파일

ZIP 전체를 풀고 [현재 CATProduct](catia/RC_MG996R_v1_Integral_Loom.CATProduct)를 연다. 조립품이 참조하는 CATPart 80개가 두 하위 폴더에 있다. 원본 조립 구속 중 참조 끊김 21개가 남아 있다.

[전체 조립 STEP](RC_MG996R_v1_Integral_Loom.stp) · [3D 모델 GLB](RC_MG996R_v1_Integral_Loom.glb) · [전체 조립 웹 뷰어](https://noritools.com/embedded-ai-ta)

## 출력 파일

배선 고정부는 섀시와 한 몸이다. 배선용 추가 출력물과 접착테이프, 케이블타이는 필요 없다. 신규 한 대는 본체 한 판과 조향 5개 한 판을 사용한다. 좌우 너클 한 쌍은 교체용이다.

| 플레이트 | P1S | P2S |
| --- | --- | --- |
| 본체 1개 | [편집용 3MF](print/3MF/P1S/RC_IMX219_Chassis_P1S_44C.3mf) · [슬라이스 3MF](print/GCODE/P1S/RC_IMX219_Chassis_P1S_44C.gcode.3mf) | [편집용 3MF](print/3MF/P2S/RC_IMX219_Chassis_P2S_44C.3mf) · [슬라이스 3MF](print/GCODE/P2S/RC_IMX219_Chassis_P2S_44C.gcode.3mf) |
| 조향 5개 | [편집용 3MF](print/3MF/P1S/RC_IMX219_Steering_P1S_44C.3mf) · [슬라이스 3MF](print/GCODE/P1S/RC_IMX219_Steering_P1S_44C.gcode.3mf) | [편집용 3MF](print/3MF/P2S/RC_IMX219_Steering_P2S_44C.3mf) · [슬라이스 3MF](print/GCODE/P2S/RC_IMX219_Steering_P2S_44C.gcode.3mf) |
| 좌우 너클 교체용 | [편집용 3MF](print/3MF/P1S/RC_IMX219_Knuckles_P1S_44C.3mf) · [슬라이스 3MF](print/GCODE/P1S/RC_IMX219_Knuckles_P1S_44C.gcode.3mf) | [편집용 3MF](print/3MF/P2S/RC_IMX219_Knuckles_P2S_44C.3mf) · [슬라이스 3MF](print/GCODE/P2S/RC_IMX219_Knuckles_P2S_44C.gcode.3mf) |

출력 검수 조건은 Generic PLA, Ø0.4 mm 노즐, 0.20 mm 레이어, Textured PEI, 베드 44℃, 자동 트리 서포트다. 다른 재료나 장비에서는 편집용 3MF로 다시 슬라이스한다.

[차체 STEP](print/STEP/Chassis_MG996R_v1_Integral_Loom.stp) · [차체 STL](print/STL/Chassis_MG996R_v1_Integral_Loom.stl) · [나머지 STEP](print/STEP/) · [나머지 STL](print/STL/)

## 변경 부위와 조립

- 조향 스토퍼는 좌우 안쪽 앞바퀴 **±42°**에서 접촉한다. [조향각·PWM 보정](steering/README.md) · [스토퍼 단면](steering/steering-stop-sections.png) · [서보 혼→바퀴각 CSV](steering/wheel-angles.csv) · [변경 전후 3D](https://github.com/IRCVLab/ventuno-q-rc-car/releases/latest/download/RC-3D-compare.html)
- 전방 카메라는 SMG IMX219 160° 8MP 두 대다. PCB 25×24 mm, 홀 피치 21×13.5 mm, 차체 홀 Ø2.4 mm를 적용했다. 볼트 자리까지 벽 1.33 mm를 적용했다. 평행면 3.90 mm 너트에 맞춘 4.12 mm 상부 삽입 포켓 8개를 둔다. [전방 카메라 체결부 단면](steering/camera-mount-sections.png)
- 후방은 IMX577 B0488과 M2×6 나사 두 개를 사용한다. 전방 FFC 두 개는 300 mm 배치 기준이며 접점 방향과 핀맵은 실물 확인이 필요하다.
- ElectroCookie 푸시인 쉴드와 CH254의 실차 결선은 [회로도](single-battery-wiring.png)를 따른다.
- [FDM 설계 원칙](design/fdm-principles.md) · [검수 절차](design/fdm-validation.md)

## K-151 커버와 배선 정리

[외장 설치·분해 3D](cover/RC_K151_Modular_Cover.png) · [조립 GLB](cover/RC_MG996R_v1_K151_Integral.glb) · [커버 조립 CATProduct](catia/RC_MG996R_v1_K151_Integral.CATProduct) · [커버 조립 STEP](RC_MG996R_v1_K151_Integral.stp)

[선을 넣는 위치](cover/RC_Integral_wire.png) · [변경 전후 확대](cover/RC_Integral_compare.png) · [회전 가능한 3D 비교 다운로드](https://github.com/IRCVLab/ventuno-q-rc-car/releases/latest/download/RC_Integral_Loom.html)

기존 차체에 얹는 외장이다. 낮은 보닛, 분할 앞유리, 4도어 라인, 펜더와 원형 램프를 지휘 4인승 외형에서 참고했다. 앞쪽 카메라 두 대와 후방 카메라의 렌즈는 노출된다. [기아 지휘 4인승](https://special.kia.com/kr/kltv/bulletproof-command-vehicle)

| 플레이트 | P1S | P2S |
| --- | --- | --- |
| 외장 1개 · PLA | [편집용](print/3MF/P1S/RC_K151_Cover_P1S.3mf) · [슬라이스](print/GCODE/P1S/RC_K151_Cover_P1S.gcode.3mf) | [편집용](print/3MF/P2S/RC_K151_Cover_P2S.3mf) · [슬라이스](print/GCODE/P2S/RC_K151_Cover_P2S.gcode.3mf) |
| 앞 범퍼 좌우와 뒤 범퍼 · PETG HF | [편집용](print/3MF/P1S/RC_K151_Bumpers_P1S.3mf) · [슬라이스](print/GCODE/P1S/RC_K151_Bumpers_P1S.gcode.3mf) | [편집용](print/3MF/P2S/RC_K151_Bumpers_P2S.3mf) · [슬라이스](print/GCODE/P2S/RC_K151_Bumpers_P2S.gcode.3mf) |

1. 커버를 차체에 얹기 전에 앞 범퍼 두 개와 뒤 범퍼 한 개를 수평으로 밀어 넣는다. 걸쇠가 복원되며 턱에 0.9 mm 걸리고 범퍼 어깨가 가이드에 닿는다. 네 곳의 Ø3.4 mm 관통홀에 M3×22와 풀림 방지 너트를 각각 체결한다. 볼트는 분리 방향 하중을 받는 보조 잠금이다. 범퍼는 평면 배치로 슬라이스했으며 걸쇠 주위에 서포트가 생성되지 않았다.
2. 앞뒤 받침 면에 1.5 mm 완충 패드를 붙이고 커버를 위에서 내린다. 차 운반 및 주행 시 두 차축 사이에 15 mm 벨크로 벨트를 둘러 고정한다. 벨트는 록커와 바닥판에 걸고 배터리 분리 탭 및 외장 커넥터를 피한다. 앞쪽 개방 슬롯은 FFC가 지나가는 곳이다.
3. 배선은 커버를 덮기 전에 정리한다. 좌우 받침 위에 길이 48 mm, 안쪽 폭 8.4 mm의 통로가 있다. 신호선과 점퍼선을 한 가닥씩 3 mm 입구로 넣는다. 앞뒤 턱은 차체 중심 쪽, 가운데 턱은 바퀴 쪽으로 입구가 열려 있다. 선을 턱 밑에 눕히고 커넥터에 당김이 걸리지 않게 여유를 남긴다.
4. 굵은 선은 왼쪽 아래 두 고정턱의 옆 입구로 넣고 안쪽에 내린다. 배터리는 기존대로 오른쪽으로 뺀다. FFC와 플러그 몸체는 끼우지 않는다. CAD에서 위쪽은 외경 2.5 mm 신호선, 아래쪽은 외경 4.5 mm 케이블로 통과 공간을 확인했다. 실차 선재 치수와 주행 중 유지력은 미확인이다.

장착 외형 252.5×172.0×108.0 mm. 기존 800 mm 타일에서 진입 중심 오프셋 235.5 mm, 조향 전이 75 mm의 90° 궤적을 계산했을 때 외장 포함 최소 CAD 차선 여유는 12.2 mm였다. 커버 무게를 포함한 실제 가속·제동, 걸쇠의 충격 및 반복 수명, 실차 배선의 여유는 실물 검증 대상이다.
