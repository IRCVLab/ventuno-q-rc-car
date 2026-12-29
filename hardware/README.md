# RC카 최신 설계와 출력 파일

**공개판 rc-v1.0.49 · BISON 49**

## 원형 혼 조립

**[구멍 위치와 3D 조립도](cover/RC-Servo-Spline.png)** · 서보 축에 동봉된 원형 혼을 끼우고 그 위에 두께 2.40 mm인 어댑터 v9를 고정한다. 서보 축을 중심으로 반경 12 mm, 핀을 중심으로 반경 6 mm인 원호를 양쪽 접선으로 이었다. 최대 폭은 24 mm다. 동봉 혼의 중심 나사와 세 체결점은 기존 위치에 있다. 푸시로드 v3와 조향 반경 12 mm를 유지했다. 푸시로드 v3가 있으면 [어댑터 하나](print/STL/MG996R_25T_Turn50_v9.stl)만 출력하면 된다.

| 체결 부품 | 수량 | 규격 |
|---|---:|---|
| MG996R 원형 혼과 중심 나사 | 각 1 | 동봉품 재사용 |
| [M1.6×5 둥근머리 나사](https://www.westfieldfasteners.co.uk/Bolts-Screws-Metric/Torx-Pan-Screw-M1.6x5-A4-Stainless.html) | 3 | 머리 Ø3.2 × 높이 1.30 mm 이하 |
| [M1.6 육각 너트](https://www.adfastcomponents.com/standard/din/din-934/) | 3 | 대변 3.2 mm, 높이 1.30 mm |

[MG996R 구성품](https://www.rotorama.com/assets/docs/1df44e2667bda4fdad929e5e94711454/47748-1/mg996r-manual-en.pdf#page=3), [MG995 계열 도면](https://electra.store/wp-content/uploads/2022/07/Data-Sheet-4.pdf#page=3)과 [구매처 사진](https://www.devicemart.co.kr/goods/view?no=1313388)을 참고했다. **추정치**는 원판 Ø21 × 1.70 mm, 허브 Ø8 mm, 각 묶음의 가운데 구멍 반경 7.35 mm와 묶음 내 간격 3.40 mm다. 동봉품마다 다를 수 있다.

1. 서보를 중립에 놓고 전원을 끈다. 원판을 위에서 보고 푸시로드 핀을 6시 쪽으로 둔다. 위 묶음의 가운데와 좌우 묶음의 맨 아래 구멍을 쓴다. 아래 두 곳의 중심 거리는 14.70 mm, 위에서 각 아래 구멍까지는 13.02 mm다. 어댑터를 포개 세 중심과 허브가 함께 맞는지 먼저 확인한다. 맞지 않으면 가공하지 않는다.
2. 서보에서 분리한 원판의 **일치하는 기존 구멍 세 곳**에 나사가 통과하지 않을 때만 Ø1.75 mm로 넓힌다. 어댑터의 Ø1.96 mm 구멍에 위에서 나사를 넣는다. 원판 아래에서 너트의 평평한 면을 축 쪽으로 맞춰 세 곳을 번갈아 조인다. 원판이 휘거나 나사 끝이 너트 밖으로 나오면 장착을 중단한다.
3. 원형 혼과 어댑터를 함께 축에 끼우고 **동봉 중심 나사**로 고정한다. 중심 나사는 원판에 직접 닿아야 한다. 원판과 어댑터가 흔들리거나 나사가 먼저 바닥에 닿으면 사용하지 않는다.
4. 푸시로드의 v3 글자가 위로 오게 두고 얕은 쪽을 어댑터에, 깊은 쪽을 타이로드에 끼운다. 손으로 천천히 움직여 간섭과 복귀를 확인한다. 동봉 혼의 중립이 달라질 수 있으므로 직진과 양쪽 끝을 다시 맞춘다.

CAD에서 안쪽 앞바퀴 −50°~+50°를 0.5° 간격으로 검사했다. 푸시로드와 추가 나사 머리 사이는 최소 0.59 mm, 너트와 서보 윗면 사이는 최소 0.31 mm다. 실물 체결력과 마모 수명은 측정 전이다.

**어댑터 v9 단품** · P1S 1.56 g · 12분 19초 · P2S 1.47 g · 13분 3초 · [P1S 편집용](https://github.com/IRCVLab/ventuno-q-rc-car/releases/download/rc-v1.0.49/RC-Adapter-v9-P1S.3mf) · [P1S 슬라이스](https://github.com/IRCVLab/ventuno-q-rc-car/releases/download/rc-v1.0.49/RC-Adapter-v9-P1S.gcode.3mf) · [P2S 편집용](https://github.com/IRCVLab/ventuno-q-rc-car/releases/download/rc-v1.0.49/RC-Adapter-v9-P2S.3mf) · [P2S 슬라이스](https://github.com/IRCVLab/ventuno-q-rc-car/releases/download/rc-v1.0.49/RC-Adapter-v9-P2S.gcode.3mf)

**교체용 두 부품 한 판** · [P1S 편집용](https://github.com/IRCVLab/ventuno-q-rc-car/releases/download/rc-v1.0.49/RC-Horn-v9-Push-v3-P1S.3mf) · [P1S 슬라이스](https://github.com/IRCVLab/ventuno-q-rc-car/releases/download/rc-v1.0.49/RC-Horn-v9-Push-v3-P1S.gcode.3mf) · [P2S 편집용](https://github.com/IRCVLab/ventuno-q-rc-car/releases/download/rc-v1.0.49/RC-Horn-v9-Push-v3-P2S.3mf) · [P2S 슬라이스](https://github.com/IRCVLab/ventuno-q-rc-car/releases/download/rc-v1.0.49/RC-Horn-v9-Push-v3-P2S.gcode.3mf)

**[배터리 수납부와 카메라 통로](cover/RC-Camera-Clearance.png)** · 섀시 v10의 배터리 안쪽 폭은 47.90 → 49.90 mm다. 폭 47 mm 팩을 가운데 놓으면 양쪽에 1.45 mm씩 남는다. 다리 벽 두께는 2.55 mm를 유지했고 XT60 고리도 벽과 함께 1 mm 이동했다. 고리 중심은 왼쪽 끝에서 10 mm다.

커버 v8은 Ø29.90 mm 원형 개구를 유지했다. 각 보닛 안쪽에 폭 20.4 mm, 기존보다 18.8 mm 높은 공간을 냈다. 후방은 위쪽 폭 23.4 mm의 홈이 아래로 열린다. 앞 리본선은 위로 올려 뒤쪽으로, 뒤 리본선은 보드 쪽으로 둥글게 넘긴다. 폭 16 mm, 반경 10 mm의 굽힘을 가정해 커버 이동 경로 288개 자세를 대조했다. 실제 리본선의 여분 길이와 조립감은 차량에서 확인해야 한다.

**[섀시 v10 서보 옆 끼움](cover/RC-Servo-Wire.png)** · MG996R 아래에서 나오는 선이 옆으로 지나가도록 오른쪽 받침의 뒤쪽을 열었다. 바닥을 2.15 mm 낮춰 새 통로의 높이는 8.90 mm, 바깥쪽 보강대 폭은 6 mm다. 기존 나사 구멍과 장착 높이는 유지했다.

[서보 조립 영상](https://github.com/IRCVLab/ventuno-q-rc-car/releases/download/rc-v1.0.49/RC-BISON-43-Servo.mp4) · 타이로드를 달기 전에 시작한다. 오른쪽 지지대 밑의 서포트를 바깥쪽으로 모두 제거한다. 선을 오른쪽으로 빼고 낮아진 바닥에서 서보 밑면을 약 0.7 mm 띄운 채 차체 중앙에서 앞바퀴 쪽으로 수평으로 민다. 너무 높이 들면 나사 받침 아래에 선이 닿는다. 나사 구멍이 맞으면 선을 바깥으로 정리하고 서보를 안착시킨다. CAD에서 선 뿌리 5.65 × 5.10 mm를 가정해 15.3 mm 이동을 확인했다. 실물 전선 치수와 조립감은 확인 전이다.

**[너클 v4](cover/RC-Steering-Snap.png)** · 타이로드 v3와 만나는 좌우 핀을 변경했다. 푸시로드 v3와 서보 혼 v9를 쓴다. [커버 v8](cover/RC-Bison-Locks.png)은 뒤 고리 입구 양옆을 1.20 mm, 위를 0.80 mm 모따기했다. 앞쪽은 폭 48 mm 전체에서 범퍼 내벽부터 잠금부 직전까지 높이 14.72 mm, 깊이 7.80 mm의 연속 경사다. 입구 수평턱을 없애고 끝에는 기존 역경사 잠금면을 남겼다.

| 너클 한쪽 | v3 | v4 |
|---|---:|---:|
| 회전 핀 / 타이로드 구멍 | Ø6.11 / 6.50 mm | Ø6.30 / 6.50 mm |
| 턱 한쪽의 각도 / 반경 걸림 | 66° / 0.25 mm | 72° / 0.31 mm |
| 최소 걸림 면적 / 축방향 여유 | 1.64 mm² / 0.26 mm | 2.28 mm² / 0.16 mm |

좌우 50°까지 0.5° 간격으로 핀의 턱 아래 평면과 링크 윗면이 축 방향으로 겹치는 면적을 계산했다. 링크의 열린 홈은 제외했다. 실제 하중을 받는 면적과 이탈력은 출력 공차와 마모에 따라 달라진다.

P1S와 P2S의 본체 한 판, 조향 5개, 너클 교체용 판에 각각 차단 블록을 넣었다. MR63ZZ 자리 4곳과 베어링 분리 홈에는 서포트가 없다. STL 단독에는 차단 정보가 없으므로 아래 3MF를 사용한다. 다른 부위의 서포트를 떼고 베어링을 끼운다. 바퀴를 직진으로 맞추고 타이로드를 두 너클 핀에 수직으로 눌러 끼운다. 푸시로드의 평평한 면을 위로 두고 얕은 쪽을 어댑터에, 깊은 쪽을 타이로드 핀에 끼운다. 네 곳 모두 턱이 구멍 위로 나왔는지, 링크가 걸리지 않고 회전하는지 확인한다. 걸림턱을 갈아내거나 분해할 때 비틀지 않는다. 실물 유지력과 반복 수명은 측정 전이다.

**[배터리 배선 고리](cover/RC-Cable-Clips.png)** · Ø6 mm 검은 DC 전원선 한 가닥을 잡는 고리의 안쪽 직선부를 9.76 mm에서 1.51 mm로 줄였다. 전선 중심은 그대로다. XT60 고리 중심은 왼쪽 끝에서 10 mm 안쪽에 두고 한쪽 면을 두께 2.55 mm 배터리 고정벽에 연결했다. 배터리를 분리해도 고리는 남는다. 드라이버 앞 지지대 두 개는 Ø6.40 mm 기둥 밑동 둘레에 C2.8 챔퍼를 넣어 바닥 지름을 12 mm로 넓혔다. 커버 v8과 함께 쓴다. 기존과 같이 뒤 기둥과 바닥, 뒤 걸쇠 받침을 보강벽으로 연결했다. 모터선과 새 벽 사이의 설계 간격은 1.55 mm다. 앞 카메라 기둥 안쪽과 버튼 하부도 보강했다. M2 체결면 1.33 mm, 관통홀 Ø2.40 mm, 너트 입구 4.38 mm는 유지했다.

**커버 v8**는 앞유리 기둥부터 지붕과 뒷창 기둥까지 안쪽을 연결하고 앞유리 위 가로대를 보강했다. 가로대 양끝과 기둥은 안쪽 R7.5로 연결했다. 적재함 모서리와 앞 걸쇠 옆도 두껍게 했다. 검정 옆창 v1과 앞 버튼 하나로 여는 방식은 그대로다.

[왼쪽 전원선 고리 위치와 3D 배선 비교](cover/RC-Bison-Compare.png) · [부품별 파일 대조](part-versions.json) · [조향 스토퍼 단면](steering/steering-stop-sections.png)

섀시 기둥은 v10, 커버 뒤판 안쪽은 v8, 좌우 너클은 v4, 타이로드는 v3, 서보 혼은 v9, 푸시로드는 v3로 각인했다. 조립 참조 ID 안의 v1 또는 v2는 고정 식별자다. 출력용 파일과 각인으로 판본을 확인한다.

<!-- rc-parts -->
## 부품별 버전

**CAD 조립 확인** · 실물 출력 공차와 내구성은 별도 확인이 필요하다.

| 부품 | 버전 | 다운로드 |
| --- | --- | --- |
| 섀시 | **v10** | [STEP](print/STEP/Chassis_MG996R_Turn50_v10.stp) · [STL](print/STL/Chassis_MG996R_Turn50_v10.stl) |
| 왼쪽 너클 | **v4** | [STEP](print/STEP/Knuckle_L_730_v4.stp) · [STL](print/STL/Knuckle_L_730_v4.stl) |
| 오른쪽 너클 | **v4** | [STEP](print/STEP/Knuckle_R_730_v4.stp) · [STL](print/STL/Knuckle_R_730_v4.stl) |
| 타이로드 | **v3** | [STEP](print/STEP/Tie_Rod_Turn50_v3.stp) · [STL](print/STL/Tie_Rod_Turn50_v3.stl) |
| 푸시로드 | **v3** | [STEP](print/STEP/Pushrod_Mirror_662_v3.stp) · [STL](print/STL/Pushrod_Mirror_662_v3.stl) |
| 서보 혼 | **v9** | [STEP](print/STEP/MG996R_25T_Turn50_v9.stp) · [STL](print/STL/MG996R_25T_Turn50_v9.stl) |
| 커버 | **v8** | [STEP](print/STEP/RC_Bison_Pickup_v8.stp) · [STL](print/STL/RC_Bison_Pickup_v8.stl) |
| 왼쪽 옆창 | **v1** | [STEP](print/STEP/RC_Bison_Glass_L_v1.stp) · [STL](print/STL/RC_Bison_Glass_L_v1.stl) |
| 오른쪽 옆창 | **v1** | [STEP](print/STEP/RC_Bison_Glass_R_v1.stp) · [STL](print/STL/RC_Bison_Glass_R_v1.stl) |

최초 기준은 rc-v1.0.30의 일곱 부품을 각각 v1로 잡았다. 버전은 같은 부품 안에서만 비교한다. 번호가 다른 부품끼리도 위 조합으로 검수할 수 있다. 조립 STEP ID와 CATIA 참조 이름은 부품표에서 확인한다. 출력 방향·색상·프리셋 변경은 형상 버전을 올리지 않는다.

새 판본을 준비할 때는 직전 공개 태그를 기준으로 `python tools/part_versions.py --base <태그> --update`를 실행한다. 변경된 조합을 CAD로 확인한 뒤에만 `--confirm-fit`을 추가한다. 배포 전 같은 태그로 옵션 없이 검사한다. 형상이 달라진 경우 NumPy와 manifold3d가 필요하다.
<!-- /rc-parts -->

[최신 설계·출력 ZIP](https://github.com/IRCVLab/ventuno-q-rc-car/releases/latest/download/RC-design-current.zip) · [차량 제원](vehicle-spec.md) · [한 대 기준 부품표](bom.csv) · [실사 회로도](single-battery-wiring.png)

## 조립 파일

[분리 동작 3D](https://github.com/IRCVLab/ventuno-q-rc-car/releases/latest/download/RC-BISON.html) · [커버 네 방향](cover/RC-Bison.png) · [조향과 잠금부 단면](steering/steering-stop-sections.png)

- 바닥에 장공 3곳과 모서리를 둥글린 삼각형 2곳을 냈다. 배터리 아래 대각 지지대는 최소 6.07 mm다. MDD3A 앞 기둥은 Ø6.40 mm다. 뒤 Ø7.50 mm 기둥에는 너비 10.20 mm의 연속 보강벽을 더했다. 앞은 모터를 피하는 경사 연결부에 스냅을 두고 뒤는 카메라 받침을 겸한다.
- MG996R 좌우 받침 윗면 폭을 9.95 mm에서 7.25 mm로 줄였다. 나사 구멍 Ø2.10 mm 네 곳과 Ø5 mm 부싱 자리, 폭 12.6 mm의 전선 통로는 그대로다. 전선 통로 옆 2.65 mm 벽은 밑동만 5.20 mm로 넓혔다.
- 앞 8곳과 뒤 2곳에 M2 너트용 옆벽과 아래 받침을 넣었다. 나사 체결면은 1.33 mm다. 대변 3.90 mm 너트의 평평한 면을 좌우 벽에 맞추고 차 안쪽에서 받침 위로 밀어 넣는다. 양옆 벽 사이는 4.38 mm다. 후방 M2×6 나사 두 개는 차 밖에서 끼운다.
- 섀시 일반부 벽 4겹, 카메라판과 기존 취약부는 5겹으로 보강했다. 모터 드라이버 스냅의 걸림 위치를 유지하고 분할 핀 사이를 0.86 mm에서 0.60 mm로 좁혀 양쪽 살을 보강했다. 왼쪽 J5 고리는 6.6 × 8.0 mm 기둥과 경사 받침, 뿌리 C1.5로 연결했다. 실물 내구성과 끼움은 미확인이다.
- 메인보드 M3 열압입 홀 4곳은 모두 Ø4.30 mm다. 앞은 깊이 5.30 mm와 하부 Ø3.45 mm 통과홀, 뒤는 깊이 7.20 mm를 유지한다.
- [푸시로드 v3](cover/RC-Servo-Spline.png)의 양끝은 Ø6.62 mm다. 서보 쪽 밑면의 홈 깊이는 1.35 mm, 타이로드 쪽은 2.75 mm다. 각인을 위로 두고 두 핀에 눌러 끼운다. 지름 유격은 0.12 mm다.
- 차 왼쪽 앞에서부터 LAN, USB-A 2개, HDMI, USB-C와 DC 전원을 노출한다. 개별 플러그의 직선 삽입 경로와 LAN 탭 공간을 CAD에서 대조했다. 현물 부트와 손가락 여유는 확인이 필요하다.

ZIP을 전부 푼 뒤 [외장 포함 조립품](catia/RC_MG996R_v1_Bison50.CATProduct) 또는 [섀시 조립품](catia/RC_MG996R_v1_Turn50.CATProduct)을 연다. CATPart 82개를 포함한다. 원본의 구속 참조 끊김 21개는 남아 있으며 저장된 위치와 부품 파일 참조를 대조했다.

[커버 포함 STEP](RC_MG996R_v1_Bison50.stp) · [커버 포함 GLB](cover/RC_MG996R_v1_Bison50.glb) · [차체 STEP](RC_MG996R_v1_Turn50.stp) · [전체 조립 웹 뷰어](https://noritools.com/embedded-ai-ta)

## 출력 파일

섀시와 함께 고리 6개를 출력한다. 오른쪽 2곳과 양쪽 후륜 지지대 2곳은 입구 4.0 mm, 목 1.5 mm다. XT60 고리는 폭 5.0 mm, 안지름 8.10 mm, 진입 경사 시작부 4.90 mm, 목 2.24 mm다. Ø2.4 mm 전선을 한 가닥씩 위에서 누른다. J5 고리는 폭 8.0 mm, 안지름 7.10 mm, 진입 경사 시작부 8.05 mm, 목 5.80 mm다. Ø6 mm 피복과 목의 지름 차이는 0.20 mm다. 두 고리 모두 피복 유연성과 실제 출력 치수에 따라 삽입력과 유지력이 달라진다. 신규 한 대는 **본체와 조향 5개 한 판**을 선택한다. 섀시, 좌우 너클, 타이로드, 푸시로드, 서보 혼이 들어 있다. 범퍼는 PLA 커버에 포함해 한 번에 출력한다. 부품 교체 시에는 아래의 개별 판을 사용한다.

| 플레이트 | P1S | P2S |
| --- | --- | --- |
| **본체와 조향 5개 한 판** | [편집용 3MF](print/3MF/P1S/RC_IMX219_Complete_P1S_chassisv10-leftv4-rightv4-tiev3-pushv3-hornv9.3mf) · [슬라이스 3MF](print/GCODE/P1S/RC_IMX219_Complete_P1S_chassisv10-leftv4-rightv4-tiev3-pushv3-hornv9.gcode.3mf) · 273.05 g · 10시간 5분 38초 | [편집용 3MF](print/3MF/P2S/RC_IMX219_Complete_P2S_chassisv10-leftv4-rightv4-tiev3-pushv3-hornv9.3mf) · [슬라이스 3MF](print/GCODE/P2S/RC_IMX219_Complete_P2S_chassisv10-leftv4-rightv4-tiev3-pushv3-hornv9.gcode.3mf) · 272.95 g · 10시간 13분 17초 |
| 본체 1개 | [편집용 3MF](print/3MF/P1S/RC_IMX219_Chassis_P1S_v10.3mf) · [슬라이스 3MF](print/GCODE/P1S/RC_IMX219_Chassis_P1S_v10.gcode.3mf) · 252.93 g · 9시간 15분 | [편집용 3MF](print/3MF/P2S/RC_IMX219_Chassis_P2S_v10.3mf) · [슬라이스 3MF](print/GCODE/P2S/RC_IMX219_Chassis_P2S_v10.gcode.3mf) · 252.83 g · 9시간 21분 |
| 조향 5개 | [편집용 3MF](print/3MF/P1S/RC_IMX219_Steering_P1S_leftv4-rightv4-tiev3-pushv3-hornv9.3mf) · [슬라이스 3MF](print/GCODE/P1S/RC_IMX219_Steering_P1S_leftv4-rightv4-tiev3-pushv3-hornv9.gcode.3mf) · 20.21 g · 58분 51초 | [편집용 3MF](print/3MF/P2S/RC_IMX219_Steering_P2S_leftv4-rightv4-tiev3-pushv3-hornv9.3mf) · [슬라이스 3MF](print/GCODE/P2S/RC_IMX219_Steering_P2S_leftv4-rightv4-tiev3-pushv3-hornv9.gcode.3mf) · 20.12 g · 1시간 0분 17초 |
| 좌우 너클 교체용 | [편집용 3MF](print/3MF/P1S/RC_IMX219_Knuckles_P1S_v4.3mf) · [슬라이스 3MF](print/GCODE/P1S/RC_IMX219_Knuckles_P1S_v4.gcode.3mf) · 7.80 g · 0시간 31분 | [편집용 3MF](print/3MF/P2S/RC_IMX219_Knuckles_P2S_v4.3mf) · [슬라이스 3MF](print/GCODE/P2S/RC_IMX219_Knuckles_P2S_v4.gcode.3mf) · 7.71 g · 0시간 33분 |

P1S와 P2S 모두 Generic PLA, Ø0.4 mm 노즐, 0.20 mm Standard, Textured PEI 55°C 및 자동 서포트를 사용했다. 부품별 벽 보강과 필요한 면의 서포트 표시를 유지했다. 기본 베드 55°C에서 Bambu Studio의 베드 온도 경고가 표시된다. 장비와 소재가 다르면 편집용 3MF에서 다시 슬라이스한다.

[차체 STEP](print/STEP/Chassis_MG996R_Turn50_v10.stp) · [차체 STL](print/STL/Chassis_MG996R_Turn50_v10.stl) · [나머지 STEP](print/STEP/) · [나머지 STL](print/STL/)

## 변경 부위와 조립

- 조향 스토퍼는 좌우 안쪽 50°에서 닿는다. 타이어와 섀시의 CAD 최소 여유는 1.075 mm다. 타이로드의 핀 중심 구멍은 바닥 2.70 mm가 남는 블라인드 홀이다. [PWM과 조향표](steering/README.md)
- 전방 카메라는 SMG IMX219 160° 8MP 두 대다. PCB 25×24 mm, 홀 피치 21×13.5 mm, 차체 홀 Ø2.4 mm를 적용했다. [보강한 판](cover/RC-Camera.png)은 2.83 mm이고 M2 볼트 자리와 고정턱 접촉부는 1.33 mm를 유지한다. 양쪽 대각 지지부와 나사 사이의 세로 보강부 두께는 7.00 mm다. 양쪽 카메라에 4개씩 총 8개를 쓰고 [중앙 예비 홀 4개와 너트 받침](cover/RC-Center.png)은 없애고 해제 버튼과 양옆 정렬 홈을 남겼다. 볼트는 앞에서 조인다. 카메라 아래의 삼각 구멍 4곳을 닫아 지지 기둥에서 나사 사이까지 연결했다. [전면 버튼과 접합부 단면](steering/steering-stop-sections.png)
- 후방은 IMX577 B0488과 M2×6 나사 두 개를 사용한다. 전방 FFC 두 개는 300 mm 배치 기준이며 접점 방향과 핀맵은 실물 확인이 필요하다.
- ElectroCookie 푸시인 쉴드와 CH254의 실차 결선은 [회로도](single-battery-wiring.png)를 따른다.
- [FDM 설계 원칙](design/fdm-principles.md) · [검수 절차](design/fdm-validation.md)

## BISON 커버와 배선 정리

[커버 고정 위치 확대](cover/RC-Bison-Locks.png) · [변경 전후](cover/RC-Bison-Compare.png) · [커버 STEP](print/STEP/RC_Bison_Pickup_v8.stp) · [커버 STL](print/STL/RC_Bison_Pickup_v8.stl)

[선별 3D 경로](https://noritools.com/embedded-ai-ta/harness) · [단자와 중심선 길이](RC-wiring.csv) · [오프라인 3D](https://github.com/IRCVLab/ventuno-q-rc-car/releases/latest/download/RC-Harness.html)

커버와 앞뒤 범퍼를 한 덩어리로 출력한다. 외장 크기는 길이 249.3 × 폭 170.0 × 높이 101.4 mm다. 커버 최하단은 지면에서 61.6 mm 위에 있다. 운전석 형상을 유지하며 지붕을 7 mm 내려 지면부터 163 mm가 됐다. 전방 카메라는 Ø29.90 mm 원형 개구 안에 있고 테두리 외경은 36.4 mm다. 열린 적재함의 길이는 67.6 mm, 양쪽 레일 사이의 중앙 폭은 120.4 mm다. 전후로 갈수록 레일 뿌리가 넓어진다. 옆창 아래와 바퀴 사이는 열려 있다.

| 플레이트 | P1S | P2S |
| --- | --- | --- |
| 커버 1개 · PLA | [P1S 배치용 3MF](print/3MF/P1S/RC_Bison_Cover_P1S_v8.3mf) · [검수용 슬라이스](print/GCODE/P1S/RC_Bison_Cover_P1S_v8.gcode.3mf) | [P2S 파란색 배치용 3MF](print/3MF/P2S/RC_Bison_Cover_P2S_v8.3mf) · [검수용 슬라이스](print/GCODE/P2S/RC_Bison_Cover_P2S_v8.gcode.3mf) |
| 검정 옆창 두 개 · PLA | [P1S 옆창](print/3MF/P1S/RC_Bison_Glass_P1S_v1.3mf) · [검수용 슬라이스](print/GCODE/P1S/RC_Bison_Glass_P1S_v1.gcode.3mf) | [P2S 옆창](print/3MF/P2S/RC_Bison_Glass_P2S_v1.3mf) · [검수용 슬라이스](print/GCODE/P2S/RC_Bison_Glass_P2S_v1.gcode.3mf) |

[커버 상세 3D](cover/RC-Pickup.png)에서 원형 카메라, 4단 그릴과 보조등 테두리, 리본선을 덮는 보닛, 도어 손잡이, 후미등과 테일게이트 형상을 볼 수 있다. 모두 커버와 한 몸이다. 지붕 화살표를 메우고 뒷창 아래 가로대를 4.3 mm에서 10.3 mm로 높였다. 중앙 밑단 폭은 1.65 mm에서 6.85 mm로 늘렸다. 53.3° 경사로 가로대와 밑단을 연결하고 하부에 리본이 지나가는 공간을 확보했다. 가로대 아래 리본의 최소 간격은 3.45 mm, 전체 커버와 리본의 최소 간격은 1.05 mm다. 적재함 양쪽 레일은 높이 6.4 mm, 중앙부 폭 4.8 mm다.

**[검정 옆창 조립도](cover/RC-Windows.png)** · 커버 v8과 별도로 좌우 한 쌍을 바깥면이 베드에 닿게 출력한다. P1S 10.39 g, P2S 10.30 g이다. 안쪽 스프링 아래 1 mm 틈에 약 35 mm 길이의 브리지가 있다. 처짐으로 붙지 않았는지 세 곳을 살짝 눌러 복귀를 확인한다. 붙은 상태로 밀어 넣으면 걸쇠가 부러질 수 있다.

커버를 벗긴 상태에서 창의 긴 경사를 앞바퀴 쪽으로 맞춘다. 안쪽 창틀을 받치고 바깥에서 위 한 곳과 아래 두 곳을 고르게 눌러 세 턱이 모두 안쪽 모서리를 넘었는지 본다. 턱의 걸림은 0.50 mm, 깊이 여유는 0.15 mm다. 외부 해제부가 없는 일회 조립용이며 실물 이탈 하중은 측정 전이다. 그 다음 커버를 섀시에 끼운다.

**커버와 옆창은 편집용 3MF와 검수용 슬라이스를 함께 제공한다.** 커버는 지붕이 베드에 닿는다. 기본 벽 2겹, 앞판 5겹, 뒤 걸쇠 8겹, 창 기둥 보강부 3겹이다. 뒷창 윗선을 6 mm 낮추고 창틀과 양쪽 기둥을 지붕 안쪽까지 이어 보강했다. 뒷창 위 양 모서리는 R8, 앞유리 위 양 모서리는 R6으로 연결했다. 뒤 고리와 가이드, 뒷유리 양쪽 기둥, 앞판과 손잡이 뿌리를 보강했다. 검수 슬라이스는 서포트 포함 P1S 248.28 g · 10시간 40분, P2S 248.81 g · 10시간 51분이다.

## 장착과 분리

1. 배터리를 분리한다. 메인보드를 얹기 전에 MDD3A 기판 앞쪽을 먼저 끼운다. 뒤 구멍을 위치 핀에 맞춰 양쪽 가장자리를 눌러 잠근다. 분리 시 커버를 벗기고 양쪽 탭을 바깥으로 밀어 기판 뒤부터 든다. 서보선 세 가닥은 서보 고정 전에 하부 통로에서 오른쪽 출구로 올린다. 메인보드를 얹기 전에 배선한다. Ø1.05 mm 인코더선과 Ø1.25 mm 제어선은 4.0 mm 곡면 입구를 따라 한 가닥씩 넣는다. 선 한 가닥은 목보다 가늘어 개별 고리에서 빠질 수 있다. 오른쪽에만 측면 고리가 있다. 측면과 후륜의 1.5 mm 목에 굵은 선을 밀어 넣지 않는다.
2. 왼쪽 인코더선 4가닥은 후륜 지지대를 지나 보드 아래에서 실드 쪽으로 올린다. J8 전원선 2가닥은 왼쪽 후륜 고리에 넣고 VB±에 연결한다. 오른쪽 인코더선과 드라이버 제어선은 오른쪽 후륜과 측면 고리 두 곳으로 보낸다. 모터 출력선은 뒤쪽 단자로 직결한다.
3. **XT60 → J5 전원선**은 커버를 벗기고 배터리를 분리한 채 작업한다. 보드를 얹기 전에 가로대 왼쪽 끝에서 10 mm 안쪽의 고리에 Ø2.4 mm 빨강선과 검정선을 한 가닥씩 위에서 눌러 넣는다. 보드를 고정하고 검은 공통 피복을 뒤에서 위로 돌린다. J5 플러그를 연결하고 피복의 곧은 부분을 J5 고리에 위에서 눌러 넣는다. 턱이 닫히고 양끝에 당김이 없는지 확인한다. 플러그를 뺄 때는 피복부터 풀어 준다. 팩은 오른쪽 탭을 누른 채 오른쪽에서 넣는다. 전선을 타이어와 조향부에서 떼고 좌우 끝까지 확인한다. CSV의 중심선 길이에는 단자 여유가 빠져 있다. 두 극에 표시된 검은 피복 232.7 mm는 같은 구간이다. 모델은 피복 외경 6 mm, 중심선 굽힘 반경 12 mm를 가정했다. 실물 선의 길이와 굽힘 허용치, 고정력은 확인해야 한다.
4. 전방 카메라 리본 두 가닥의 윗부분을 높이 121.2 mm에 맞춰 라우팅한다. 이 경로의 커버 여유는 최소 1.05 mm다. 남는 리본이 위로 솟거나 눌리지 않도록 확인한다.
5. **장착**할 때 커버를 결합 위치보다 약 10 mm 앞으로 두고 약 5 mm 높게 내린다. 렌즈 두 개를 원형 개구에 맞춰 뒤로 약 5.5 mm 민다. 뒤를 먼저 내리면서 앞은 약 7 mm 든 채 두 고리를 받침 밑으로 약 2.6 mm 밀어 넣는다. 남은 약 1.6 mm를 뒤로 밀면서 앞을 내리면 경사가 버튼을 안쪽으로 민다. 버튼이 복귀하고 세 곳 모두 걸렸는지 확인한다. 뒤만 아래로 누르면 잠기지 않는다.
6. **분리**할 때 전원을 끄고 외부 케이블을 뺀다. 섀시를 받치고 중앙 버튼을 약 2.2 mm 누른 채 앞을 약 7 mm 들어 앞으로 약 1.6 mm 민다. 그 상태로 약 2.6 mm 더 밀어 뒤 고리를 뺀다. 버튼을 놓고 뒤를 들어 수평으로 맞춘 뒤 앞으로 약 5.5 mm 밀어 렌즈가 빠지면 수직으로 들어 올린다.

앞 버튼 탄성판의 기본 폭은 20.4 mm다. 하부를 26.8 mm로 넓히고 앞면을 최대 0.8 mm 두껍게 했다. 윗부분 두께는 2.5 mm다. 걸림 높이에서 아래쪽 가로대까지 72.46 mm다. 아래 경사판을 좌우 기둥 끝까지 연장해 버튼 뿌리와 연결했다. 버튼을 2.2 mm 누르는 힘은 국부 탄성 해석에서 약 7.72 N이다. 하부 폭을 넓히면서 누를 때 뿌리에 걸리는 응력이 증가했으므로 반복 내구성은 실물로 확인해야 한다. 좌우 정지면은 5.26 mm 높이에 0.305 mm 경사를 줬다. 이 부위에는 벽 8겹을 지정했다. 앞 걸림턱은 위로 당길 때 안쪽으로 미끄러져 풀리는 것을 줄이도록 역경사를 줬다. 수평 투영 겹침은 앞 29.2 × 1.80 = 52.56 mm², 뒤 한 곳당 11.4 × 3.40 = 38.76 mm²다. 뒤 턱 끝 두께는 4.15 mm이고 배선 옆 세로부는 5.0 mm다. 섀시 뒤 받침에는 벽 9겹을 지정했다. 앞 버튼 입구 폭은 28.4 mm다. 앞 버튼의 해제 이동 목표는 2.20 mm다. 정지턱의 기준 간격은 2.40 mm다. 탄성판의 변형을 적용한 조립 모델에서는 2.35~2.36 mm에서 처음 닿는다. 스토퍼까지 세게 밀지 않는다. 위아래 유격은 앞 0.64 mm, 뒤 0.35 mm로 뒤가 먼저 걸린다.

면적은 CAD의 겹침 기준이며 실제 접촉 면적과 다를 수 있다. 하부 질량 추정 상한은 약 1.969 kg이다. 해석에는 하부 2.00 kg에 해당하는 정하중 19.62 N을 썼다. 인쇄 방향, 층간 접착, 반복 사용에 따른 유지력은 실물로 확인해야 한다. 체결 후 세 곳이 걸렸는지 지지대 위에서 확인한다. 서포트를 떼고 앞턱과 뒤 고리의 접촉면이 처지거나 들뜨지 않았는지 확인한다. 걸림턱이나 스프링에 균열이 있거나 버튼이 복귀하지 않으면 사용을 중단한다. 실물 검증 전에는 섀시를 받쳐 운반한다.
