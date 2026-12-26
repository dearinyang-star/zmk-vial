# Vial 웹 UI 구현 명세

- 디자인 캔버스: https://claude.ai/artifact/V6Ybf5gewsQy3WtcaRsxCb
- 조사 기준: `vial-kb/vial-gui` 커밋 `aef8222` (2026-05-25), `src/main/python` 의 화면 코드
- 테마와 키캡 치수: [`tokens.css`](tokens.css)

## 1. 화면 구조

원본은 1024×768 단일 창이다. 위에서부터 메뉴, 키보드 선택, 편집기 탭, 키코드 트레이 순서로 놓인다.

| 순서 | 탭 | 원본 파일 | 표시 조건 | 저장 방식 |
|---|---|---|---|---|
| 1 | Keymap | `editor/keymap_editor.py` | Vial 또는 VIA 키보드 | 즉시 기록 |
| 2 | Layout | `editor/layout_editor.py` | `layout_labels` 가 있음 | 즉시 기록 |
| 3 | Macros | `editor/macro_recorder.py` | Vial 또는 VIA 키보드 | Save / Revert, 저장 시 잠금 해제 |
| 4 | Lighting | `editor/rgb_configurator.py` | backlight·rgblight·vialrgb 중 하나 이상 | 즉시 미리보기, Save 로 보존 |
| 5 | Tap Dance | `editor/tap_dance.py` | 프로토콜 4 이상, 항목 1개 이상 | 키는 즉시, tapping term 은 Save |
| 6 | Combos | `editor/combos.py` | 프로토콜 4 이상, 항목 1개 이상 | 즉시 기록 |
| 7 | Key Overrides | `editor/key_override.py` | 프로토콜 4 이상, 항목 1개 이상 | 즉시 기록 |
| 8 | Alt Repeat Key | `editor/alt_repeat_key.py` | 프로토콜 4 이상, 항목 1개 이상 | 즉시 기록 |
| 9 | QMK Settings | `editor/qmk_settings.py` | 프로토콜 4 이상, 지원 설정 1개 이상 | Save / Undo / Reset |
| 10 | Matrix tester | `editor/matrix_test.py` | 프로토콜 3 이상, `(cols // 8 + 1) * rows <= 28` | 없음 |
| - | Firmware updater | `editor/firmware_flasher.py` | 웹에서는 항상 숨김 | 디자인에서 제외 |

조건에 맞지 않는 탭은 비활성화하지 않고 숨긴다.

## 2. 키 선택과 키코드 지정

1. 키를 누르면 선택된다. 빈 곳을 누르거나 레이어를 바꾸면 선택이 풀린다.
2. 키코드를 누르면 현재 레이어의 그 키에 기록하고 다음 키로 넘어간다.
3. `LSFT_T(kc)` 같은 중첩 키는 바깥과 안쪽을 따로 고른다. 안쪽 영역은 키 높이의 아래 65% 다.
4. 안쪽을 고르면 키코드 선택기에 `0xFF` 이하의 기본 키코드만 남긴다.
5. `Any` 버튼이나 키 더블클릭은 직접 입력 창을 연다.
6. 툴팁은 `qmk_id: 설명` 형식이다.
7. Keyboard layout 메뉴에서 고른 언어 배열로 글자가 바뀐 키는 Link 색으로 표시한다. 저장되는 키코드는 그대로다.

원본의 "다음 키" 는 화면 좌표(y, x) 순서다. 세로로 어긋난 분할 키보드에서는 순서가 뒤섞이므로 시제품은 행·열 순서를 쓴다.

## 3. 키코드 선택기

탭 순서는 Basic, ISO/JIS, Layers, Quantum, Backlight, App/Media/Mouse, MIDI, Tap Dance, User, Macro 다. 버튼이 없는 탭은 숨긴다.

- Basic 과 ISO/JIS 는 폭에 맞는 첫 배열을 쓴다. 100% → 80% → 70% → 버튼만 순서다. Quantum 은 넓은 배열 → 좁은 배열 → 버튼만이다.
  시제품은 100% 배열만 그리고 좁은 폭에서는 가로로 스크롤한다.
- MIDI 탭은 키보드가 MIDI 를 켠 경우에만 나온다. 예시 키보드는 MIDI 가 없어 그리지 않았다.
- Layers·Tap Dance·Macro 는 키보드가 알려 주는 개수만큼 만든다. LT 는 최대 16개다.
- User 는 키보드 정의의 `customKeycodes` 가 있으면 그 이름을 쓰고, 없으면 `User 0`–`User 15` 를 쓴다.

## 4. 항목 편집기

- 항목 번호는 Tap Dance 와 매크로가 0부터, Combos·Key Overrides·Alt Repeat Key 가 1부터 시작한다.
- 바뀐 항목은 번호 뒤에 `*` 를 붙인다.
- 매크로 동작은 Text, Down, Up, Tap, Delay (ms) 다. Delay 는 프로토콜 2 이상, 2바이트 키코드는 프로토콜 5 이상에서만 쓴다.
- 매크로 키를 빈 키코드로 바꾸면 그 키를 목록에서 지운다.
- 입력 범위: 매크로 지연 0–64000, tapping term 0–10000, 조명 0–255. RGB 밝기 최댓값은 키보드가 알려 준다.
- QMK 설정 항목과 범위는 원본 `resources/base/qmk_settings.json` 을 그대로 읽는다.

## 5. 잠금 해제

- 매크로 저장, 매트릭스 테스트, 부트로더 재시작 전에 필요하다.
- 200ms 마다 진행률을 읽는다. 표시된 키를 계속 누르고 있어야 채워진다.
- 취소 버튼이 없고 Esc 도 무시한다. 중간에 끊겼다면 다시 연결했을 때 먼저 마쳐야 한다.
- 진행 중에는 나머지 화면을 잠근다.

## 6. 원본과 다르게 설계한 부분

| 항목 | 원본 | 웹 | 이유 |
|---|---|---|---|
| 연결 | 자동 감지, Refresh | Connect keyboard | WebHID 는 사용자가 직접 눌러 권한을 줘야 한다 |
| 항목 이동 | 번호 탭 최대 128개 | 내용이 함께 보이는 왼쪽 목록 | 번호만으로는 찾기 어렵다 |
| 저장 안내 | 없음 | 하단 바에 항상 표시 | 탭마다 저장 방식이 다르다 |
| 선택·눌림 색 | Highlight | Link | Dark 테마에서 눌린 키의 흰 글자가 회색 위에서 잘 보이지 않는다 |
| Tap Dance | 키를 바꾸면 저장하지 않은 시간까지 기록 | 키만 기록 | 화면 안내와 실제 동작을 맞춘다 |
| 테마 | 재시작 필요, 공식 웹 빌드에는 없음 | 바로 적용 | CSS 변수로 가능하다 |

## 7. 구현 전에 정할 것

- **연결 대상.** 이 디자인은 Vial 프로토콜을 쓰는 키보드를 전제로 한다. ZMK 키보드에 연결하려면 펌웨어가 Vial 프로토콜을 지원하는지, 어떤 기능까지 지원하는지 먼저 확인해야 한다.
- **단축키.** 원본의 Ctrl+L, Ctrl+U, Ctrl+B 는 브라우저 기능과 겹칠 수 있어 메뉴에 넣지 않았다. Ctrl+O 와 Ctrl+S 는 브라우저별로 확인한다.
- **라이선스.** 원본은 GPL-2.0-or-later 다. 코드나 키코드 데이터를 가져다 쓰면 조건을 확인한다.
