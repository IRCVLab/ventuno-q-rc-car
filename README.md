# 임베디드 AI TA

## Arduino Uno 모형 도로 신호등

800 mm 교차로에 설치하는 가로형 직진·좌회전등과 세로형 우회전등입니다. 베이스에 Arduino Uno와 강철 추, 9 V 배터리를 넣습니다. 출력 스냅핀과 해제 탭으로 조립하고 수리할 수 있습니다. [제원·조립·배선·코드·출력 파일](hardware/traffic-signal/사용법.md)

## VENTUNO Q RC카

Arduino VENTUNO Q용 키보드 주행 테스트. Ubuntu에서 조종 페이지를 열고, STM32가 후륜 모터 두 개와 앞바퀴 조향 서보를 제어한다. 화면에서 양쪽 엔코더 누적 카운트를 확인할 수 있다.

## VENTUNO Q 보드 터미널에서 실행

```sh
git clone --depth 1 --filter=blob:none --sparse https://github.com/IRCVLab/ventuno-q-rc-car.git
cd ventuno-q-rc-car
git sparse-checkout set python sketch tools hardware/steering
arduino-app-cli app start "$PWD"
```

`sketch/sketch.ino`는 STM32 핀·모터·엔코더·서보 제어, `python/main.py`는 Bridge 및 HTTP 서버, `python/keyboard.html`은 조종 화면이다. 코드 수정 뒤 `arduino-app-cli app restart "$PWD"`를 실행한다. 새 커밋을 받을 때는 `git pull --ff-only`를 사용한다. [Arduino App CLI](https://docs.arduino.cc/software/app-lab/cli/cli)

PC와 보드를 같은 신뢰할 수 있는 네트워크에 연결한다. PC 브라우저에서 `http://<보드-IP>:8765`를 열고, Python 로그에 표시되는 조종 코드를 입력한다. 보드 브라우저에서는 `http://localhost:8765`를 열면 된다. 로그는 `arduino-app-cli app logs "$PWD" --follow`로 본다. [기존 키보드 앱 ZIP v0.1.0](https://github.com/IRCVLab/ventuno-q-rc-car/releases/tag/v0.1.0)은 구형 배선용이다. [단일 배터리 회로도](#차량과-회로)에는 위 명령으로 받은 현재 스케치를 사용한다.

바퀴를 띄운 상태에서 방향과 조향 간섭을 확인한다. `kLeftDriveSign` / `kRightDriveSign`은 모터 방향, `kLeftEncoderSign` / `kRightEncoderSign`은 엔코더 부호다. **12월 8일 MG90S CAD의 혼 검토 범위는 ±32°**다. MG996R의 중립과 끝점은 실차에서 별도로 보정한다. 좌회전 끝에서 왼쪽 앞바퀴 31.60°·오른쪽 23.60°, 우회전 끝에서 왼쪽 23.50°·오른쪽 31.40°다. [조향각·PWM 보정](hardware/steering/README.md)


| 입력 | 동작 |
| --- | --- |
| `W` / `S` 또는 `↑` / `↓` | 누르고 있는 동안 전진 / 후진 |
| `A` / `D` 또는 `←` / `→` | 누르고 있는 동안 좌 / 우 조향 |
| `Space` | 구동 정지, 조향 중립 |
| `Esc` | 정지 및 조종 해제 |

테스트 듀티는 약 30%이며 출발 때 서서히 올린다. 탭이 포커스를 잃으면 조종을 해제한다. STM32는 유효 명령이 300ms 동안 없으면 구동을 멈추고 조향을 중립으로 돌린다. 조종 코드는 앱을 시작할 때마다 새로 발급된다.

## 2026-12-08 차량 제원과 설계 (구형 CAD)

- 조향 범위, PWM, 축거, 윤거를 확인할 수 있습니다. [차량 제원](hardware/vehicle-spec.md)
- ZIP 전체를 풀고 폴더 구조를 유지한 채 `RC_Chassis_Assembly.CATProduct`를 엽니다. 조립에 필요한 CATPart, 참조 부품, 치수 도면, STEP·STL, P1S·P2S 3MF를 함께 담았습니다. [CATIA 설계 패키지](hardware/rc-catia-20261208.zip)
- MG90S 어댑터 아래턱 끝을 0.15 mm 줄였습니다. P2S 슬라이스에서 수정 경로를 확인했고, 실물 끼움은 미확인입니다. 단품 파일에 기존 베드 온도 경고 `1000C001`이 남아 있습니다. [P2S 어댑터 단품](hardware/mg90s-adapter-lip-p2s.gcode.3mf) · [단면 비교](hardware/mg90s-adapter-lip-section.png)

## 차량과 회로

**DXF 3S 배터리 1팩**으로 VENTUNO Q와 후륜 모터 두 개를 함께 구동하는 시험 배선이다. [회로도 SVG](hardware/single-battery-wiring.svg) · [고해상도 PNG](hardware/single-battery-wiring.png) · [부품표](hardware/bom.csv)

[![3S 한 팩에서 VENTUNO Q J5로 입력하고 J8에서 MDD3A로 연결하는 RC카 실사 회로도](hardware/single-battery-wiring.png)](hardware/single-battery-wiring.png)

| 출발점 | 연결점 |
| --- | --- |
| DXF 3S 5250 mAh, 공칭 11.1 V, 완충 12.6 V | XT60 → DC 케이블 → VENTUNO Q J5 잭. 중앙 +, 외통 − |
| J8/1 VIN · J8/2 GND | MDD3A VB+ · VB− |
| UNO GND | MDD3A 신호 GND. 5VO는 비워 둔다. |
| D3 / D4 | 왼쪽 후륜 M1A PWM / M1B 방향 |
| D5 / D6 | 오른쪽 후륜 M2A PWM / M2B 방향 |
| D9 / UNO 5 V / GND | MG996R 주황 신호 / 빨강 전원 / 갈색 접지 |
| D10 / D11 | 왼쪽 엔코더 A / B |
| D12 / D13 | 오른쪽 엔코더 A / B |
| UNO 3.3 V / GND | 양쪽 엔코더 파랑 전원 / 검정 접지 |

**전원 확인** — [J5와 J8은 보드 안에서 연결된다](https://docs.arduino.cc/resources/schematics/ABX00181-schematics.pdf#page=50). J8은 전원 입력 단자이며, 모터 전원을 꺼내 쓰는 이 구성의 허용 전류는 별도로 확인되지 않았다. 보드를 꺼도 J8에 전압이 남으므로 배선 작업 전 XT60을 분리한다.

[Arduino 전원 사양](https://docs.arduino.cc/tutorials/ventuno-q/user-manual/)에서 J5 입력은 최대 5 A, UNO 5 V 출력은 합계 2.8 A다. 3S 팩의 공칭 전압은 권장 12 V보다 낮다. 실차 부하 시험 전에는 전류 제한 전원으로 무부하 동작부터 확인하고, 출발과 조향이 겹칠 때 J5 총전류와 5 V 전압 강하를 측정한다.

**핀 호환성** — 이 도면은 [현재 스케치](sketch/sketch.ino#L6-L12)와 짝을 이룬다. v0.1.0에서 오른쪽 모터는 D6/D7, 왼쪽과 오른쪽 엔코더는 각각 D2/D8, D11/D12를 사용했다. 기존 차량은 앱 갱신 전에 위 표와 배선을 대조한다.

보드에 [설계·출력 파일](hardware/README.md)도 받으려면 `git sparse-checkout add hardware`를 실행한다. [CSI 카메라 테스트 코드](https://github.com/IRCVLab/ventuno-q-rc-car/pull/3)는 별도 PR에 있다.

[Arduino App Lab 사용법](https://docs.arduino.cc/software/app-lab/apps/manage-apps) · [VENTUNO Q MCU 핀 제어](https://docs.arduino.cc/tutorials/ventuno-q/mcu-examples/) · [Cytron MDD3A](https://www.cytron.io/p-3amp-4v-16v-dc-motor-driver-2-channels)
