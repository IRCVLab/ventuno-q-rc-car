# 차량 설계·출력 자료

## RC카 단일 배터리 회로도

[실사 회로도 PNG](single-battery-wiring.png) · [확대용 SVG](single-battery-wiring.svg) · [단자별 연결과 전원 한도](../README.md#차량과-회로) · [부품표](bom.csv)

DXF 3S 5250 mAh 한 팩을 VENTUNO Q의 J5에 연결하고 J8에서 MDD3A로 전원을 보낸다. MG996R은 UNO 5 V와 D9를 사용한다. 모터와 서보를 동시에 구동할 때의 전류는 실측 전이다.

## 2026-12-08 CAD와 조향

부품표의 전기 부품은 현재 회로를, 기계 부품은 12월 8일 CAD를 기준으로 한다. 아래 CAD와 구매 변경표는 이전 설계 기록이다. 과거 조립본의 배터리 배치와 MG90S 고정부는 현재 회로와 다르다.

| 자료 | 내용 |
| --- | --- |
| [CATIA 조립](catia/RC_Chassis_Assembly.CATProduct) | `catia/` 전체를 같은 구조로 내려받아 연다. `Parts/`는 8개 출력 부품, `Reference/`는 구매품과 체결품 참조다. |
| [공유 구속 파라미터](catia/RC_Design_Parameters.CATPart) · [CATIA 도면](catia/RC_Dimensioned_Drawings.CATDrawing) · [도면 PDF](catia/RC_Dimensioned_Drawings.pdf) | 조향축과 좌우 부품의 공유 치수. 12월 8일 마지막 어댑터 아래턱 수정량은 별도 단면도에서 확인한다. |
| [부품별 STEP](print/STEP) · [부품별 STL](print/STL) | CATIA 조립 기준 좌표, 단위 mm. 차체·좌우 너클·좌우 모터 클램프·타이로드·푸시로드·서보 어댑터. |
| [P1S 8부품 플레이트](print/P1S.3mf) · [P2S 8부품 플레이트](print/P2S.3mf) | Bambu Studio에서 편집 가능한 출력 프로젝트. Ø0.4 mm 노즐, PLA Basic, 0.20 mm 레이어, Textured PEI, 자동 트리 서포트. |
| [P2S 어댑터 단품](print/MG90S_Adapter_Lip_P2S.gcode.3mf) | 12월 8일 최종 어댑터 슬라이스 1개. 약 14분 26초, 1.18 g. |
| [조향각·서보 PWM](steering/README.md) | 조향 코드에 쓰는 혼–좌우 바퀴 각도, 입력 방향과 PWM 보정 순서. |
| [너클 비교](steering/knuckle-journal-sections.png) · [어댑터 단면](steering/adapter-lip-section.png) · [차체 서보 받침 단면](steering/servo-mount-sections.png) | 너클 축 Ø7.20 → Ø7.50 mm, 차체 보어 Ø7.70 mm, 지름 유격 0.50 → 0.20 mm. 어댑터 아래턱 끝 Y70.64 → 70.49 mm. |
| [구매 변경표](purchase-changes.csv) | 12월 8일 설계의 체결 부품 변경 내역. |

P1S·P2S G-code에서 아래턱 끝 외벽 중심이 약 0.15 mm 후퇴하는 것을 확인했다. 어댑터 단품에 새 서포트나 브리지 경로는 없었다. 두 프리셋에서 베드 온도 경고 `1000C001`이 남아 있다. 기존 어댑터 중앙 나사 주변 0.66 mm와 차체 서보 지지부 1.075 mm는 전체 생산 검수의 미해결 항목이다. 실물 조립과 하중 시험은 별도다. [설계 원칙](design/fdm-principles.md) · [검수 절차](design/fdm-validation.md)

## 2026-12-07 SolidCraft와 조립 참고

[전체 조립 참고 STEP](vehicle-assembly-reference.step)은 SolidCraft에서 내보낸 12월 7일자 형상이다. 편집 원본 `vehicle-solidcraft-2026-12-07.sc`와 재생성용 입력 STEP은 [하드웨어 릴리스](https://github.com/IRCVLab/ventuno-q-rc-car/releases/tag/hardware-2026.12.08)에 있다. 기존 [11월 차체 STEP](chassis.step) · [STL](chassis.stl) · [나머지 출력 부품](print-parts-except-chassis.3mf)도 보관한다.

[SolidCraft 참고 형상 생성기](design/rebuild_solidcraft_reference.py)는 이전 형상의 이력을 재현한다. Python 3.10, CadQuery 2.7.0, trimesh 5.2.2가 필요하다. 릴리스의 `vehicle-before-solidcraft-revision.step`을 저장소의 `build/`에 넣으면 저장소 루트에서 아래 명령을 실행할 수 있다. SolidCraft 네이티브 피처 수정 모드는 호환되는 `solidcraft-cli`와 원본 `.sc`를 사용한다.

```sh
python3 hardware/design/rebuild_solidcraft_reference.py extract
```
