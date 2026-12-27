# ZMK Keymap Builder 사용자 테스트 — 초보 2 (ux2-b2)

- 역할. Vial 로 키 몇 개를 바꿔 본 적만 있는 ZMK 입문자 (코드를 읽지 못함)
- 테스트 일자. 2026-12-26
- 앱 주소. http://localhost:18102

## 요약

과제 6개를 모두 끝냈고, 좌우 펌웨어(UF2) 빌드와 다운로드까지 성공했다. 데모와 실제 프로젝트의 차이는 첫 화면 안내문으로 바로 이해했다. 가장 헷갈린 것은 키코드 선택이다. 설명 없는 코드명이 여러 개 나오고, "volume up" 으로 검색하면 Media 분류에 있는 `C_VOL_UP` 이 빠진다. 팔레트를 눌러도 바로 적용되지 않는 점, Quick assign 에서 `Esc` 가 키로 저장되고 되돌리기가 없는 점도 Vial 과 달라 당황스러웠다.

## 과제 결과

| 과제 | 결과 | 실제 관찰 |
|---|---|---|
| 1. 데모와 실제 프로젝트 구분, 빌드 가능한 쪽 열기 | 성공 | "The Corne demo is for practicing keymap editing. For firmware and board settings, open a ZMK project." 를 보고 `Open corne · .` 를 눌렀다 |
| 2. lower 레이어에 화살표 4개 | 성공 | H J K L 자리에는 이미 화살표가 있어 N M , . 자리에 `LEFT DOWN UP RIGHT` 를 지정했다. 키마다 `Apply binding` 이 필요했다 |
| 3. raise 레이어에 볼륨·음소거·재생 | 성공 | 14~17번 키에 `C_VOL_UP C_VOL_DN C_MUTE C_PP`. "volume", "mute", "play" 검색은 된다. 다만 B2-01, B2-03 |
| 4. 연속 지정 5키 | 성공 (실수 포함) | `Quick assign` 으로 26~30번을 연속 변경했다. 30번에는 `Esc` 를 누른 것이 그대로 저장됐다 (B2-02) |
| 5. 레이어 이름 Arrows, Media | 성공 | `Layer settings` 를 펼쳐야 `Rename layer` 가 보인다. 이름은 탭과 `MO` 키 라벨에도 반영됐다 |
| 6. 저장 확인과 빌드 | 성공 | "Keymap saved." 를 확인했고 새로고침 후에도 유지됐다. 좌우 모두 `succeeded`, UF2 2개를 받았다 |

## 최종 키맵

- lower(`Arrows`). 31~34번(N M , .)을 `&trans` 에서 화살표로 바꿨다. 19~22번 화살표는 원래 있던 것이다.
- raise(`Media`). 14~17번 볼륨·음소거·재생, 26~28번 `F1 F2 F3`, 29번 `A`, 30번 `ESC`. 18번은 `Esc` 재현 때 바뀐 것을 `&trans` 로 되돌렸다.

Source 탭 발췌.

```
lower_layer { display-name = "Arrows";
...
   &kp LSHFT  &trans  &trans  &trans  &trans  &trans   &kp LEFT &kp DOWN &kp UP &kp RIGHT &trans &trans

raise_layer { display-name = "Media";
...
   &kp LCTRL &kp C_VOL_UP &kp C_VOL_DN &kp C_MUTE &kp C_PP &trans   &kp MINUS &kp EQUAL &kp LBKT &kp RBKT &kp BSLH &kp GRAVE
   &kp LSHFT &kp F1 &kp F2 &kp F3 &kp A &kp ESC   &kp UNDER &kp PLUS &kp LBRC &kp RBRC &kp PIPE &kp TILDE
```

## 수정이 필요한 부분

