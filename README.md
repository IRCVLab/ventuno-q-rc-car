# VENTUNO Q RC카

**1.0.16 배선** · 드라이버 제어 단자를 앞에서 뒤로 따라가면 M1A → D6(흰색), M1B → D5(빨강), M2A → D4(흰색), M2B → D3(빨강)다. A는 방향, B는 PWM이다. 5VO는 비워 두고 신호 GND는 유지한다. 모터 출력 단자는 바꾸지 않는다. 이전 기록지의 D5는 당시 오른쪽 신호이며 지금은 왼쪽이다. 새 배선과 펌웨어를 함께 적용한 뒤 구동한다. 보드에서 읽기 전용 명령 rc_motor_pins의 응답은 6,5,4,3이다.

<!-- rc-parts -->
**[CAD 조립 확인](hardware/README.md#부품별-버전)** · 섀시 v10 · 왼쪽 너클 v4 · 오른쪽 너클 v4 · 타이로드 v3 · 푸시로드 v3 · 서보 혼 v9 · 커버 v8 · 왼쪽 옆창 v1 · 오른쪽 옆창 v1
<!-- /rc-parts -->

**[BISON 49](https://github.com/IRCVLab/ventuno-q-rc-car/releases/tag/rc-v1.0.49)** · [동봉 원형 혼 조립도](hardware/cover/RC-Servo-Spline.png) · MG996R 축에는 동봉 혼을 끼운다. 혼 쪽 R12, 핀 쪽 R6인 어댑터 v9를 M1.6×5 나사와 너트 3쌍으로 원판에 고정한다. 푸시로드 v3를 재사용할 수 있다. [조립 조건과 추가 나사](hardware/README.md#원형-혼-조립) · [P1S 교체용 2종](https://github.com/IRCVLab/ventuno-q-rc-car/releases/download/rc-v1.0.49/RC-Horn-v9-Push-v3-P1S.3mf) · [P2S 교체용 2종](https://github.com/IRCVLab/ventuno-q-rc-car/releases/download/rc-v1.0.49/RC-Horn-v9-Push-v3-P2S.3mf)

**최대 안쪽 앞바퀴 50.00° · 바깥쪽 29.60° · 전방 SMG IMX219 160° 두 대 · 3S 배터리 한 팩**

다른 PC와 새 세션은 [main](https://github.com/IRCVLab/ventuno-q-rc-car/tree/main) 및 [최신 릴리스](https://github.com/IRCVLab/ventuno-q-rc-car/releases/latest)에서 시작한다.

[벤투노 미러링·실차 복원](setup/ventuno/README.md) · [Android FPV](#android-fpv) · [설계·출력 ZIP](https://github.com/IRCVLab/ventuno-q-rc-car/releases/latest/download/RC-design-current.zip) · [자동 보정 지원 보드 설치 1.0.16](https://github.com/IRCVLab/ventuno-q-rc-car/releases/tag/fpv-v1.0.13) · [실사 회로도](hardware/single-battery-wiring.png) · [차량 제원](hardware/vehicle-spec.md) · [부품표](hardware/bom.csv)

| 작업 | 파일과 확인 사항 |
| --- | --- |
| [일체형 외장 네 방향](hardware/cover/RC-Bison.png) | **[XT60과 DC 케이블 고리](hardware/cover/RC-Cable-Clips.png)는 섀시와 한 몸이다. 커버 v8은 창문 기둥과 적재함, 앞 걸쇠 주변을 보강했다. 실물 유지 하중은 측정 전이다.** 앞뒤 범퍼가 커버 한 개에 포함된다. [커버 고정 위치](hardware/cover/RC-Bison-Locks.png)에서 앞 버튼과 뒤 고리 두 곳을 확인할 수 있다. |
| [픽업 커버 상세](hardware/cover/RC-Pickup.png) | 앞뒤 범퍼 일체형 커버에 평지붕, 뒷창 보강벽과 좌우 적재함 레일을 적용했다. [P2S 파란 PLA](hardware/print/3MF/P2S/RC_Bison_Cover_P2S_v8.3mf) · [P1S PLA](hardware/print/3MF/P1S/RC_Bison_Cover_P1S_v8.3mf) · [조립과 출력](hardware/README.md). 커버는 편집용 3MF와 검수용 슬라이스를 함께 제공한다. |
| [조향·회전 경로](hardware/steering/README.md) | 안쪽 50.00° · 바깥쪽 29.60° · 앞타이어 외곽 회전직경 약 690 mm. [코너 하중과 궤적](https://noritools.com/embedded-ai-ta/corner-load) |
| [검정 옆창 조립](hardware/cover/RC-Windows.png) | [왼쪽·오른쪽 옆창 한 판](hardware/README.md#출력-파일) · [앞판 보강](hardware/cover/RC-Camera.png) · [가운데 네 구멍 삭제](hardware/cover/RC-Center.png) · [푸시로드](hardware/cover/RC-Pushrod-Mirror.png) |
| [앞 버튼 뿌리와 경사판 변경 전후](hardware/cover/RC-Bison-Compare.png) | [커버 분리 3D 파일](https://github.com/IRCVLab/ventuno-q-rc-car/releases/latest/download/RC-BISON.html) · [배선 경로 3D](https://github.com/IRCVLab/ventuno-q-rc-car/releases/latest/download/RC-Harness.html) · [배선 길이](hardware/RC-wiring.csv) |
| [50° 섀시 및 조향 한 판](hardware/README.md#출력-파일) | P1S 273.05 g · 10시간 5분 38초 · P2S 272.95 g · 10시간 13분 17초 |
| 조향 교체 | 50° 스토퍼가 있는 섀시, 12 mm 혼, 새 타이로드와 같은 버전의 펌웨어를 사용한다. 구형 링크에 새 PWM을 적용하지 않는다. |
| 조립 모델 열기 | 설계 ZIP 전체를 풀고 CATIA/RC_MG996R_v1_Bison50.CATProduct를 연다. [전체 STEP](hardware/RC_MG996R_v1_Bison50.stp) · [3D 사이트](https://noritools.com/embedded-ai-ta) |
| 배선 및 동작 확인 | [핀 배치](#차량과-회로)와 [조향각·PWM 보정](hardware/steering/README.md)을 확인한다. 보드 앱과 회로도를 같은 판본으로 사용한다. |
| 모형 교차로 제작 | [가로 4등 조립·사용법](hardware/traffic-signal-light43/사용법.md) · [회로도](hardware/traffic-signal-light43/그림/wiring.png) · [Arduino Uno 코드](hardware/traffic-signal-light43/traffic_signal/traffic_signal.ino) · [신호등 v1.35.1 ZIP](https://github.com/IRCVLab/ventuno-q-rc-car/releases/download/signal-v1.35.1/traffic-signal-light43.zip) |

## 벤투노 미러링 · 실차 전체 복원

[**Windows 미러링 1.1.0 다운로드**](https://github.com/IRCVLab/ventuno-q-rc-car/releases/download/ventuno-mirror-v1.1.0/VentunoMirror.exe) · [**실차 설치 ZIP**](https://github.com/IRCVLab/ventuno-q-rc-car/releases/download/fpv-v1.0.13/VentunoQ-Setup-1.0.16.zip) · [보드와 PC 설치 방법](setup/ventuno/README.md) · [미러링 소스](windows/ventuno-mirror)

**다른 PC에서 기존 차량 화면 열기** — Windows 11 x64 PC를 보드와 같은 공유기에 연결하고 위의 `VentunoMirror.exe`를 실행한다. **연결**을 누르고 보드의 SSH 지문을 대조한 뒤 처음 한 번만 보드 계정 비밀번호를 입력한다. 다음부터는 앱을 열면 바로 연결된다. 화면 안을 클릭하면 키보드와 마우스로 조작할 수 있다. [연결 설정과 문제 해결](setup/ventuno/README.md#2-windows-pc에서-미러링)

새 VENTUNO Q의 Codex에 아래 문장을 전달한다.

> https://github.com/IRCVLab/ventuno-q-rc-car 의 main에서 setup/ventuno/README.md를 읽고 이 차량의 설정을 복원해 줘. 기존 앱과 모터 전원 분리를 확인한 뒤 설치하고 --verify까지 실행해 줘. 주행 명령은 보내지 마.

HDMI 없이 PC 창에서 키보드와 마우스로 보드를 조작할 수 있다. 실차 복원에는 Arduino 기본 앱, 휴대폰 Wi-Fi·블루투스 조종, 화면 공유, 자동 로그인, Codex 자동 시작, 무선 절전 해제가 포함된다. 두 보드 앱 모두 50° 기구 전용이다.

[실차 설치 1.0.16](https://github.com/IRCVLab/ventuno-q-rc-car/releases/tag/fpv-v1.0.13)의 [키보드 페이지](setup/ventuno/car/python/keyboard.html)에서 정지 중 **전진 출력 0~100%**를 1%씩 조절한다. 기본값은 30%다. 설정은 브라우저에 저장되고 W 또는 ↑를 누르면 적용된다. [50° 차량의 STM32 펌웨어](setup/ventuno/car/sketch/sketch.ino)는 키보드 직진 최대 255/255, 휴대폰 직진 최대 60%(153/255), 후진과 큰 조향 최대 30%(76/255)를 적용한다. 제한은 모터 PWM에 적용한다. 중립·방향 전환·통신 시간 초과 시 구동은 즉시 끊는다. **바퀴를 띄우고 직진을 시험하던 중 저출력에서도 보드 연결이 끊겼다.** [제어 범위와 시험 조건](setup/ventuno/README.md#휴대폰-가속과-조향)

[**실차 주행 기록지 · 2026-12-20**](RC카_실차_주행_기록지.md) · 배포 후 키보드 전진 100%가 세 차례 관측됐고 주행 중 재부팅은 없었다. 멀티미터로 찾은 D5 단자 접촉 불량과 복구 전후 엔코더, 조향 시 전압, [측정 로그 ZIP](measurements/2026-12-20/drive-logs.zip)을 함께 기록했다.

50° 설치판은 전진 직진 중 엔코더에서 앞서는 뒷바퀴의 출력을 자동으로 줄인다. [보정 범위와 시험 결과](setup/ventuno/README.md#전진-직진-보정)

실차 설치 1.0.16는 보드 입력 전압을 정지 중에도 약 0.2초마다 읽는다. 구동·조향 중에는 출발 전 기준 전압, 구간 최저 전압과 최대 하락폭을 매 표본에 함께 저장한다. 좌우 후륜 엔코더 누적값·변화량과 출력 명령, 휴대폰 입력, STM32 응답, 카메라 상태, 보드 입력 전압·전류와 시스템 상태를 기록한다. 보드 재부팅 시 직전 기록을 보관하고 PC가 재연결되면 빠진 구간을 복구한다. [기록 위치와 해석](setup/ventuno/README.md#주행-장애-기록)

## Android FPV

[Android APK](https://github.com/IRCVLab/ventuno-q-rc-car/releases/download/fpv-v1.0.13/VENTUNO-FPV-10013.apk) · [자동 보정 지원 보드 설치 1.0.16](https://github.com/IRCVLab/ventuno-q-rc-car/releases/tag/fpv-v1.0.13)

**주행 모드** · 첫 화면의 **앱 조종**은 두 레버로 운전한다. **AI 에이전트**는 전방 왼쪽 카메라와 작동 버튼을 표시하며 처음에는 꺼져 있다. NPU 모델과 로컬 추론 서비스가 설치된 차량은 PC 없이 SEG와 주행 추론을 처리한다. 모델 가중치는 설치 ZIP에 포함되지 않는다. 주행 구역과 조향 장치를 확인한 뒤 켠다. 앱을 벗어나거나 연결이 끊기면 중립으로 돌아간다. 재연결 후에는 직접 다시 켜야 한다.

**자동 보정** · 평평하고 무늬가 있는 바닥에서 앞뒤와 양옆의 공간을 확보한 뒤 **자동 보정 → 차량 연결 → 자동 보정 시작**을 누른다. 차가 짧게 왕복하며 보드가 전방 카메라와 엔코더로 직진 오차를 측정한다. 직진이 연속으로 확인되면 서보 중립과 카메라 방향을 저장한다. **즉시 정지**로 중단할 수 있다. 바퀴가 걸려 있으면 구동 전원을 분리한 뒤 조향부를 확인한다.

**차량 연결** · Android 10 이상에서는 모드를 선택하고 화면 가운데 **차량 연결**을 한 번 누른다. 앱이 저장된 차량의 **VENTUNO-Q-XXXXXX** Wi-Fi로 연결을 요청한다. 다른 공유기에 연결돼 있거나 모바일 데이터를 쓰고 있어도 된다. 연결이 끝나면 버튼은 사라지고 원본 비율로 영상이 나온다.

**첫 등록** · [실차 복원 1.0.16](setup/ventuno/README.md) 구성을 사용한다. 처음에는 블루투스에서 **ventunoq**와 페어링하고 Android의 주변 기기 및 Wi-Fi 연결 요청을 허용한다. Wi-Fi가 꺼져 있으면 앱이 여는 시스템 패널에서 켠다. 차량 IP와 비밀번호는 입력하지 않는다. 등록 후에는 저장된 차량을 직접 요청하므로 평소 블루투스가 꺼져 있어도 된다. 보드의 공개망은 인터넷을 제공하지 않는다.

다른 경로로 이미 조종 중일 때는 **☰ → 차량 전용 Wi-Fi 연결**로 전환한다. 전용망 연결을 직접 요청한 경우에는 블루투스 조종으로 넘어가지 않는다. 앱을 벗어나거나 연결을 해제하면 조종을 중단한다. 다시 연결할 때는 레버를 중립에서 시작한다.

**주행 전 확인** · MDD3A 입력은 [제조사 사양상 4~16 V](https://www.cytron.io/c-motor-driver/c-stepper-driver/p-3amp-4v-16v-dc-motor-driver-2-channels)다. J8을 드라이버에 연결한 구성에는 24 V를 인가하지 않는다. 전원을 분리한 상태에서 배선을 확인한다.

가로 화면에 카메라 프레임 전체를 원본 비율로 표시한다. 기본 배치에서 왼쪽 세로 레버는 전진·후진, 오른쪽 가로 레버는 좌우 방향을 조작한다. 레버를 민 만큼 출력과 방향이 바뀌고 손을 떼면 중립으로 돌아간다. 회전 안쪽 후륜은 조향량에 따라 감속해 최대 조향에서 바깥쪽 PWM의 약 40.5%를 쓴다. STM32는 유효 명령을 300 ms 동안 받지 못하면 구동을 멈추고 조향을 중립으로 돌린다.

![Android FPV 주행 화면](android/screenshots/drive.png)

Android 에뮬레이터에서 주행 화면을 캡처했다. 화면 중앙의 카메라 영상에는 프로젝트의 사거리 시뮬레이션 장면을 입력했다.

왼쪽 위 점 옆의 숫자는 조종 명령을 보내고 차량의 확인 응답을 받기까지 걸린 왕복 시간이다. 초록은 안정, 주황은 연결 중이거나 응답 지연(120 ms 이상), 빨강은 미연결 또는 차량 응답 없음(300 ms 이상)이다.

![Android FPV 설정 화면](android/screenshots/settings.png)

오른쪽 위 **☰**에서 차량 연결·해제, 정지, 카메라 상태를 확인하고 레버 위치, 최대 구동 출력, 카메라, 연결별 영상 화질을 바꾼다. 설정을 여는 동안 구동과 방향 입력은 중립으로 유지된다.

| 연결 | 기본 화질 | 화질 상한 | 연결 방법 |
| --- | --- | --- | --- |
| 블루투스 | 160×90 · 10 fps 목표 | 320×180 · 5 fps 목표 | 휴대폰에서 ventunoq를 한 번 선택 |
| Wi-Fi | 640×360 · 15 fps 목표 | 960×540 · 15 fps 목표 | 같은 Wi-Fi에서 앱을 열면 자동 검색 |

**카메라 포트** · CAMERA0 왼쪽 전방 · CAMERA1 후방 · CAMERA2 오른쪽 전방

### 기본 보드 앱 설치와 공유기 연결

아래 기본 보드 ZIP은 공유기와 블루투스용이다. 전용 Wi-Fi, 급조향 시 출력 제한, 주행 기록과 PC 미러링을 함께 쓰려면 [실차 복원](setup/ventuno/README.md)을 사용한다.

1. Android 8 이상 휴대폰에 APK를 설치한다.
2. XT60을 분리하고 후륜 두 모터의 구동선을 빼 둔다. VENTUNO Q에서 보드 ZIP을 새 폴더에 풀고 이전 조종 앱을 종료한다. ZIP을 푼 폴더에서 아래 명령을 실행한다. 카메라에는 [VENTUNO Q IMX577 드라이버와 GStreamer 설정](https://docs.arduino.cc/tutorials/ventuno-q/mipi-csi-camera/)이 필요하다.

```sh
arduino-app-cli app start "$PWD"
sh board/install.sh
fpv_dir="${XDG_DATA_HOME:-$HOME/.local/share}/ventuno-fpv"
"$fpv_dir/venv/bin/python" board/fpv.py --wifi "$fpv_dir/wifi" --open-phones
```

3. 위 명령의 `--open-phones`를 사용하면 **같은 Wi-Fi의 다른 사람이나 근처에서 블루투스로 페어링한 사람도 조종할 수 있다.** 한 번에 한 폰만 연결된다. 개인용 네트워크에서 사용하고, 차량을 쓰지 않을 때는 모터 전원을 분리한다.
   - **Wi-Fi** · 앱 1.0.9 이상과 이 버전의 보드 프로그램이 필요하다. 휴대폰과 보드가 같은 무선망에 있어야 한다. 공유기의 기기 간 통신 차단이 켜져 있으면 검색되지 않을 수 있다. 폰에서 Wi-Fi가 꺼져 있으면 왼쪽 위 점을 누르고 열리는 Wi-Fi 창에서 켠다.
   - **블루투스** · 처음 한 번 휴대폰 블루투스 설정에서 **ventunoq**를 선택한다. 보드에서 따로 승인할 필요가 없다. 앱에서 **☰ → 연결 방식 → 블루투스만 → 차량 연결**을 누른다. 자동 모드에서도 Wi-Fi 검색 실패 시 차량 연결을 누르면 페어링된 차량을 찾는다.
   - 설정을 열면 조종 입력이 중립으로 돌아간다. 주행 중 연결이 끊기면 사용자가 다시 연결할 때까지 정지한다. 자동 승인과 Wi-Fi 검색을 끄려면 보드 실행 명령에서 `--open-phones`를 뺀다.

4. 모터 구동선을 분리한 상태로 MDD3A의 M1A·M1B·M2A·M2B 입력이 GND 대비 각각 0 V인지 확인한다. 전원을 끄고 모터선을 연결한 뒤 바퀴를 띄워 구동 방향·조향 중립·정지를 확인한다.

### 앱 업데이트

**설정 → 업데이트 설치 허용**에서 Android 설치 권한을 켠다. 자동 업데이트를 켜 두면 주행 모드를 열었을 때 차량 연결이 없는 상태에서 GitHub의 새 서명 APK를 확인한다. **업데이트 확인**으로 바로 확인할 수도 있다.

[최대각·회전 궤적·PWM 보정](hardware/steering/README.md) · [서보 혼 각도 → 좌우 앞바퀴각 LUT](hardware/steering/wheel-angles.csv) · [변경 전후 3D 비교](https://github.com/IRCVLab/ventuno-q-rc-car/releases/latest/download/RC-Bison-Compare.png)

## 키보드 주행

**50° 실차용 설치판**는 보드에서 `http://localhost:8765/`를 열고 **전진 출력**을 조절한다. [실차 키보드 사용법](setup/ventuno/README.md#3-휴대폰과-키보드)을 참고한다.

App Lab에서 [자동 보정 지원 보드 설치 1.0.16](https://github.com/IRCVLab/ventuno-q-rc-car/releases/tag/fpv-v1.0.13)을 가져오면 키보드 주행도 사용할 수 있다. Git으로 실행할 때는 아래 명령을 사용한다.

```sh
git clone --depth 1 --filter=blob:none --sparse https://github.com/IRCVLab/ventuno-q-rc-car.git
cd ventuno-q-rc-car
git sparse-checkout set python sketch tools hardware/steering
arduino-app-cli app start "$PWD"
```

1. 바퀴를 띄우고 [회로도](#차량과-회로)의 핀과 전원 연결을 확인한다.
2. App Lab 콘솔이나 `arduino-app-cli app logs "$PWD" --follow`에서 조종 코드를 확인한다.
3. 같은 신뢰 네트워크의 PC에서 `http://<보드-IP>:8765`를 열어 코드를 입력한다. 보드에서는 `http://localhost:8765`를 쓴다.

| 입력 | 동작 |
| --- | --- |
| `W` / `S` 또는 `↑` / `↓` | 누르고 있는 동안 전진 / 후진 |
| `A` / `D` 또는 `←` / `→` | 누른 즉시 좌 / 우 최대 조향 (안쪽 50° 목표) |
| 조향 키 + `E` / `Q` | 보드에 설정한 끝점 안에서 조향 폭 20 µs 늘림 / 줄임. W/S는 계속 사용 가능 |
| `Space` | 구동 정지, 조향 중립 |
| `Esc` | 정지 및 조종 해제 |

A/D와 좌우 방향키는 안쪽 바퀴의 CAD 목표 ±50°를 요청한다. W/S와 함께 누르면 회전 안쪽 후륜 PWM은 바깥쪽의 약 40.5%로 내려간다. 기본 펄스는 좌 2127 · 중립 1500 · 우 848 µs다. 조립 후 바퀴를 띄우고 중립과 방향, 스토퍼 직전의 끝점을 보정한다.

기본 50° 보드 앱의 테스트 듀티는 약 30%이며 출발 때 서서히 올린다. 탭이 포커스를 잃으면 조종을 해제한다. STM32는 유효 명령이 300ms 동안 없으면 구동을 멈추고 조향을 중립으로 돌린다. 조종 코드는 앱을 시작할 때마다 새로 발급된다.

[STM32 스케치](sketch/sketch.ino)에서 모터 방향은 `kLeftDriveSign`과 `kRightDriveSign`, 엔코더 부호는 `kLeftEncoderSign`과 `kRightEncoderSign`으로 조정한다. [Python 서버](python/main.py)가 [조종 화면](python/keyboard.html)과 STM32를 연결해 양쪽 엔코더 누적값을 표시한다. 두 후륜 모두 A선 양쪽 에지에서 B선 상태로 방향을 읽는다(전기적 한 주기에 2카운트). 전원 버튼과 인터럽트 번호가 겹치는 D13은 입력으로만 쓴다.

Git으로 설치한 경우 `git pull --ff-only`로 갱신하고 `arduino-app-cli app restart "$PWD"`로 재시작한다. [Arduino App CLI](https://docs.arduino.cc/software/app-lab/cli/cli)

## 차량과 회로

**DXF 3S 배터리 1팩**으로 VENTUNO Q와 후륜 모터 두 개를 함께 구동하는 시험 배선이다. [회로도 SVG](hardware/single-battery-wiring.svg) · [고해상도 PNG](hardware/single-battery-wiring.png) · [부품표](hardware/bom.csv)

[![색으로 표시한 쉴드 단자마다 선이 나온 부품과 핀, 선 색을 표시한 RC카 실사 회로도](hardware/single-battery-wiring.png)](hardware/single-battery-wiring.png)

| 출발점 | 연결점 |
| --- | --- |
| DXF 3S 5250 mAh, 공칭 11.1 V, 완충 12.6 V | XT60 → DC 케이블 → VENTUNO Q J5 잭. 중앙 +, 외통 − |
| J8/1 VIN · J8/2 GND | MDD3A VB+ · VB− |
| 쉴드 GND | MDD3A 신호 GND · 실차 노랑. 5VO는 비워 둔다. |
| 쉴드 D6 / D5 | MDD3A M1A 방향 흰색 / M1B PWM 빨강 |
| 쉴드 D4 / D3 | MDD3A M2A 방향 흰색 / M2B PWM 빨강 |
| 쉴드 D9 / 5 V / GND | 실차 MG996R 노랑 신호 / 빨강 전원 / 갈색 접지 |
| D10 / D11 | 왼쪽 엔코더 A / B |
| D12 / D13 | 오른쪽 엔코더 A / B |
| UNO 3.3 V / GND | 양쪽 엔코더 파랑 전원 / 검정 접지 |

**한쪽이 전진 시 급가속하고 후진 시 멈출 때** 주행을 중지한다. 오른쪽은 D3 → M2B 빨강 PWM 신호선과 D4 → M2A 흰색 방향선의 접촉과 단선 여부를 먼저 확인한다. 전원을 모두 분리한 상태에서 검사한다. 보드 출력이 정상이어도 드라이버 입력 연결과 동작은 별도로 확인해야 한다.

**전원 확인** — [J5와 J8은 보드 안에서 연결된다](https://docs.arduino.cc/resources/schematics/ABX00181-schematics.pdf#page=50). J8은 전원 입력 단자이며, 모터 전원을 꺼내 쓰는 이 구성의 허용 전류는 별도로 확인되지 않았다. 보드를 꺼도 J8에 전압이 남으므로 배선 작업 전 XT60을 분리한다.

[Arduino 전원 사양](https://docs.arduino.cc/tutorials/ventuno-q/user-manual/)에서 J5 입력은 최대 5 A, UNO 5 V 출력은 합계 2.8 A다. 3S 팩의 공칭 전압은 권장 12 V보다 낮다. 실차 부하 시험 전에는 전류 제한 전원으로 무부하 동작부터 확인하고, 출발과 조향이 겹칠 때 J5 총전류와 5 V 전압 강하를 측정한다.

**전원 인가 후 한쪽 모터가 돌면** XT60을 분리한다. 전원이 빠진 상태에서 D6↔M1A, D5↔M1B, D4↔M2A, D3↔M2B와 쉴드 GND↔MDD3A GND의 도통을 확인한다. 색이 반복되므로 각 선의 양끝을 확인한다. [현재 스케치](sketch/sketch.ino)는 부팅과 정지에서 네 제어 입력을 LOW로 구동한다.

보드에 [설계·출력 파일](hardware/README.md)도 받으려면 `git sparse-checkout add hardware`를 실행한다. 카메라 모델과 포트는 [차량 제원](hardware/vehicle-spec.md#전원과-카메라)에서 확인한다.

[Arduino App Lab 사용법](https://docs.arduino.cc/software/app-lab/apps/manage-apps) · [VENTUNO Q MCU 핀 제어](https://docs.arduino.cc/tutorials/ventuno-q/mcu-examples/) · [Cytron MDD3A](https://www.cytron.io/p-3amp-4v-16v-dc-motor-driver-2-channels)
