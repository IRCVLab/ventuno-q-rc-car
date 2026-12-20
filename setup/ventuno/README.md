# 실차 복원 1.0.12 · 벤투노 미러링 1.1.0

[Windows 앱 받기](https://github.com/IRCVLab/ventuno-q-rc-car/releases/download/ventuno-mirror-v1.1.0/VentunoMirror.exe) · [전체 설치 ZIP](https://github.com/IRCVLab/ventuno-q-rc-car/releases/download/ventuno-setup-v1.0.12/VentunoQ-Setup-1.0.12.zip) · [휴대폰 앱 1.0.9](https://github.com/IRCVLab/ventuno-q-rc-car/releases/download/fpv-v1.0.9/VENTUNO-FPV-10009.apk) · [Windows 소스](../../windows/ventuno-mirror)

## 새 보드의 Codex에 전달할 요청

> https://github.com/IRCVLab/ventuno-q-rc-car 의 main에서 setup/ventuno/README.md를 읽고 이 실차 구성을 복원해 줘. 설치 전 --check를 실행하고, 모터 전원 분리와 기존 앱을 확인해 줘. 연결 정보는 이 보드용으로 새로 만들고 비밀번호는 채팅에 남기지 마. 설치 후 --verify까지 실행해 줘. 주행 명령은 보내지 마.

**설치 전** 차량 전원을 분리하고 두 구동 모터와 조향 서보를 분리한 상태에서 보드만 켠다. 설치가 Arduino 기본 앱과 MCU 펌웨어를 바꾼다. 자동 로그인과 키링 자동 잠금 해제를 사용하는 전용 실습 보드에서만 진행한다. 같은 Wi-Fi에 있는 사람이나 근처에서 페어링한 휴대폰도 차량을 조종할 수 있으므로 전용 무선망에서 사용한다.

### 1. 보드에서 설치

현재 차량은 VENTUNO Q의 Ubuntu 24.04.4 arm64, GNOME Wayland, Arduino App CLI 0.14.1과 Docker, Arduino Router, QCOM 카메라 스택, Codex 데스크톱을 사용한다. 같은 보드 기본 이미지에서 계정 초기 설정과 Wi-Fi 연결, Codex 로그인을 먼저 끝낸다. 기존 프로젝트가 든 폴더를 덮어쓰지 않도록 별도 폴더에서 시작한다. 인터넷이 필요하다.

```bash
git clone --depth 1 --filter=blob:none --sparse https://github.com/IRCVLab/ventuno-q-rc-car.git "$HOME/ventuno-setup"
cd "$HOME/ventuno-setup"
git sparse-checkout set setup/ventuno windows/ventuno-mirror board
bash setup/ventuno/restore.sh --check
```

ZIP을 풀어 사용하는 경우 최상위 폴더에서 `bash setup/ventuno/restore.sh --check`부터 실행한다. **기존 실차를 점검할 때는 설치를 건너뛰고 `--verify`만 실행**한다. 새 보드에서 모터가 분리된 것을 확인한 다음 일반 GNOME 사용자로 실행한다.

```bash
bash setup/ventuno/restore.sh --install --motors-disconnected
bash setup/ventuno/restore.sh --verify
```

- 설치 시 sudo 인증이 필요할 수 있다. 처음 한 번 GNOME 창에서 현재 로그인 키링 암호와 새 키링 전용 암호를 입력한다. 이 작업은 키링 암호를 변경한다. 사용자 계정 암호는 그대로 유지된다. 자동 잠금 해제에 필요한 두 파일은 해당 사용자 홈에 함께 저장하므로 계정이나 디스크에 접근할 수 있는 사람도 키링에 접근할 수 있다.
- 보드 호스트 이름은 그대로 둔다. `hostname`으로 확인한다. 현재 차량은 `ventunoq`, Wi-Fi 장치는 `wlp3s0`이다. 설치기는 현재 Wi-Fi 프로필의 자동 연결을 켜고 무선 절전을 끈다. 배터리 소모량이 늘 수 있다.
- 다른 Arduino 앱이 실행 중이거나 대상 소스가 다르면 자동 덮어쓰기를 멈춘다. 현재 작업과 보정 파일을 보존한 뒤 차이를 확인한다. 실행 파일은 `~/ArduinoApps/ventuno-q-rc-car`와 `~/ventuno-q-rc-car/data/fpv-boot`에 설치한다. 설치용 체크아웃을 실행 폴더에 복사할 필요가 없다.
- 다음 부팅에서 자동 로그인과 Codex 자동 시작을 확인한다. 모터를 분리한 상태에서 HDMI 없이 전원을 켜고 같은 `--verify`를 다시 실행한다. 검사는 구동 명령을 보내지 않는다. 카메라 실영상, 실차 바퀴 방향과 조향 중립은 별도 실물 확인이 필요하다.

### 2. Windows PC에서 미러링

이미 설정된 차량은 **[VentunoMirror.exe 하나만 다운로드](https://github.com/IRCVLab/ventuno-q-rc-car/releases/download/ventuno-mirror-v1.1.0/VentunoMirror.exe)** 한다. Windows 11 x64의 OpenSSH 클라이언트와 기본 원격 데스크톱 구성 요소를 사용한다. 보드 재설치, 기존 PC의 개인 키 복사, 별도 개발 도구 설치는 필요 없다.

1. 새 PC를 보드가 접속한 공유기에 연결한다. 차량 전용 `VENTUNO-Q-…` Wi-Fi는 휴대폰 조종용이어서 PC 미러링을 지원하지 않는다.
2. 앱을 열고 **연결**을 누른다. 기본 주소는 `ventunoq.local`, 계정은 `arduino`다. 이름으로 찾지 못하면 보드의 공유기 IPv4 주소를 넣는다.
3. 첫 접속 때 표시된 지문이 보드의 `ssh-keygen -lf /etc/ssh/ssh_host_ed25519_key.pub` 결과와 같은지 확인한다. 일치할 때만 승인하고 **보드 계정 비밀번호**를 입력한다.
4. 창 안을 클릭해 키보드와 마우스로 조작한다. HDMI가 연결되어 있으면 모니터 화면을 공유하고, 없으면 1920×1080 가상 화면을 사용한다. 창 크기를 바꿔도 화면 비율을 유지한다.

PC마다 전용 SSH 키를 만들고 보드에 공개 키를 등록한다. 비밀번호는 저장하지 않는다. 같은 Windows 계정에서 다음부터 앱을 열면 자동으로 연결된다. 연결이 끊어지면 자동으로 재시도한다. 기존 `ventunoq` SSH 별칭도 지원한다. 보드나 계정을 바꾸려면 연결 실패 시 **연결 설정**을 누르거나 앱을 완전히 닫고 Ctrl을 누른 채 연다.

PC를 반납하거나 분실했으면 보드의 `~/.ssh/authorized_keys`에서 해당 PC의 공개 키 행만 삭제한다. PC에서 공개 키를 확인할 위치는 `%LOCALAPPDATA%\IRCVLab\VentunoMirror\Pairing\pc-계정@주소\id_ed25519.pub`이다. 개인 키 파일은 공유하지 않는다.

#### 선택 사항 · PC 주행 기록과 바탕화면 바로가기

주행 기록까지 필요한 경우 전체 설치 ZIP을 풀고 ZIP 루트에서 아래 명령을 실행한다. 이 설치기는 별도의 SSH 키와 `ventunoq` 별칭을 사용한다. 호스트 이름이나 계정이 다르면 두 인수를 변경한다.

```powershell
.\windows\ventuno-mirror\setup-pc.ps1 -Board ventunoq.local -UserName arduino
```

최초 등록 때만 호스트 지문을 대조하고 보드에서 로그인한다. PC마다 전용 SSH 키를 생성해 공개 키만 보드에 등록한다. 기존 `ventunoq` 별칭을 덮어쓰지 않는다. 바탕화면에 **벤투노 미러링** 바로가기가 생기고 Windows 로그인 시 `VentunoQ-SSH-Reconnect` 예약 작업이 창 없이 실행된다. 연결이 끊기면 미러링 창이 자동 재접속한다.

미러링은 SSH가 확인한 보드의 GNOME RDP 인증 정보를 메모리에서 읽고 루프백 터널로만 사용한다. 저장소에는 인증 값이 없다. RDP 3389는 보드 내부와 사설 Wi-Fi에서만 허용한다. 앱 빌드만 필요한 경우 `windows\ventuno-mirror\build.ps1`을 실행한다. 실행 파일에는 코드 서명이 없다.

### 3. 휴대폰과 키보드

보드는 FPV 서비스를 시작할 때 영상 플러그인 목록을 먼저 준비한다. 이때 카메라 영상을 전송하거나 모터 명령을 보내지 않는다. 기존 1.0.0 구성의 경우 주행을 마치고 전원을 분리한 뒤 보드 전원만 연결하고 아래를 실행한다. 다음 서비스 시작부터 적용된다.

```bash
install -Dm600 setup/ventuno/fpv/ventuno-fpv.service.d/10-video-cache.conf "$HOME/.config/systemd/user/ventuno-fpv.service.d/10-video-cache.conf"
systemctl --user daemon-reload
```

**전용 Wi-Fi** · 전원을 켜면 보드가 2.4 GHz 공개망 **VENTUNO-Q-XXXXXX**를 자동으로 연다. 뒤 여섯 자리는 보드별로 고정된다. 공유기가 없어도 쓸 수 있다. 휴대폰에서 Wi-Fi와 블루투스를 켜고 처음 한 번 **ventunoq**와 페어링한다. Android 10 이상에서 앱 화면 중앙의 **차량 연결**을 누른다. 다른 경로로 이미 연결돼 있으면 **☰ → 차량 전용 Wi-Fi 연결**로 바꾼다. Android 권한 및 연결 창이 나오면 허용한다. 비밀번호와 IP 입력은 없다.

폰이 전용망에 있으면 앱이 해당 망을 우선 사용한다. 다른 Wi-Fi나 모바일 데이터 사용 중에도 버튼 한 번으로 등록된 차량의 전용망에 접속을 요청한다. 처음 연결할 때는 블루투스로 차량을 인증한다. 연결에 성공한 차량의 인증 정보를 Android Keystore로 암호화해 저장하고 다음 접속에 사용한다. 전용망에 직접 연결한 상태에서는 블루투스 조종으로 자동 전환하지 않는다. 전용망 접속은 누구나 가능하며 인터넷을 제공하지 않는다. 앱은 영상·조종 소켓만 전용망에 연결한다. 다른 앱이 쓰는 인터넷 경로는 Android에서 관리한다. 전용망에서 보드로 들어오는 통신은 DHCP와 TLS 조종 포트만 허용한다. 근처에서 페어링한 다른 폰도 이용할 수 있다. PC는 기존 공유기에서 미러링한다.

**주행 보호** · 급조향 시 먼저 전진 출력을 낮추고 조향을 단계적으로 적용한다. 전진은 최대 60%다. 후진 및 조향 입력 절댓값 30 이상에서는 30% 이내로 제한한다. 양쪽 레버를 놓으면 즉시 중립을 요청한다. 전원 강하를 측정하거나 방지한다고 보장하는 기능은 아니다.

- 같은 Wi-Fi에서 Android FPV 1.0.9을 열면 UDP 8743으로 차량을 찾고 TCP 8742로 연결한다. 블루투스는 보드 이름을 처음 한 번 선택한다. 한 번에 한 휴대폰만 연결된다.
- 키보드 페이지는 보드에서 `http://localhost:8765`를 연다. 키보드와 휴대폰을 동시에 조작하지 않는다.
- [이 차량의 Arduino 앱](car)과 [FPV 서비스](fpv)는 2026-12-19 차량에 설치된 파일을 기준으로 한다. Wi-Fi 검색과 휴대폰 판별에는 저장소의 [discovery.py](../../board/discovery.py)와 [phone_policy.py](../../board/phone_policy.py)를 함께 쓴다. [가상 모니터 설정](../../windows/ventuno-mirror/board)은 물리 출력 연결 상태를 감시한다.

| 기준 | 현재 실차 복원 프로필 |
| --- | --- |
| 조향 | MG996R, 코드상 안쪽 목표 ±38°, 기본 중립 1500 µs. 루트 설계의 42°와 구분한다. |
| 후륜 | 휴대폰 전진은 최대 153/255. 키보드 W·↑는 76/255, Shift + W·↑ 직진은 최대 153/255. 후진은 76/255. 세 번 누르기 가속은 사용하지 않는다. |
| 제어 | 20 ms마다 앱 최대 4/255, 키보드 최대 10/255 증가, 회전 안쪽 최대 32% 감속, 명령 만료 300 ms |
| 카메라 | 실제 로그에서 CAM0 IMX219 확인. QCOM cam-server와 qtiqmmfsrc 사용. 나머지 포트는 장착 상태에 따라 달라진다. |
| 자동 실행 | Arduino 기본 앱, FPV·BlueZ 서비스, Codex, GNOME 화면 공유, 키링 열기, HDMI 감지 |
| 기기별 데이터 | Wi-Fi 인증서·토큰, RDP 인증 정보, SSH 키는 새로 생성한다. 기존 계정, 키링 내용, Wi-Fi 비밀번호, 휴대폰 페어링 기록은 복사하지 않는다. |

### 휴대폰 가속과 조향

[설치 1.0.12](https://github.com/IRCVLab/ventuno-q-rc-car/releases/tag/ventuno-setup-v1.0.12)의 [STM32 스케치](car/sketch/sketch.ino)는 기존 Android 앱과 함께 쓴다. 스케치에서 약 20 ms마다 다음 제한을 적용한다. 전진 상한은 153/255(60%)다. 앱의 **최대 구동 출력**은 기본 60%이며 더 낮은 설정은 유지된다. 60% 이상을 요청해도 보드가 출력을 153단계로 제한한다. 키보드 페이지를 새로 고친 뒤 Shift와 W 또는 ↑를 함께 누르면 직진 최대 60%, Shift를 떼면 일반 30%다. 후진과 큰 조향은 76/255(29.8%) 이내로 제한한다. 조향 범위와 가속 기울기는 그대로다. 이 상한으로 전류나 실제 속도를 보장할 수는 없다.

| 입력 | STM32 처리 |
| --- | --- |
| 전진·후진 | 출발과 조향 이동 중에는 255단계 중 최대 3단계씩, 그 외에는 최대 4단계씩 올린다. 직진 보정이나 회전 안쪽 감속이 풀릴 때도 각 바퀴에 상승 제한을 적용한다. |
| 같은 방향의 낮은 출력 요청 | 앱은 기본 출력을 한 번에 최대 32단계씩 줄인다. 조향 목표나 현재 조향 명령의 절댓값이 30 이상일 때는 76단계 상한을 우선 적용한다. |
| 조향·가운데 복귀 | 가속을 놓아도 조향 명령을 최대 5단위씩 바꾼다. 안쪽 바퀴 감속은 현재 조향 명령을 따른다. |
| 중립·방향 전환·통신 단절 | 중립과 반전 요청은 즉시 구동을 끊는다. 반대 방향은 정지 후 최소 100 ms를 기다린다. 마지막 명령 후 140 ms부터 가속을 멈추고 300 ms에 구동을 끊는다. |

출력 상한을 추가하기 전에 같은 앱 명령 282개를 가속·조향 완화 전후 코드에 재생했다. 외부 엔코더 변화 없이 2 ms 주기로 계산했을 때 한 번의 최대 서보 펄스 변화는 855 → 43 µs, 바퀴별 최대 출력 상승은 11 → 4단계였다. 전류나 실제 바퀴 속도 측정값은 아니다.

출력 제한을 적용한 코드로 휴대폰 가속·조향 조합 40,401개와 키보드 조합 12개를 모의시험했다. 후륜 출력은 전진 최대 153단계, 후진과 큰 조향에서 최대 76단계였다. 중립·방향 전환·통신 시간 초과 시 정지, Shift 해제와 창 포커스 이탈도 확인했다. 60% 실차 구동 시험은 하지 않았다.

**이전 실차 시험에서 연결 끊김이 재현됐다.** 바퀴를 띄우고 휴대폰·영상 서비스를 정지한 뒤 같은 가속 제한과 STM32 제어 경로로 직진 30%를 요청했다. 조향은 0이었고 마지막 수신 출력은 좌우 30·32/255였다. 이때 보드 입력은 마지막 1초 동안 12.126~12.138 V로 기록됐다. 60%와 80% 시험은 중단했다. D5 단자 접촉을 복구한 뒤 오른쪽 후륜 과속과 후진 불능은 해소됐으나, 전원 끊김의 원인은 확정되지 않았다.

### 전진 직진 보정

실차 프로필은 휴대폰과 키보드에서 현재 조향 명령 0으로 전진할 때 약 20 ms마다 양쪽 후륜의 누적 이동량 차이와 최근 구간의 차이를 읽는다. 앞서는 쪽만 현재 PWM의 최대 12%까지 감속한다. 감속 상한은 255단계 중 12단계다. 회전·후진·정지 시 보정량을 초기화한다. 후진 출력과 회전 안쪽 감속은 기존과 같다. 양쪽 엔코더가 전진할 때 모두 감소하는 이 차량의 장착 방향을 기준으로 한다.

직진 보정을 처음 적용했을 때 바퀴를 띄우고 전진 명령을 1초씩 준 시험에서 정지까지의 좌우 엔코더 변화량 차이는 12% 명령에서 22 → 1카운트, 20% 명령에서 26 → 0카운트였다. 30% 시험 도중 통신이 끊겨 그 이상의 결과와 지면 직진성은 확인하지 못했다. 바퀴 지름·앞바퀴 중립·노면 미끄러짐은 이 방식으로 보정되지 않는다. 한쪽이 멈추거나 급가속하면 전원을 분리하고 구동 배선과 엔코더를 확인한다.

### 주행 장애 기록

입력 전압은 유휴 시 약 200 ms, 연결 중에는 약 50 ms, 가속 또는 조향 중에는 5 ms 간격을 목표로 읽는다. 부하와 센서 읽기 시간에 따라 실제 간격은 달라진다. 입력 센서를 찾지 못하면 2초마다 다시 찾는다. 기록은 재부팅 후에도 자동으로 시작한다.

- 주행 중 각 `board_input`에 구간 시작 시각 `drive_ns`, 기준값 `base_mv`, 누적 최저값 `drive_min_mv`, 최대 하락폭 `drop_mv`를 저장한다. 단위는 mV다. 기준값은 첫 조작을 감지하기 1.22초 전부터 0.22초 전까지 정지 표본의 중앙값이다. 유효 표본이 2개 미만이면 기준과 하락폭은 비워 둔다.
- 마지막 구동·조향 신호 이후 0.5초까지 같은 구간으로 기록한다. 그 사이에 방향을 바꾸면 하나의 구간으로 묶는다. 아주 짧은 전압 강하와 전원이 끊기기 직전의 표본은 놓칠 수 있다. 끊김 분석 시 `--summary`의 마지막 구간 값과 전체 원시 시각을 함께 확인한다.

좌우 A선(D10, D12) 양쪽 에지에서 B선(D11, D13)을 읽는다. D13(PB13)은 전원 버튼 PK13과 EXTI13을 공유하므로 인터럽트를 등록하지 않는다. 양쪽 모두 전기적 한 주기에 2카운트다. 엔코더 변화량은 기록과 전진 직진 보정에 사용한다.

새 보드는 전체 설치를 사용한다. 기존 1.0.5·1.0.6·1.0.7·1.0.8·1.0.9·1.0.10·1.0.11의 경우 모터·서보 전원을 분리한 뒤 아래 명령으로 스케치·키보드 화면·기록기를 함께 교체한다. 다른 판본의 스케치는 자동으로 교체하지 않는다.

```bash
bash setup/ventuno/upgrade-wheels.sh --motors-disconnected
```

PC에서 전체 ZIP에 포함된 `windows\ventuno-mirror\setup-pc.ps1`을 실행한다. 미러링 실행 파일만 받으면 PC 수집기는 설치되지 않는다. Windows 사용자가 로그인되어 있고 보드에 SSH로 접속할 수 있으면 미러링 창을 닫아도 기록한다. 보드 단독 상태에서는 보드 파일만 남는다.

| 위치 | 내용 |
| --- | --- |
| 보드 `~/.local/state/ventuno-fpv/drive.jsonl` | 현재 파일과 이전 3개, 각 4 MiB |
| PC `%LOCALAPPDATA%\IRCVLab\VentunoDiagnostics\drive.jsonl` | PC 수신 시각이 추가된 현재 파일과 이전 3개, 각 8 MiB |
| 같은 PC 폴더의 `disconnect-*.jsonl` | 수집용 SSH 종료 시 마지막 최대 2 MiB, 최근 10회 |
| 보드 `~/.local/state/ventuno-fpv/incidents/tail-*.jsonl` | 부팅 변경, 기록기 비정상 종료 또는 주요 오류 전후의 최대 2 MiB, 최근 10회 |

- 보드 부팅별 `boot`, 기록 순서 `seq`, 발생 시각 `mono_ns`를 먼저 본다. 네트워크 시각 동기화 전에는 UTC가 어긋날 수 있다. PC의 `ssh_lost`만으로 정전 여부를 판단할 수 없다. 기록기만 재시작해도 `seq`는 1부터 시작한다.
- `ssh_lost` 뒤의 `loss_probe`는 수집기 연결 종료 직후 PC에서 확인한 보드와 공유기의 응답 시간(ms)이다. −1은 응답 없음, −2는 확인할 주소 없음이다. `ssh_up.boot_changed`는 재접속 시 부팅 ID가 바뀌었는지 나타낸다. 수동으로 다시 켰을 때도 바뀐다.
- `backfill_start`부터 `backfill_end`까지는 이전 연결 종료 후 보드에 쌓인 기록이다. 이 구간의 `pc_utc`는 복구 시각이다. `cursor_missing`은 보드에 마지막 수신 행이 없어 최근 구간만 대조할 수 있다는 뜻이다. 보드 로그가 덮어쓰였거나 전원 손실로 저장되지 않은 구간은 복원할 수 없다.
- `prior_tail`은 기록기를 시작할 때 직전 로그의 마지막 5초를 정리한다. `command`, `forwarded`, `response`, `frame`의 첫 값은 마지막 관측 시점에서 거슬러 올라간 ms다. `min_mv`와 `max_board_ma`는 관측된 값만 나타낸다. `samples`, `max_sample_gap_ms`, `last_sample_age_ms`를 함께 본다. `null`은 측정값 없음이다.
- PC 또는 보드에서 `python3 setup/ventuno/fpv/drive_trace.py --summary 파일경로`로 저장된 사고 파일을 읽을 수 있다. Windows에서는 `python.exe`를 쓴다. Python 3.9 이상을 사용한다.
- `system_status`는 최대 온도(천분의 °C), 가용 메모리(KiB), 공유기 신호(dBm), 공유기 링크 변경 횟수, 공유기와 전용망 인터페이스의 링크 상태 순서다. 링크 상태만으로 휴대폰 접속은 판단하지 않는다. `journal_scan`은 현 부팅(0)과 이전 부팅(−1)의 시스템 기록 조회 성공 여부를 남긴다. `journal_unclean_journal`은 비정상 종료 흔적이다. 전압 강하 여부는 별도 계측이 필요하다.
- `session`은 블루투스 0, 공유기 Wi-Fi 1, 전용 Wi-Fi 2이다. `command`의 값은 수신한 가속, 조향(각 −100~100), 직전 제어 허용 상태다. `rpc_start`는 실제 전달 시도값, `rpc_result`는 STM32 호출 성공 여부와 왕복 시간(µs), `reply`는 휴대폰에 보낼 상태다. 모터 전류는 별도 계측이 필요하다. 키보드 입력 자체는 기록하지 않는다. 바퀴 출력 또는 조향이 0이 아닌 것으로 관측되면 키보드 조종 중에도 보드 입력 고속 기록을 켠다. 고속 기록 중에는 약 40 ms마다 디스크 동기화를 요청한다.
- `rc_wheels`는 주행 명령과 독립된 읽기 전용 조회다. `wheel_count`는 좌·우 누적 카운트, 좌·우 변화량, 구간 길이(µs), 읽기 소요 시간(ms)이다. 구간 길이 0은 처음이거나 기록이 끊긴 경우다. 변화량을 구간 길이(초)로 나누면 초당 카운트가 된다. 회전당 카운트를 보정하기 전에는 RPM으로 해석하지 않는다. `wheel_command`는 경사 제어와 안쪽 감속을 적용한 좌·우 PWM 명령(−255~255), 조향, MCU 시각(ms)이다. 실제 핀 전압은 별도 계측한다. `wheel_reader_failed`는 읽기 실패를 나타내며 정지로 해석하지 않는다.
- `video_open`, `frame`, `video_error`는 카메라 시작, 프레임 크기 표본, 오류다. 영상, 음성, 인증 정보는 기록하지 않는다. 커널 경고는 분류 이름만 기록한다.
- `board_input`은 [보드 회로도 50쪽](https://docs.arduino.cc/resources/schematics/ABX00181-schematics.pdf#page=50)의 U20 INA232가 측정한 R229 뒤 전압(mV)과 보드 전류(mA)다. J8 모터 전류는 R229 앞에서 분기하므로 포함되지 않는다. 조작 중 센서 갱신은 2 ms 설정이며 실제 저장 간격은 `mono_ns`로 확인한다. 짧은 전압 강하는 놓칠 수 있다.
- `wifi_setup`의 1은 전용망 정보 발급, `wifi_handoff_wait`는 이전 블루투스 설정 연결 종료 대기다. `wifi_accept`, `wifi_busy`, `wifi_denied`, `wifi_error`로 TCP 접속, 조종 중 충돌, 인증 거부, 통신 오류를 구분한다. 최종 연결 방식은 `session`에서 확인한다.
- `rails.raw`는 PMIC 두 곳의 VPH_PWR ADC 원시값이다. 현재 보드의 평상시 값은 약 330만이다. 유휴 시 약 2초, 조종 중 부하에 따라 약 20~50 ms마다 측정하며 순간적인 전압 강하는 놓칠 수 있다. 배터리 J5, 모터 J8, 서보 5 V를 직접 측정한 값으로 해석하지 않는다.
- `missed`는 직전까지 기록기에 전달하지 못한 이벤트 수다. 제어 루프는 파일 저장을 기다리지 않는다. 전원 손실 직전의 일부 행은 저장되지 않을 수 있다. 로그는 PC와 보드 로컬에만 두고 공개 저장소에 올리지 않는다.

### 문제가 있을 때

`bash setup/ventuno/restore.sh --verify` 로 실제 파일, 서비스, 무선 절전, 포트와 자동 로그인 설정을 검사한다. 설치 폴더만 검사하려면 `bash setup/ventuno/restore.sh --stage /tmp/ventuno-stage-1`로 사용하지 않은 경로를 지정한다. 교체한 PC나 보드에서 SSH 지문이 다르면 기존 신뢰 정보를 무조건 삭제하지 말고 보드에서 새 지문을 확인한다.

```bash
arduino-app-cli app ps
systemctl --user status ventuno-fpv ventuno-fpv-pairing ventuno-display-mode gnome-remote-desktop
journalctl --user -u ventuno-fpv -n 30 --no-pager
iwconfig wlp3s0
```
