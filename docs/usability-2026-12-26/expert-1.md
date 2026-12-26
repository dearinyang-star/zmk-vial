# ZMK Keymap Builder 사용자 테스트 — 고수 1 (ux-e1)

- 역할. zmk-config 를 수년간 손으로 관리했고 ZMK behavior 속성을 거의 외우는 사용자. GUI 가 만든 코드의 품질과 정확성을 따진다.
- 테스트 일자. 2026-12-26
- 앱 주소. http://localhost:18107

## 요약

좌우 분리 timeless 홈로우 모드, 매개변수 매크로, 3단 탭댄스, keep-mods 를 포함한 mod-morph, sticky key·layer, caps word 를 모두 GUI 로 만들었고 좌우 두 펌웨어가 컴파일됐다.
생성 코드는 속성·`compatible`·`#binding-cells`·키 위치(0 기반)가 정확하고 기존 주석도 보존했다.
반면 검증이 거의 없다. `kp`·`none` 같은 내장 label 을 그대로 받아 기존 바인딩 91개가 새 정의에 묶이고, GUI 에서 지울 수도 없게 된다.
존재하지 않는 behavior 나 cell 수가 틀린 바인딩도 "Keymap saved." 로 저장된다.
키캡이 이름만 보여줘 홈로우 8키가 모두 "Home …" 으로 보이는 점이 일상 사용에서 가장 거슬린다.

## 과제 결과

| 과제 | 결과 | 실제 관찰 |
|---|---|---|
| 1. 빌드 가능한 Corne 프로젝트 열기 | 성공 | 첫 화면 "Open corne · ." 한 번으로 열렸다. |
| 2. timeless 홈로우 모드 | 성공 | Definitions 에서 `hml`·`hmr` 를 만들고 8키에 할당했다. 요구한 속성이 모두 들어갔다. 고급 속성은 Behaviors 마법사에는 없다(E1-05). |
| 3. 매크로·탭댄스·mod-morph·sticky·caps word | 성공 | `wrap_key`(1 param), `td3`, `bspc_del` 생성과 할당, `&sk LSHFT`, `&sl 2`, `&caps_word` 할당. |
| 4. GUI 로 못 하는 설정 목록 | 성공 | 아래 "GUI 로 못 하는 설정" 참조. |
| 5. 생성 코드 검토 | 성공 | 문법·속성은 정확하다. 빈 블록 잔존과 블록 난립이 있다(E1-07). |
| 6. 빌드와 펌웨어 받기 | 성공 | `corne_left`·`corne_right` 모두 `succeeded`. FLASH 26.75% / 21.22%. UF2 두 개를 받았다(434,176 B / 344,576 B). 로그의 `warning` 은 `NRF_STORE_REBOOT_TYPE_GPREGRET`, `ZMK_USB` 이며 내 keymap 때문으로 보이지 않는다. |

## 최종 키맵

default_layer 에서 바꾼 키(화면 번호, 1 기반).

| 화면 번호 | 바인딩 |
|---|---|
| 14–17 | `&hml LGUI A`, `&hml LALT S`, `&hml LSHFT D`, `&hml LCTRL F` |
| 20–23 | `&hmr RCTRL J`, `&hmr RSHFT K`, `&hmr LALT L`, `&hmr RGUI SEMI` |
| 12 / 24 / 36 | `&bspc_del` / `&td3` / `&wrap_key N1` |
| 25 / 37 / 42 | `&sk LSHFT` / `&sl 2` / `&caps_word` |

Source 탭 발췌.

```
   &kp TAB   &kp Q &kp W &kp E &kp R &kp T   &kp Y &kp U  &kp I     &kp O   &kp P    &bspc_del
   &kp LCTRL &hml LGUI A &hml LALT S &hml LSHFT D &hml LCTRL F &kp G   &kp H &hmr RCTRL J  &hmr RSHFT K     &hmr LALT L   &hmr RGUI SEMI &td3
   &sk LSHFT &kp Z &kp X &kp C &kp V &kp B   &kp N &kp M  &kp COMMA &kp DOT &kp FSLH &wrap_key N1
                  &sl 2 &mo 1 &kp SPACE   &kp RET &mo 2 &caps_word
```