### B2-01. "volume up" 검색에 `C_VOL_UP` 이 나오지 않는다
- 심각도. 높음 / 유형. 버그(검색) / 재현. 재현됨 (`volume up`, `Volume Up`, `volume down`)
- 재현 단계. raise 레이어에서 키를 선택하고 `Find a keycode or behavior` 에 `volume up` 을 입력한다.
- 기대 결과. `volume` 검색과 Media 분류에서 맨 앞에 나오는 `C_VOL_UP` 이 나온다.
- 실제 결과. `K_VOLUME_UP · K_VOL_UP · VOLU` 만 나온다. `volume down` 도 `K_VOLUME_DOWN · K_VOL_DN · VOLD` 만 나온다. 초보는 이 셋 중 하나를 고르게 된다. `K_` 계열이 실기기와 OS 에서 동작하는지는 확인하지 못했다.
- 제안. 여러 단어 검색에서 `C_` 계열도 일치시키고, 권장 코드를 맨 위에 둔다.

### B2-02. Quick assign 에서 `Esc` 가 `&kp ESC` 로 저장되고 되돌릴 수 없다
- 심각도. 높음 / 유형. 사용성 / 재현. 재현됨 (30번, 18번 두 번)
- 재현 단계. `Quick assign` 을 켜고 키를 선택한 뒤, 취소하려고 `Esc` 를 누른다.
- 기대 결과. 연속 지정 모드가 끝나거나 선택이 풀린다. 잘못 바꿨다면 되돌릴 수 있다.
- 실제 결과. 선택한 키가 `&kp ESC` 로 바로 저장되고 다음 키로 넘어간다. 화면에서 Undo·Revert 버튼을 찾지 못했다. 원래 값(`&trans`)은 기억해서 `Behaviors` 분류에서 다시 골라야 했다. 안내문 "Select a key, then type or choose a palette entry to save and advance." 에는 빠져나가는 방법이 없다.
- 제안. 되돌리기(Undo)를 추가한다. `Esc` 는 모드 종료로 쓰고 Esc 키는 팔레트에서 고르게 하거나, 최소한 안내문에 명시한다.

### B2-03. 키코드와 behavior 에 설명이 없어 고를 근거가 없다
- 심각도. 중간 / 유형. 사용성·문구 / 재현. 재현됨
- 재현 단계. `volume`, `play` 를 검색하거나 `Behaviors` 분류를 연다.
- 기대 결과. "볼륨 올리기", "투명(아래 레이어 키 사용)" 같은 설명이 보인다.
- 실제 결과. `volume` 은 `C_VOL_UP · C_VOL_DN · K_VOLUME_UP · K_VOL_UP · VOLU · … · M_VOLU` 12개, `play` 는 `C_PP · C_PLAY · C_RANDOM_PLAY · C_SHUFFLE · C_PLAY_PAUSE · M_PLAY` 6개가 코드명만 나온다. 마우스를 올려도 `&kp C_VOL_UP` 형태뿐이다. `Behaviors` 는 `&trans &none &mo 1 &tog 1 &lt 1 SPACE &mt LSHFT A` 처럼 문법만 보인다. `sound` 검색은 "No matches. Enter a custom binding above." 이다.
- 제안. 버튼에 사람이 읽는 이름을 함께 표시하고 같은 뜻의 별칭은 하나로 묶는다.

### B2-04. 팔레트를 눌러도 바로 적용되지 않는다
- 심각도. 중간 / 유형. 사용성 / 재현. 재현됨
- 재현 단계. 키를 선택하고 팔레트에서 `LEFT` 를 누른다.
- 기대 결과. Vial 처럼 키 그림이 바로 바뀐다.
- 실제 결과. 키 그림은 그대로이고 "Pending change. Apply binding to save it to this keymap." 이 뜬다. 키 하나에 클릭이 3번 이상 든다. 적용 전에 다른 키를 누르면 "Discard the unapplied binding changes?" 확인창이 뜬다(손실 방지는 된다). 즉시 적용은 `Quick assign` 을 켜야만 되는데, 이름만으로는 그 뜻인지 알기 어려웠다.
- 제안. 팔레트 선택 시 바로 적용하는 것을 기본으로 하거나, 선택 중인 값을 키 그림에 미리 보여 준다.

