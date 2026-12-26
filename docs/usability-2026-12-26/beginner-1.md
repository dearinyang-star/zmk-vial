# 사용성 테스트 보고서 — ux-b1 (초보 사용자)

- 역할: 첫 스플릿 키보드(Corne)를 막 산 사무직 사용자. 프로그래밍·펌웨어·ZMK·GitHub·레이어를 모른다.
- 테스트 일자: 2026-12-26
- 앱 주소: http://localhost:18101
- 브라우저: ego-browser (task space `ux-b1`)

## 요약

프로젝트 열기, Tab→Esc 변경, 저장, 펌웨어 빌드·다운로드까지는 도움 없이 끝낼 수 있었다. 다만 화면이 ZMK 용어와 코드(`&mo 1`, `LANG_HANGEUL`, `N1`, `▽`)를 그대로 보여 줘서, 한/영 키 선택과 숫자 입력 방법은 추측해야 했다. 특히 레이어 전환 키가 키캡에 `1`, `2`로만 표시돼 숫자 키로 읽힌다. 실행 취소는 없고, 받은 `.uf2` 파일을 키보드에 넣는 방법도 안내하지 않는다.

## 과제 결과

| 과제 | 결과 | 실제 관찰 |
|---|---|---|
| 1. 내 Corne 키맵 열기 | 성공 | 첫 화면의 `Ready-to-import folders` 아래 `Open corne · .` 버튼으로 열었다. 버튼 이름의 `· .`은 뜻을 알 수 없었다. |
| 2. Tab → Esc | 성공 | 키 클릭 → `Find a keycode or behavior`에 `esc` → `ESC` → `Apply binding`. `Keymap saved.` 표시를 확인했다. 후보 4개(`ESC`, `ESCAPE`, `C_MENU_ESCAPE`, `C_MENU_ESC`)의 차이는 설명이 없다. |
| 3. 엄지 키에 한/영 지정 | 부분 성공 | 오른쪽 끝 엄지 키(Key 42, `RALT`)에 `LANG_HANGEUL`을 지정했다. `한/영`, `한영`, `한글`, `hangul`, `korean` 검색은 모두 결과가 없었다. `hangeul` 또는 `lang`을 알아야 한다. 이 선택이 Windows/Mac에서 맞는지 화면만으로는 판단할 수 없었다. |
| 4. 숫자 입력 방법 알아내기 | 부분 성공 | `lower_layer` 탭에서 `N1`~`N0`을 찾았다. 그 화면으로 가려면 `1`이라고 적힌 엄지 키를 **누른 채로** 눌러야 한다는 설명은 어디에도 없다. `&mo 1`을 보고 추측했다. |
| 5. 실수한 키 되돌리기 | 부분 성공 | Key 2를 `Q`→`W`로 바꿔 적용했다. 실행 취소·되돌리기 버튼은 없고 `Cmd+Z`로도 키맵이 바뀌지 않았다. 원래 값이 `Q`였음을 기억해 다시 지정했다. |
| 6. 저장 확인·펌웨어 받기 | 부분 성공 | 새로고침 후 변경이 유지됐다. `Build firmware` 성공, `.uf2` 2개를 받았다. 받은 뒤 안내는 한 문장뿐이라 키보드에 넣는 방법은 알 수 없었다. |

## 최종 키맵

설정한 내용 (`default_layer`만 변경)

| 위치 | 변경 전 | 변경 후 |
|---|---|---|
| Key 1 (왼쪽 위) | `&kp TAB` | `&kp ESC` |
| Key 42 (오른쪽 끝 엄지) | `&kp RALT` | `&kp LANG_HANGEUL` |
| Key 2 (실수 시험 후 복구) | `&kp Q` | `&kp Q` |

Source 탭 발췌 (`config/corne.keymap`)

```
default_layer {
// |  TAB |  Q  |  W  |  E  |  R  |  T  |   |  Y  |  U   |  I  |  O  |  P  | BSPC |
...
   &kp ESC   &kp Q &kp W &kp E &kp R &kp T   &kp Y &kp U  &kp I     &kp O   &kp P    &kp BSPC
   &kp LCTRL &kp A &kp S &kp D &kp F &kp G   &kp H &kp J  &kp K     &kp L   &kp SEMI &kp SQT
   &kp LSHFT &kp Z &kp X &kp C &kp V &kp B   &kp N &kp M  &kp COMMA &kp DOT &kp FSLH &kp ESC
                  &kp LGUI &mo 1 &kp SPACE   &kp RET &mo 2 &kp LANG_HANGEUL
```

- 파일 안의 주석 표는 여전히 `TAB`으로 적혀 있다(기존 주석이 갱신되지 않음).
- `lower_layer`, `raise_layer`의 Key 42는 `&kp RALT` 그대로다. 숫자·기호 키를 누른 상태에서는 그 자리가 한/영이 아니다. 화면은 이 점을 알려 주지 않는다.

