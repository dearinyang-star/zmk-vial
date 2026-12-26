# keymap-editor 지원 기능 조사

- 대상: https://nickcoutsos.github.io/keymap-editor/
- 조사일: 2026-12-23 (배포판 최종 갱신 2026-10-29)
- 범위: 화면 디자인을 뺀 기능, 데이터, 제한 사항

## 0. 먼저 알아둘 점

- **ZMK 전용 편집기다.** `.keymap` 파일(Devicetree 코드)을 읽고 고쳐서 다시 코드로 내보낸다. 키보드에 직접 연결하거나 펌웨어를 빌드하지 않는다.
- **GitHub 연동은 종료 예정이다.** 제작자가 2026-10-28 위키에서 "올해 말쯤 서버를 내릴 수도 있다"고 밝혔다. 날짜는 확정되지 않았다. 종료 후에도 Clipboard 와 File System 방식은 계속 쓸 수 있다.
- **공개 소스는 옛 버전이다.** GitHub 저장소의 코드는 2023-10 에서 멈췄고(MIT), 이후 기능은 배포판에만 있다.

근거 표시: **[실행]** 직접 조작해 확인, **[코드]** 배포판 코드나 내장 데이터로 확인, **[문서]** 공식 위키 설명. 표시가 없으면 [코드] 다.

## 1. 키맵 불러오기와 저장

| 소스 | 불러오기 | 저장 | 조건 |
|---|---|---|---|
| Demo Keyboard | 내장 Corne 예제 | 없음 | 없음 [실행] |
| Clipboard | 코드 붙여넣기 | 생성된 코드 복사 | 없음 [실행] |
| File System | `.keymap` 파일 여러 개 선택 | 원본 파일에 직접 쓰기 | Chromium 계열 브라우저 [문서] |
| GitHub | 저장소, 브랜치, 키보드 선택 | 커밋 | GitHub 로그인과 앱 설치 |
| Local | 로컬 서버의 zmk-config | 로컬 저장 | 직접 실행한 경우만. 공개 사이트에는 나오지 않음 |

Clipboard 와 File System 은 키보드를 여러 개 등록해 두고 전환하거나 지울 수 있다.

### GitHub 연동
- 공개·비공개 저장소, 브랜치 선택, 한 저장소의 여러 키보드
- 커밋 메시지 입력(선택), 새 브랜치 만들기
- 커밋하지 않고 생성된 코드 미리보기
- 최근 GitHub Actions 빌드 상태를 실시간으로 표시하고 실행 페이지로 연결. 펌웨어는 그 페이지에서 받는다
- 불러온 뒤 저장소가 바뀌었으면 저장을 막고 알림
- 보호된 브랜치는 읽기 전용으로 표시
- `config/` 폴더 없음, 키맵 없음, 빈 저장소, 레이아웃 오류를 구분해 안내
- 앱 설치 때 "모든 저장소" 를 고르면 사용이 중지될 수 있다

### 공통
- 저장하지 않은 변경이 있으면 페이지를 떠날 때 브라우저가 확인한다
- 실행 취소(undo) 기능은 코드에서 찾지 못했다

## 2. 키보드 레이아웃

- 내장 키보드 86종(부록 A)
- 사용자 레이아웃: QMK `info.json` 과 비슷한 형식. 파일 또는 텍스트로 입력 [실행]
  - 키마다 `x`, `y` 필수. `u`, `h`, `r`, `rx`, `ry`, `row`, `col` 선택
  - `row`, `col` 은 배선이 아니라 코드 정렬용 위치다
  - 형식이 틀리면 어느 키의 어떤 값이 문제인지 알려 준다 [실행]
- GitHub: `config/<keyboard>.json` 또는 `config/info.json` 을 읽는다. 없으면 키보드 정의의 matrix transform 으로 레이아웃을 자동 생성하고, 첫 저장 때 함께 커밋한다 [문서]
- 레이아웃이 여러 개면 하나를 골라 쓴다. 사용자가 고르는 기능은 확인하지 못했다

## 3. 레이어