```dts
/ {
    behaviors {
        hml: hml {
            compatible = "zmk,behavior-hold-tap";
            #binding-cells = <2>;
            bindings = <&kp &kp>;
            tapping-term-ms = <280>;
            quick-tap-ms = <175>;
            require-prior-idle-ms = <150>;
            flavor = "balanced";
            hold-trigger-on-release;
            hold-trigger-key-positions = <6 7 8 9 10 11 18 19 20 21 22 23 30 31 32 33 34 35 36 37 38 39 40 41>;
            display-name = "Home row left";
        };
    };
};
/* hmr 는 같은 설정에 positions = <0 1 2 3 4 5 12 13 14 15 16 17 24 25 26 27 28 29 36 37 38 39 40 41> */

/ {
    macros {
        wrap_key: wrap-key {
            compatible = "zmk,behavior-macro-one-param";
            #binding-cells = <1>;
            bindings = <&kp LBKT>, <&macro_param_1to1>, <&kp MACRO_PLACEHOLDER>, <&kp RBKT>;
            display-name = "Bracket wrap";
        };
    };
};

/* td3: bindings = <&kp SEMI &kp COLON &kp SQT>; tapping-term-ms = <200>; #binding-cells = <0> */
/* bspc_del: bindings = <&kp BSPC &kp DEL>; mods = <(MOD_LSFT|MOD_RSFT)>; keep-mods = <MOD_RSFT>; */
```

검토 결과.

- include 는 기존 `behaviors.dtsi`, `keys.h`, `bt.h` 로 충분했고 추가·중복이 없었다.
- 노드 이름은 label 의 `_` 를 `-` 로 바꿔 만든다(`bspc_del: bspc-del`).
- 파일 머리의 라이선스 주석과 레이어별 ASCII 주석 표는 그대로였다. 바꾼 줄은 열 정렬이 조금 흐트러졌다.
- 빌드는 위 상태로 돌렸다. 빌드 뒤 E1-01 재현용 정의를 만들었다 지워 파일 끝에 빈 블록이 남아 있다.

## GUI 로 못 하는 설정

화면에서 찾지 못한 것이다. Source 탭에서는 직접 편집할 수 있다.

1. `#define` 위치 상수(urob 의 `KEYS_L`, `KEYS_R`, `THUMBS`)와 매크로 헬퍼. 위치는 숫자 나열만 된다.
2. `.conf`(Kconfig) 편집. 예를 들어 `CONFIG_ZMK_SLEEP`.
3. `west.yml` 외부 모듈 추가.
4. 노드 이름 지정, 만든 정의의 `Devicetree label` 변경(readonly).
5. 폼에 없는 임의 속성 추가.
6. 내장 behavior override 는 `mt lt sk sl kt tog key_repeat caps_word soft_off mmv msc inc_dec_kp gresc` 만 된다.

combo 의 timeout·prior idle·slow release·레이어 제한과 conditional layer 는 GUI 에 있다.

## 수정이 필요한 부분

### E1-01 내장 behavior 이름을 `Devicetree label` 로 저장할 수 있고, 저장 후 GUI 로 지울 수 없다

- 심각도. 치명
- 유형. 버그
- 재현 단계.
  1. Custom behaviors > Definitions > New definition > `Tap Dance`.
  2. `Display name` = `Dup test`, `Devicetree label` = `kp`, `bindings` = `&kp A &kp B`.
  3. `Save definition`.
  4. 만들어진 항목을 열고 `Delete definition`.
- 기대 결과. "That behavior label already exists." 로 거부한다(`hml` 을 다시 쓰면 이 문구가 나온다).
- 실제 결과. "Keymap saved." 로 저장되고 `kp: kp { compatible = "zmk,behavior-tap-dance"; … }` 가 생긴다. 목록에 "Dup test (91)" 로 표시돼 기존 `&kp` 전부가 이 정의를 쓰는 것으로 집계된다. 삭제하면 "This behavior is still referenced. Remove its bindings before deleting it." 가 뜬다. Source 에서 블록을 직접 지워야 복구된다. 이 상태에서 `Check syntax` 도 "Devicetree syntax check passed." 였다.
- 재현 여부. 재현됨(`kp` 와 `none` 두 번).
- 원인. `server/behavior_catalog.py:174` 는 override 가능한 목록(`BUILTINS`, `server/behavior_schema.py:28-30`)과 파일 안 label 만 검사한다. `kp`, `mo`, `to`, `bt`, `none`, `trans` 등은 빠져 있다. 삭제 검사(`server/behavior_catalog.py:140`)는 `&<label>` 문자열을 참조로 센다.
- 제안. ZMK 내장 label 전체를 예약어로 막는다. 이 상태의 빌드는 돌리지 않았으며 label 중복으로 실패할 것으로 추정한다.