## 수정이 필요한 부분

### B1-01 레이어 전환 키가 숫자 `1`, `2`로만 표시된다
- 심각도: 높음 / 유형: 사용성
- 재현 단계: Corne 프로젝트를 열고 `default_layer`의 아래쪽 엄지 키를 본다.
- 기대 결과: "누르고 있으면 Lower(숫자) 레이어"처럼 전환 키임을 알 수 있다.
- 실제 결과: 키캡에 `1`, `2`만 크게 보인다. 모서리에는 위치 번호(`38`, `41`)도 있어 숫자가 두 개씩 보인다. 선택하면 `Saved in config/corne.keymap · &mo 1`만 나온다. "레이어"가 무엇인지, `0 default_layer`·`1 lower_layer` 탭과 어떤 관계인지 설명이 없다.
- 재현 여부: 재현됨
- 제안: 키캡을 `Hold → Lower`처럼 표시한다. Layers 제목 아래에 "레이어 = 특정 키를 누르는 동안 바뀌는 키 배치" 한 줄을 넣는다. 레이어 탭을 고르면 "이 배치는 ○번 키를 누르는 동안 동작"이라고 알려 주고 해당 키를 강조한다.

### B1-02 한/영 키를 찾을 수 없고, 어떤 코드를 골라야 하는지 알 수 없다
- 심각도: 높음 / 유형: 기능 부족
- 재현 단계: 엄지 키 선택 → `Find a keycode or behavior`에 `한영`, `한/영`, `한글`, `hangul`, `korean`을 입력한다.
- 기대 결과: "한/영" 키가 나오고 OS별 안내가 있다.
- 실제 결과: `No matches. Enter a custom binding above.`가 나온다. `lang`으로 검색하면 `LANGUAGE_1`, `LANG1`, `LANG_HANGEUL`, `LANGUAGE_2`, `LANG2`, `LANG_HANJA` … `LANG9`까지 설명 없이 나열된다. 마우스를 올려도 `&kp LANG1` 같은 코드만 있다. 기존 `RALT`가 Windows에서 한/영으로 쓰이는지도 알 수 없다.
- 재현 여부: 재현됨
- 제안: `한영`·`한글`·`hangul` 검색 별칭을 추가한다. 키마다 사람이 읽는 이름("한/영 (LANG1)")과 Windows/Mac 주의점을 한 줄로 붙인다.

### B1-03 실행 취소·되돌리기가 없다
- 심각도: 높음 / 유형: 기능 부족
- 재현 단계: Key 2에 `W` 지정 → `Apply binding` → 되돌릴 방법을 찾는다(`Cmd+Z`, Keymap·Source 탭).
- 기대 결과: 실행 취소 버튼 또는 "원래 값으로" 기능이 있다.
- 실제 결과: `Keymap saved.`로 즉시 저장되고, 이전 값(`Q`)은 화면에서 사라진다. 버튼이 없고 `Cmd+Z`도 키맵에는 영향이 없다. 원래 값을 기억하지 못하면 복구할 수 없다.
- 재현 여부: 재현됨(버튼 부재를 여러 화면에서 확인, `Cmd+Z`는 1회 시도)
- 제안: Undo/Redo와 `Cmd/Ctrl+Z`를 지원한다. 최소한 "Keymap saved." 옆에 `Undo`를 둔다. 프로젝트를 처음 연 상태로 되돌리는 기능도 둔다.

### B1-04 받은 `.uf2` 파일을 키보드에 넣는 방법을 안내하지 않는다
- 심각도: 높음 / 유형: 문구
- 재현 단계: `Build` 탭 → `Build firmware` → 성공 후 파일을 받는다.
- 기대 결과: 키보드를 USB로 연결하고, 부트로더로 들어가고, 파일을 복사하는 순서가 나온다.
- 실제 결과: `Download the firmware for each half, then flash each file to its matching half.` 한 문장뿐이다. 초보자는 `flash`가 무엇인지, 리셋 버튼을 어떻게 누르는지, 어떤 드라이브에 복사하는지 모른다. 다운로드 후에도 화면 변화가 없다.
- 재현 여부: 재현됨
- 제안: 보드(`nice_nano_v2`)에 맞는 단계별 안내를 성공 화면에 한국어/영어로 보여 준다(예: USB 연결 → 리셋 두 번 → 나타난 드라이브에 해당 쪽 `.uf2` 복사 → 반대쪽 반복). 실기기 절차는 문서로 검증한 뒤 넣는다.