### B2-05. Quick assign 중에는 저장 완료 표시가 보이지 않는다
- 심각도. 중간 / 유형. 사용성 / 재현. 재현됨
- 재현 단계. `Quick assign` 으로 키를 바꾼다.
- 기대 결과. 일반 적용처럼 "Keymap saved." 가 보인다.
- 실제 결과. 탭 오른쪽 상태 자리가 비어 있다. 키 그림은 바뀌지만 저장됐는지는 오른쪽 패널의 "Current binding is saved."(다음 키 기준)로 짐작해야 한다.
- 제안. 연속 지정에서도 "Key 27 → F2 saved" 같은 표시를 남긴다.

### B2-06. 펌웨어를 받은 뒤 굽는 방법 안내가 없다
- 심각도. 중간 / 유형. 기능 부족(안내) / 재현. 재현됨
- 재현 단계. 빌드 성공 화면을 본다.
- 기대 결과. 부트로더 진입 방법과 파일을 어디에 복사하는지 알 수 있다.
- 실제 결과. "Download the firmware for each half, then flash each file to its matching half." 뿐이다. 입문자는 "flash" 를 어떻게 하는지 모른다.
- 제안. 보드별 짧은 안내(USB 연결, 리셋 두 번, 나타난 드라이브에 UF2 복사)나 ZMK 문서 링크를 붙인다.

### B2-07. 일부 키 라벨이 잘리거나 코드명으로 보인다
- 심각도. 낮음 / 유형. 사용성 / 재현. 재현됨
- 재현 단계. default 레이어의 37·42번, raise 레이어의 17번 키를 본다.
- 실제 결과. `Left Win / Command` 는 "Left …", `Right Alt` 는 "Right …" 로 잘려 구분할 수 없다. 볼륨·음소거는 `Vol+ Vol− Mute` 로 보이는데 재생/일시정지만 `C_PP` 이다.
- 제안. `GUI`, `RAlt` 같은 짧은 라벨과 `Play/Pause` 표시를 쓴다.

### B2-08. 레이어 이름 바꾸기를 찾기 어렵다
- 심각도. 낮음 / 유형. 사용성 / 재현. 재현됨
- 실제 결과. 키보드 그림 아래 접힌 `Layer settings` 안에만 있고, 펼치면 버튼 일부가 화면 아래로 밀린다. 레이어 탭 근처에는 표시가 없다.
- 제안. 레이어 탭 옆에 이름 수정 버튼을 둔다.

### B2-09. 다듬을 점
- 심각도. 낮음 / 유형. 문구·사용성 / 재현. 재현됨
- `Open corne · .` 의 `· .` 는 무슨 뜻인지 알 수 없다.
- 빌드 로그가 자동으로 펼쳐지는데 최신 줄로 따라가지 않아 처음 부분만 보인다(실행 중 `scrollTop 0 / scrollHeight 3394`).
- 변경할 것이 없어 비활성인 `Apply binding` 이 색 때문에 누를 수 있는 것처럼 보인다.

## 잘 된 점

- 첫 화면에서 데모와 실제 프로젝트의 차이를 문장으로 알려 준다.
- 적용하지 않은 변경은 노란 안내와 확인창으로 지켜 준다.
- 일상어 "volume", "mute", "play" 검색이 되고, `Media` 분류에는 꼭 필요한 6개만 있어 고르기 쉽다.
- `Quick assign` 은 팔레트와 실제 타이핑을 모두 받아 빠르게 채워진다.
- 레이어 이름을 바꾸면 `MO` 키 라벨에도 반영돼 어느 키가 어느 레이어인지 알기 쉽다.
- 빌드 화면이 좌우 대상을 미리 체크해 두고, 결과를 좌우로 나눠 다운로드 링크로 준다.

## 확인하지 못한 것

- 실기기에 굽지 않았으므로 키 동작(특히 볼륨·재생 코드의 OS 호환성)은 확인하지 못했다. 다운로드한 UF2 는 파일 생성과 `UF2` 헤더(왼쪽)만 확인했다.
- 데모(`Open demo`)는 열지 않았다.
- 테스트 중 브라우저의 Vimium 확장 오버레이가 클릭을 가로챈 적이 있다. 앱 결함이 아니어서 제외했다.