- 추가, 복제, 삭제(확인창), 순서 변경(드래그) [복제·삭제 실행]
- 이름, `label`, `display-name` 편집
- **참조 자동 갱신.** 삭제하거나 순서를 바꾸면 키, 콤보, 매크로, behavior, 조건부 레이어의 레이어 번호를 함께 고친다 [삭제 시 키·콤보 실행]
  - 삭제된 레이어를 가리키던 키는 `0` 이 된다. 예: `&mo NAV` → `&mo 0` [실행]
  - `&mo NAV` 처럼 이름으로 쓴 참조는 갱신할 때 숫자로 바뀐다. `#define NAV 1` 줄은 그대로 남아 실제 번호와 어긋날 수 있다 [실행]
- 일괄 변환: `&trans` ↔ `&none`, `&trans`·`&none` → `&kp`, 빈 `&kp` → `&trans`·`&none`
- 빠른 지정: 실제 키보드로 치거나 팔레트에서 골라 키를 차례로 채운다. 팔레트는 QWERTY, Dvorak, Colemak, Colemak Mod-DH [화면 실행]
- 조건부 레이어: 추가, 편집, 복제, 삭제. 지정한 레이어가 모두 켜지면 대상 레이어를 켠다. 대상 레이어로 걸러 볼 수 있다

## 4. 키 할당

behavior 를 고르면 종류에 맞는 값 입력칸이 나온다. 기본 behavior 는 매크로 제어용 10개를 빼고 27개다.

| 분류 | behavior |
|---|---|
| 키 입력 | `&kp`, `&kt`, `&sk`, `&key_repeat`, `&caps_word`, `&gresc` |
| 누름·탭 구분 | `&mt`, `&lt` |
| 레이어 | `&mo`, `&to`, `&tog`, `&sl` |
| 마우스 | `&mkp`, `&mmv`, `&msc` |
| 조명 | `&rgb_ug`, `&bl` |
| 연결·전원 | `&bt`, `&out`, `&ext_power`, `&soft_off` |
| 시스템 | `&sys_reset`, `&bootloader`, `&studio_unlock` |
| 인코더 | `&inc_dec_kp` |
| 빈 키 | `&trans`, `&none` |

### 키코드
- 키 368개, 별칭 포함 이름 583개
- 분류별 키 수: Keyboard 192, Consumer 41, Consumer AL 37, Consumer AC 37, Keypad 24, Consumer Media 18, Consumer Menu 13, Consumer KBIA 6
- 이름과 설명으로 검색 [실행]
- 좌우 Shift, Alt, Ctrl, GUI 를 조합해 `LC(LS(Z))` 같은 값을 만든다
- 다른 언어 배열: `zmk-locale-generator` 헤더 177종을 인식한다(부록 B). 키맵에 `#include "keys_de.h"` 처럼 넣어야 하고, 헤더 파일은 저장소에 직접 추가해야 한다
- 한국어(`ko`) 헤더도 목록에 있다

### 명령 값
- **블루투스**: `BT_CLR`, `BT_CLR_ALL`, `BT_NXT`, `BT_PRV`, `BT_SEL`, `BT_DISC`. 프로필은 0–4 만 고를 수 있다
- **출력**: `OUT_BLE`, `OUT_USB`, `OUT_TOG`
- **외부 전원**: `EP_ON`, `EP_OFF`, `EP_TOG`
- **백라이트**: `BL_ON`, `BL_OFF`, `BL_TOG`, `BL_INC`, `BL_DEC`, `BL_CYCLE`, `BL_SET`. 밝기는 0–100, 10 단위
- **RGB**: `RGB_TOG`, `RGB_ON`, `RGB_OFF`, `RGB_HUI`, `RGB_HUD`, `RGB_SAI`, `RGB_SAD`, `RGB_BRI`, `RGB_BRD`, `RGB_SPI`, `RGB_SPD`, `RGB_EFF`, `RGB_EFR`, `RGB_COLOR_HSB`. 색은 색상 선택기로 고른다
- **마우스 버튼**: `MB1`, `LCLK`, `MB2`, `RCLK`, `MB3`, `MCLK`, `MB4`, `MB5`
- **마우스 이동**: `MOVE_X`, `MOVE_Y`, `MOVE_UP`, `MOVE_DOWN`, `MOVE_LEFT`, `MOVE_RIGHT`
- **스크롤**: `MOVE_X`, `MOVE_Y`, `SCRL_UP`, `SCRL_DOWN`, `SCRL_LEFT`, `SCRL_RIGHT`