### E1-02 잘못된 바인딩이 아무 경고 없이 저장된다

- 심각도. 높음
- 유형. 버그
- 재현 단계. 키 1 선택 > `ZMK binding` 에 입력 > `Apply binding`. 입력값은 `&nonexist A`, `&hml LGUI`(cell 1개 부족), `&kp NOTAKEY`, `&mo 9`(없는 레이어).
- 기대 결과. 알 수 없는 behavior, cell 수 불일치, 레이어 범위 초과를 거부하거나 경고한다.
- 실제 결과. 넷 다 "Keymap saved.", "Current binding is saved." 로 끝난다.
- 재현 여부. 재현됨(`&nonexist A`, `&hml LGUI` 는 두 번, 나머지는 1회 관찰).
- 원인. `server/keymap.py:10` 의 정규식과 `server/keymap.py:166` 의 괄호 검사뿐이다. `Check syntax` 는 파서 오류만 본다(`server/source_syntax.py:77`).
- 제안. 정의된 label·`#binding-cells`·레이어 수로 저장 시점에 검사한다. keycode 는 알려진 목록에 없으면 경고한다.

### E1-03 키캡이 custom behavior 의 이름만 보여준다

- 심각도. 높음
- 유형. 사용성
- 재현 단계. `hml`·`hmr` 를 홈로우에 할당하고 Keymap 탭을 본다.
- 기대 결과. 탭 키(`A`)를 크게, 홀드(`GUI`)와 behavior 이름을 작게 보여준다.
- 실제 결과. 8키가 모두 "Home …" 으로 잘려 어느 키가 A 인지 알 수 없다. `&bspc_del` 은 "Backs…", `&wrap_key N1` 은 "Brack…" 이고 매개변수가 안 보인다. 툴팁에는 `Home row left · &hml LGUI A` 가 있다.
- 재현 여부. 재현됨.
- 원인. `web/builder.js:588` 의 `customName || displayBinding(binding)` 이 이름이 있으면 인자를 버린다.
- 제안. hold-tap 은 2단 라벨(tap/hold)로 그린다.

### E1-04 `&sk`·`&sl` 이 `&kp`·`&mo` 와 똑같이 보인다

- 심각도. 중간
- 유형. 사용성
- 재현 단계. 키 25 에 `&sk LSHFT`, 키 37 에 `&sl 2` 를 할당한다.
- 기대 결과. sticky 표시가 있다.
- 실제 결과. 키 25 는 "LSHFT", 키 37 은 "2" 다. 키 41 의 `&mo 2` 도 "2" 라 구별되지 않는다. 반대로 `&caps_word` 는 원문이 잘려 "&caps…" 로 보인다.
- 재현 여부. 재현됨.
- 원인. `web/builder.js:45-50` `displayBinding` 이 `&kp` 외에도 인자만 남긴다.
- 제안. `sk`, `sl`, `mo`, `to`, `tog` 접두 라벨이나 아이콘을 붙인다.

### E1-05 hold-tap 을 만드는 곳이 두 군데이고 마법사에는 핵심 속성이 없다

- 심각도. 중간
- 유형. 사용성
- 재현 단계. Custom behaviors > Behaviors > `Hold-Tap`.
- 기대 결과. 홈로우 모드 속성을 설정하거나 Definitions 로 안내한다.
- 실제 결과. "Hold threshold (ms)" 와 "If another key interrupts" 만 있다. `quick-tap-ms`, `require-prior-idle-ms`, `hold-trigger-key-positions` 는 Definitions 탭의 `Behavior type` 을 바꿔야 나오고 안내가 없다. Definitions 의 첫 화면은 `Tap Dance` 다.
- 재현 여부. 재현됨.
- 제안. 마법사에 "Advanced" 링크를 두거나 두 편집기를 합친다.

### E1-06 키 번호는 1 기반, 속성값은 0 기반인데 설명이 없다