### B1-05 키캡 라벨이 코드 약어이고 잘려서 읽을 수 없다
- 심각도: 중간 / 유형: 접근성
- 재현 단계: `default_layer`와 `lower_layer`를 본다.
- 기대 결과: `Esc`, `,`, `Enter`, `한/영`, `BT 1`처럼 구분해 읽을 수 있다.
- 실제 결과: `COM...`, `LANG...`, `BT_SE...`(블루투스 키 5개가 모두 같게 보임)로 잘린다. `SEMI`, `SQT`, `FSLH`, `BSPC`, `RET`, `LGUI`, `N1`, `▽`는 초보자가 뜻을 모른다. 방금 지정한 한/영 키도 `LANG...`라 확인이 안 된다.
- 재현 여부: 재현됨
- 제안: 키캡용 짧은 표시 이름(기호·아이콘)을 쓰고, `▽`에는 "아래 레이어 그대로" 툴팁을 붙인다.

### B1-06 `Apply binding` 전에 다른 키를 누르면 선택이 경고 없이 사라진다
- 심각도: 중간 / 유형: 사용성
- 재현 단계: Key 42 선택 → `LANG_HANGEUL` 클릭 → 적용하지 않고 Key 40 클릭 → Key 42 다시 클릭.
- 기대 결과: 자동 적용하거나, 적용하지 않은 변경이 있다고 알려 준다.
- 실제 결과: `Pending change. Apply binding to save it to this keymap.` 상태였던 선택이 사라지고 `&kp RALT` / `Current binding is saved.`로 돌아간다. 키를 여러 개 바꾸면 바뀐 줄 알고 지나칠 수 있다.
- 재현 여부: 재현됨(2회)
- 제안: 후보를 클릭하면 바로 적용(B1-03의 Undo와 함께)하거나, 이동 전에 확인을 받는다.

### B1-07 `Compose a ZMK binding`이 현재 키의 동작을 반영하지 않는다
- 심각도: 낮음 / 유형: 사용성
- 재현 단계: `&mo 1`(Key 38) 또는 `&mo 2`(Key 41) 선택 → `Compose a ZMK binding`을 연다.
- 기대 결과: `Behavior`가 `Momentary layer`로 채워져 있다.
- 실제 결과: `Behavior: Key press`가 표시된다. 초보자는 이 키가 일반 키라고 오해할 수 있다.
- 재현 여부: 재현됨(Key 38, Key 41)
- 제안: 선택한 키의 현재 binding으로 초기화한다.

### B1-08 검색 결과와 동작 목록에 설명이 없다
- 심각도: 낮음 / 유형: 문구
- 재현 단계: `Behaviors` 분류를 열거나 `esc`를 검색한다.
- 기대 결과: 각 항목이 무엇을 하는지 알 수 있다.
- 실제 결과: `&trans`, `&none`, `&mo 1`, `&tog 1`, `&lt 1 SPACE`, `&mt LSHFT A`, `C_MENU_ESCAPE` 등이 코드만 나열된다.
- 재현 여부: 재현됨
- 제안: 항목 아래나 툴팁에 쉬운 설명을 붙이고, 자주 쓰는 키를 앞에 둔다.

### B1-09 첫 화면에서 내가 눌러야 할 것이 덜 분명하다
- 심각도: 낮음 / 유형: 문구
- 재현 단계: 앱 첫 화면을 연다.
- 기대 결과: "내 키보드 열기"가 가장 눈에 띈다.
- 실제 결과: 강조색 버튼은 `Import project`(GitHub URL 입력용)다. 내 키보드는 `Open corne · .`라는 작은 버튼이다. `Ready-to-import folders`, `Mounted folder`, `Open demo`의 차이도 알기 어렵다.
- 재현 여부: 재현됨
- 제안: `Open corne`를 주 버튼으로 올리고 `· .`을 없앤다. GitHub·붙여넣기는 "다른 방법"으로 접는다.

## 잘 된 점

- 실제 Corne 모양의 배치도에서 바꿀 키를 바로 찾아 클릭할 수 있다.
- `Pending change...` / `Current binding is saved.` / `Keymap saved.`로 저장 상태를 알 수 있다.
- `esc` 검색으로 Esc를 바로 찾았다.
- 새로고침해도 열었던 프로젝트와 변경이 그대로다.
- 빌드 화면에 좌우 대상이 미리 선택돼 있어 `Build firmware` 한 번으로 끝났다. 진행 상태가 자동 갱신되고, 결과가 `Left half` / `Right half`로 구분된다.

## 확인하지 못한 것

- 받은 `.uf2`(`corne_left…` 421,376바이트, `corne_right…` 344,576바이트)의 실기기 동작.
- `LANG_HANGEUL`이 실제 Windows/Mac에서 한/영 전환으로 동작하는지.
- `Layouts`, `Quick assign`, `Edit combos`, `Custom behaviors`, `Properties`, `GitHub`·`Paste keymap` 가져오기는 과제 범위 밖이라 시험하지 않았다.
- 좁은 화면(모바일·작은 노트북)에서의 배치.