## 5. 콤보

- 추가, 이름 변경, 복제, 삭제
- 키보드 그림에서 누를 키 선택. 결과 동작은 모든 behavior 와 매크로를 쓸 수 있다
- 설정: `timeout-ms`, `require-prior-idle-ms`, `slow-release`, 적용 레이어

## 6. 매크로

- 추가, 복제, 삭제, 동작 순서 바꾸기(드래그)
- 이름, 노드 이름, `label`, `wait-ms`, `tap-ms` 설정
- 문장을 입력하면 키 입력 동작으로 변환
- 제어 동작: `&macro_tap`, `&macro_press`, `&macro_release`, `&macro_tap_time`, `&macro_wait_time`, `&macro_pause_for_release`
- **매개변수 매크로**(최대 2개): `&macro_param_1to1`, `_1to2`, `_2to1`, `_2to2`
  - `compatible` 과 `#binding-cells` 를 자동으로 맞춘다
  - 매크로를 키에 넣을 때 필요한 값의 종류(레이어, 키코드, 색 등)를 추론한다 [문서]
  - 받을 동작이 없거나 같은 자리에 두 번 넣는 등 잘못된 사용을 경고한다

## 7. behavior 만들기와 재설정

- 사용자 behavior 추가, 편집, 복제, 삭제, 사용 횟수 표시
- 기본 behavior 의 속성값 덮어쓰기. 예: `&mt { quick-tap-ms = <120>; };`
- hold-tap 의 `hold-trigger-key-positions` 는 키보드 그림에서 드래그로 여러 키를 고른다

새로 만들 수 있는 종류와 설정 속성이다.

| 종류 | 속성 |
|---|---|
| `zmk,behavior-hold-tap` | `bindings` (필수), `tapping-term-ms` (필수), `tapping_term_ms` (폐기 예정), `quick-tap-ms` (기본 -1), `quick_tap_ms` (폐기 예정), `global-quick-tap` (폐기 예정), `require-prior-idle-ms` (기본 -1), `flavor` (hold-preferred / balanced / tap-preferred / tap-unless-interrupted, 기본 hold-preferred), `hold-while-undecided`, `hold-while-undecided-linger`, `retro-tap`, `hold-trigger-key-positions`, `hold-trigger-on-release` |
| `zmk,behavior-mod-morph` | `bindings` (필수), `mods` (필수), `keep-mods` |
| `zmk,behavior-tap-dance` | `bindings` (필수), `tapping-term-ms` (기본 200) |
| `zmk,behavior-sticky-key` | `bindings` (필수), `release-after-ms` (필수), `quick-release`, `lazy`, `ignore-modifiers` |
| `zmk,behavior-key-repeat` | `usage-pages` (필수) |
| `zmk,behavior-key-toggle` | `toggle-mode` (on / off / flip, 기본 flip) |
| `zmk,behavior-toggle-layer` | `toggle-mode` (on / off / flip, 기본 flip) |
| `zmk,behavior-sensor-rotate` | `bindings` (필수), `tap-ms` (기본 5) |
| `zmk,behavior-sensor-rotate-var` | `bindings` (필수), `tap-ms` (기본 5) |
| `zmk,behavior-input-two-axis` | `x-input-code` (필수), `y-input-code` (필수), `trigger-period-ms` (기본 16), `delay-ms`, `time-to-max-speed-ms` (필수), `acceleration-exponent` (기본 1) |
| `zmk,behavior-mouse-key-press` | 없음 |
| `zmk,behavior-soft-off` | `hold-time-ms`, `split-peripheral-off-on-press` |
| `zmk,behavior-send-string` (실험 기능) | `text` (필수), `wait-ms`, `tap-ms`, `charmap` |

`zmk,behavior-caps-word` 는 새로 만드는 목록에 없고, 스키마에는 `continue-list` 와 `mods` 속성이 있다.

## 8. 로터리 인코더

- 레이어마다 센서별 동작을 추가, 변경, 제거
- 기본 `&inc_dec_kp`, 사용자 `sensor-rotate`, 값을 받는 `sensor-rotate-var` 지원
- GitHub 에서는 키보드 정의 파일의 센서를 자동으로 찾는다. 별도 파일로 나눈 키보드(예: Kyria)는 찾지 못하고, `status = "disabled"` 는 무시한다 [문서]