- 심각도. 중간
- 유형. 문구
- 재현 단계. Definitions > `Hold-Tap` > `Pick hold trigger positions` 에서 "Key 7" 을 누른다.
- 기대 결과. 화면 번호와 소스 번호가 같거나 차이를 알려준다.
- 실제 결과. `hold-trigger-key-positions` 에 `<6 …>` 이 들어간다. 값은 정확하지만, 손으로 입력할 때 화면 번호를 그대로 치면 한 칸씩 밀린다.
- 재현 여부. 재현됨.
- 원인. `web/builder.js:572`, `web/builder.js:588`, `web/builder.js:96` 이 `index + 1` 을 표시한다.
- 제안. ZMK 관례대로 0 기반으로 보여주거나 입력칸 아래에 "0 부터 셉니다" 를 적는다.

### E1-07 정의마다 루트 블록이 새로 붙고, 삭제하면 빈 블록이 남는다

- 심각도. 낮음
- 유형. 사용성
- 재현 단계. 정의를 여러 개 만든 뒤 참조 없는 정의를 삭제하고 Source 를 본다.
- 기대 결과. 기존 `behaviors` 블록에 합치고, 삭제하면 빈 블록도 지운다.
- 실제 결과. `/ { behaviors { … }; };` 가 정의 수만큼 생긴다. 삭제 후 파일 끝에 빈 `/ { behaviors { }; };` 가 남는다. 컴파일에 영향이 있는지는 확인하지 않았다.
- 재현 여부. 1회 관찰(빈 블록), 블록 난립은 재현됨.
- 원인. `server/behavior_catalog.py:119-124` `block()` 은 항상 새 루트를 덧붙이고, 삭제(`server/behavior_catalog.py:142`)는 노드만 잘라낸다.

### E1-08 매크로 매개변수 입력이 빈 텍스트칸이다

- 심각도. 낮음
- 유형. 사용성
- 재현 단계. 키 선택 > `Custom behavior` = `Bracket wrap`.
- 기대 결과. `hml` 처럼 키 선택기가 나온다.
- 실제 결과. "Parameter 1" 빈 칸만 있다. `Apply binding` 은 비활성인데 이유를 말하지 않고 "Pending change. Apply binding to save it to this keymap." 가 표시된다.
- 재현 여부. 1회 관찰.
- 원인. `web/custom-behaviors.js:231`.

### E1-09 Bindings 패널의 내용이 카드 밖으로 넘친다

- 심각도. 낮음
- 유형. 사용성
- 재현 단계. 창 폭 약 1770px 에서 custom behavior 가 있는 키를 선택한다.
- 실제 결과. `Custom behavior` 선택칸, Tap/Hold, "Find a key" 상자가 오른쪽 카드 테두리를 약 25px 넘어간다.
- 재현 여부. 재현됨(키 36, 키 14).

## 잘 된 점

- 요구한 hold-tap 속성이 모두 폼에 있고, 코드에 그대로 반영된다.
- 키 위치를 그림에서 눌러 고를 수 있고 값은 0 기반으로 정확하다.
- `Duplicate` 로 `hml` 에서 `hmr` 를 빠르게 만들 수 있다.
- 기존 주석과 서식을 보존하고 바꾼 바인딩만 고친다.
- 매크로 편집의 `macro_tap`·`macro_param_1to1` 바로가기와 `#binding-cells` 자동 결정이 편하다.
- hold-tap 키 할당 시 Tap/Hold 를 나눠 고르는 UI 가 좋다.
- Source 에서 고치고 `Check & apply` 로 복구할 수 있었다.
- 빌드가 좌우 대상별 상태와 로그, 다운로드를 분명하게 보여준다.

## 확인하지 못한 것

- 실기기 동작 전부(홈로우 타이밍, sticky, caps word 등).
- E1-01·E1-02 의 잘못된 상태로 빌드했을 때의 결과.
- `Properties` 의 "Hold-Tap defaults" 저장 영향. 소스(`server/timing.py:141-150`)로 보면 `hml`·`hmr` 를 포함한 모든 hold-tap 뒤에 덮어쓰기 블록을 붙인다. 화면에도 "for all Hold-Tap behaviors" 라고 적혀 있지만 눌러보지 않았다.
- combo, conditional layer, encoder 의 저장 결과.
- 삭제 확인창을 처리하다가 한 번 페이지가 멈추고 "Failed to fetch" 가 떴다. 브라우저 자동화의 대화상자 처리 탓으로 보여 결함에 넣지 않았다.
