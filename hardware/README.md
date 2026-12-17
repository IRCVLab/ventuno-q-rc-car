# RC카 최신 설계와 출력 파일

[최신 설계·출력 ZIP](https://github.com/IRCVLab/ventuno-q-rc-car/releases/latest/download/RC-design-current.zip) · [차량 제원](vehicle-spec.md) · [한 대 기준 부품표](bom.csv) · [실사 회로도](single-battery-wiring.png)

## 조립 파일

ZIP 전체를 풀고 [현재 CATProduct](catia/RC_MG996R_v1_IMX219_FitMount.CATProduct)를 연다. 조립품이 참조하는 CATPart 79개가 두 하위 폴더에 있다. 원본 조립 구속 중 참조 끊김 21개가 남아 있다.

[전체 조립 STEP](RC_MG996R_v1_IMX219_FitMount.stp) · [3D 모델 GLB](RC_MG996R_v1_IMX219_FitMount.glb) · [전체 조립 웹 뷰어](https://noritools.com/embedded-ai-ta)

## 출력 파일

신규 한 대는 본체 한 판과 조향 5개 한 판을 사용한다. 좌우 너클 한 쌍은 교체용이다.

| 플레이트 | P1S | P2S |
| --- | --- | --- |
| 본체 1개 | [편집용 3MF](print/3MF/P1S/RC_IMX219_Chassis_P1S_44C.3mf) · [슬라이스 3MF](print/GCODE/P1S/RC_IMX219_Chassis_P1S_44C.gcode.3mf) | [편집용 3MF](print/3MF/P2S/RC_IMX219_Chassis_P2S_44C.3mf) · [슬라이스 3MF](print/GCODE/P2S/RC_IMX219_Chassis_P2S_44C.gcode.3mf) |
| 조향 5개 | [편집용 3MF](print/3MF/P1S/RC_IMX219_Steering_P1S_44C.3mf) · [슬라이스 3MF](print/GCODE/P1S/RC_IMX219_Steering_P1S_44C.gcode.3mf) | [편집용 3MF](print/3MF/P2S/RC_IMX219_Steering_P2S_44C.3mf) · [슬라이스 3MF](print/GCODE/P2S/RC_IMX219_Steering_P2S_44C.gcode.3mf) |
| 좌우 너클 교체용 | [편집용 3MF](print/3MF/P1S/RC_IMX219_Knuckles_P1S_44C.3mf) · [슬라이스 3MF](print/GCODE/P1S/RC_IMX219_Knuckles_P1S_44C.gcode.3mf) | [편집용 3MF](print/3MF/P2S/RC_IMX219_Knuckles_P2S_44C.3mf) · [슬라이스 3MF](print/GCODE/P2S/RC_IMX219_Knuckles_P2S_44C.gcode.3mf) |

출력 검수 조건은 Generic PLA, Ø0.4 mm 노즐, 0.20 mm 레이어, Textured PEI, 베드 44℃, 자동 트리 서포트다. 다른 재료나 장비에서는 편집용 3MF로 다시 슬라이스한다.

[차체 STEP](print/STEP/Chassis_MG996R_v1_IMX219_FitMount.stp) · [차체 STL](print/STL/Chassis_MG996R_v1_IMX219_FitMount.stl) · [나머지 STEP](print/STEP/) · [나머지 STL](print/STL/)

## 변경 부위와 조립

- 조향 스토퍼는 좌우 안쪽 앞바퀴 **±42°**에서 접촉한다. [조향각·PWM 보정](steering/README.md) · [스토퍼 단면](steering/steering-stop-sections.png) · [서보 혼→바퀴각 CSV](steering/wheel-angles.csv) · [변경 전후 3D](https://github.com/IRCVLab/ventuno-q-rc-car/releases/download/rc-v1.0.4/RC-3D-compare.html)
- 전방 카메라는 SMG IMX219 160° 8MP 두 대다. PCB 25×24 mm, 홀 피치 21×13.5 mm, 차체 홀 Ø2.4 mm를 적용했다. 볼트 자리까지 벽 1.33 mm를 적용했다. 평행면 3.90 mm 너트에 맞춘 4.12 mm 상부 삽입 포켓 8개를 둔다. [전방 카메라 체결부 단면](steering/camera-mount-sections.png)
- 후방은 IMX577 B0488과 M2×6 나사 두 개를 사용한다. 전방 FFC 두 개는 300 mm 배치 기준이며 접점 방향과 핀맵은 실물 확인이 필요하다.
- ElectroCookie 푸시인 쉴드와 CH254의 실차 결선은 [회로도](single-battery-wiring.png)를 따른다.
- [FDM 설계 원칙](design/fdm-principles.md) · [검수 절차](design/fdm-validation.md)