## 9. 코드 처리

시험용 키맵을 넣어 편집 전후 코드를 비교했다.

- 주석, `#define`, 알 수 없는 behavior 는 그대로 남는다 [실행]
- 레이어 코드를 키보드 모양에 맞춰 줄과 칸으로 정렬한다 [실행]
- **키 하나만 바꿔도 파일 전체를 다시 서식 처리한다.** 빈 줄과 `#include` 순서도 바뀐다 [실행]
- 필요한 `#include` 를 관리하고, 쓰지 않게 된 것은 지운다. 예: `&bt` 가 사라지자 `bt.h` 삭제 [실행]
- `// dt-formatter:` 주석으로 서식을 바꿀 수 있다 [문서]
  - `indent`, `multilineIntegerCellsIndent`, `multilineListCommaStyle`, `style="table"`

## 10. 검사와 경고

- 중복된 노드 이름, `label`, 참조 이름
- ZMK 가 이미 쓰는 이름을 다시 정의한 경우
- 레이아웃에 `row`, `col` 이 빠진 키
- 제거된 `&reset` 사용(`&sys_reset` 으로 바꾸도록 안내)
- 이름에 `pass` 나 `password` 가 들어간 매크로(비밀번호 저장 위험)
- 값이 빠진 키 표시
- 읽을 수 없는 키맵의 원인 안내: 사용자 전처리 매크로, autoshift 매크로, Miryoku, `zmk-nodefree-config`, 루트 노드 없음, `keymap` 노드 위치 오류

## 11. 설정

- 밝은·어두운 테마
- 유니코드 기호 표시, 운영체제별 기호(자동, Windows, macOS)
- Ctrl+Shift+Alt+GUI 를 hyper 로 줄여 표시. 실제 키코드는 바뀌지 않는다
- 실험 기능: Send String behavior

## 12. 지원하지 않는 것

- 키보드에 실시간 반영(ZMK Studio 방식). `&studio_unlock` 키 할당만 된다
- 펌웨어 빌드와 플래싱
- 키 배치, 블루투스 이름, RGB 사용 여부 같은 `.conf` 설정
- 사용자 전처리 매크로가 든 키맵, Miryoku, `zmk-nodefree-config` 편집
- ZMK 저장소를 그대로 복제한 구조(`apps/boards/shields/...`)
- 다른 저장소나 ZMK 모듈에 있는 키보드 정의 자동 검색
- 내장 목록에 없는 behavior 의 속성 편집. 키에 할당하고 코드를 보존하는 것은 된다
- Firefox·Safari 의 File System 방식 [문서: Chromium 계열만 지원]

GitHub 이슈에 요청이 열려 있는 항목: 키 드래그 교환(#376), 키 기준 콤보 필터(#378), 반응형 화면(#371), 블루투스 프로필 5개 초과(#212), mod-morph 기호 표시(#359).

## 13. 확인하지 못한 것

- GitHub 커밋, 브랜치 생성, 빌드 상태 표시는 실제 저장소를 바꾸게 되므로 실행하지 않았다
- File System 저장과 드래그 순서 변경은 코드로만 확인했다
- 생성된 코드로 ZMK 펌웨어를 빌드해 보지 않았다

## 부록 A. 내장 키보드 86종

A. Dux, Kinesis Advantage360, BAT43, BDN9 Rev2, BFO-9000, Boardsource 3x4 Macropad, Boardsource 5x12, BT60 V1 Soldered, BT60 V1 Hotswap, BT60 V2, BT65, BT75_V1, Chalice, Clog, Contra, Corne, Corneish Zen v2, Cradio/Sweep, CRBN Featherlight, dao, eek!, Elephant42, Ergodash, Eternal Keypad, Eternal Keypad Lefty, Ferris 0.2, Fourier Rev. 1, Glove80, Helix, Hillside46, Hummingbird, HelloWord Keyboard, Iris, Jian, Jiran, Jorne, KBDfans Tofu65 2.0, Knob Goblin, Kyria, Kyria Rev2, Kyria Rev3, Le Chiffre (stm32), Leeloo, Leeloo-Micro, Leeloo v2, Lily58, Lotus58, Blank Slate, MakerDiary m60, Microdox, MurphPad, Naked60, Nibble, nice!60, Osprette, Pancake, Planck Rev6, Preonic Rev3, QAZ, Quefrency Rev. 1, ruby-choccy, Redox, REVIUNG34, REVIUNG41, REVIUNG5, Reviung53, Romac Macropad, Romac+ Macropad, S40NC, SliceMK Ergodox, SNAP, Sofle, splitkb.com Aurora Corne, splitkb.com Aurora Helix, splitkb.com Aurora Lily58, splitkb.com Aurora Sofle, splitkb.com Aurora Sweep, Splitreus62, TG4x, Tidbit Numpad, Totem, 2% Milk, Waterfowl, TextBlade, ZMK Uno, Zodiark

## 부록 B. 인식하는 언어 헤더 177종

파일 이름은 `keys_<코드>.h` 다.

`ar` `ar_azerty` `ar_102` `as` `az` `az_standard` `az_cyrillic` `ba` `be` `bg` `bg_phonetic` `bg_latin` `bm` `dyu` `man` `bn` `bn_inscript` `bo` `bs` `bug` `chr` `chr_phonetic` `ckb` `cs` `cs_programmers` `cs_qwerty` `da` `de` `de_ibm` `de_belgian` `de_belgian_period` `de_swiss` `dsb` `dsb_extended` `dv` `dz` `el` `el_220` `el_319` `el_latin` `el_latin_220` `el_latin_319` `el_polytonic` `en_gb` `en_gb_extended` `en_india` `us_international` `dvorak` `dvorak_left` `dvorak_right` `es` `es_variation` `es_latin_american` `et` `fa` `fa_standard` `fi` `fi_sami` `fo` `fr` `fr_belgian` `fr_belgian_period` `fr_canadian_standard` `fr_canadian_french` `fr_swiss` `ga` `gd` `gn` `got` `gu` `ha` `haw` `he` `he_standard` `hi` `hi_traditional` `hu` `hu_101` `hy` `hy_phonetic` `ig` `is` `it` `it_142` `iu` `iu_latin` `jv` `ka` `ka_ergonomic` `ka_qwerty` `khb` `khb_tai_le` `kk` `kl` `km` `km_nida` `kn` `ko` `ky` `la_old_italic` `lb` `lis` `lis_standard` `lo` `lt` `lt_ibm` `lt_standard` `lv` `lv_qwerty` `lv_standard` `mi` `mk` `ml` `mn` `mn_traditional` `mn_phags_pa` `mr` `mt` `mt_101` `my` `nb` `nb_sami` `ne` `nl` `nl_period` `non` `nso` `or` `pa` `pl` `pl_programmers` `ps` `pt` `pt_abnt` `pt_abnt2` `ro` `ro_programmers` `ru` `ru_phonetic` `sah` `sat` `se` `se_finland_sweden` `si` `sk` `sk_qwerty` `sl` `so` `sq` `sr` `sr_latin` `srb` `sv` `sv_sami` `syr` `syr_phonetic` `ta` `te` `tg` `th` `th_pattachote` `tk` `tmh` `tmh_extended` `tn` `tr` `tr_f` `tt` `tzm` `ug` `uk` `uk_enhanced` `ur` `uz` `vi` `wo` `yo`

## 출처

- 배포판: https://nickcoutsos.github.io/keymap-editor/
- 저장소와 이슈: https://github.com/nickcoutsos/keymap-editor
- 위키: [Features](https://github.com/nickcoutsos/keymap-editor/wiki/Features), [Limitations](https://github.com/nickcoutsos/keymap-editor/wiki/Limitations-of-the-Keymap-Editor), [Changelog](https://github.com/nickcoutsos/keymap-editor/wiki/Changelog), [Defining keyboard layouts](https://github.com/nickcoutsos/keymap-editor/wiki/Defining-keyboard-layouts), [Devicetree Source Formatting](https://github.com/nickcoutsos/keymap-editor/wiki/Devicetree-Source-Formatting), [Discontinuing GitHub Integration](https://github.com/nickcoutsos/keymap-editor/wiki/Discontinuing-GitHub-Integration)
