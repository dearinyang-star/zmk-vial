# KeymapDB ZMK 배열 조사

2026-12-24에 KeymapDB의 공개 목록 9페이지와 [카탈로그 소스 커밋](https://github.com/precondition/keymapdb/tree/20bfae7d634a0eb68e4ed6018c9ee2cc713a3328/src/posts/keymaps)을 대조했습니다. 공개 항목 153개 중 펌웨어 목록에 ZMK가 포함된 게시물은 35개였습니다. 키보드 이름 19개에서 `keyboard`와 `keyCount`가 같은 항목을 합치면 아래 23개 조합입니다.

| KeymapDB 이름 | 게시물의 키 수 | 앱에 포함한 배열 | 좌표 또는 배치 근거 |
| --- | --- | --- | --- |
| Ahokore | 34 | 34, 36 | [Ahokore 설정의 36개 바인딩](https://github.com/alterecco/ahokore-zmk-config/tree/9a242a1/config/boards/arm/ahokore)과 [게시물 그림](https://keymapdb.com/keymaps/alterecco-zmk/) |
| ANSI | 31 | Naginata 31, ANSI 60% 61 | [Naginata v16 그림](https://keymapdb.com/keymaps/naginata/)의 30개 입력 위치와 공유 Space, [ZMK ANSI 60% 좌표](https://github.com/zmkfirmware/zmk/blob/603bc3c/app/dts/layouts/common/60percent/ansi.dtsi) |
| Battoota | 30 | 30 | [게시자의 배치 그림](https://github.com/AlaaSaadAbdo/zmk-config/blob/78e3b0d/layout.svg)과 [ZMK 매트릭스 순서](https://github.com/AlaaSaadAbdo/zmk-config/tree/78e3b0d/config/boards/shields/battoota) |
| BGKeeb | 36 | 36 | [게시자의 ZMK 물리 배열](https://github.com/ShamalLakshan/bgkeeb-MX-zmk-config/tree/main/boards/shields/bgkeeb)의 스위치 36개 |
| Charybdis Nano | 34 | 34, 35 | [3×5+2 게시물](https://keymapdb.com/keymaps/casuanoob/)과 [ZMK의 35스위치 버전](https://github.com/bdimitrako/zmk-config-charybdis-nano/blob/main/boards/shields/charybdis/charybdis.dtsi) |
| Chocofi | 34 | 34, 36 | [게시물 그림](https://keymapdb.com/keymaps/rytjens/)과 [keymap-drawer 좌표](https://github.com/caksoylar/keymap-drawer/blob/467abe2a2fee3a1ec1658d8c3fe33d1cc562b53c/resources/extra_layouts/chocofi.json). 34 배열은 맨 윗줄 양쪽 끝을 생략 |
| Corne | 34, 36, 42 | 34, 36, 42 | [ZMK 5열·6열 좌표](https://github.com/zmkfirmware/zmk/tree/603bc3c/app/dts/layouts/foostan/corne)와 [urob의 34키 게시물](https://keymapdb.com/keymaps/urob/). 34 배열은 36 위치 중 사용 키의 형태 |
| Diamond | 24 | 24 | [제작자의 24키 좌표](https://github.com/rafaelromao/keyboards/blob/d57c32e/docs/img/diagrams/keymap-drawer/diamond-layout.json) |
| Ferris | 33, 34 | 33, 34 | [ZMK Ferris 좌표](https://github.com/zmkfirmware/zmk/blob/603bc3c/app/dts/layouts/cuddlykeyboards/ferris.dtsi). [33키 게시물](https://keymapdb.com/keymaps/lucordes/)은 그림과 구성 저장소를 불러올 수 없어, 생략 위치를 확정하지 않은 수동 선택용 도식으로 표시 |
| Glove80 | 70 | 70, 80 | [Enthium 그림](https://github.com/sunaku/glove80-keymaps/blob/main/README/base-layer-diagram-Enthium.png)과 [ZMK의 80 위치](https://github.com/zmkfirmware/zmk/blob/603bc3c/app/boards/moergo/glove80/glove80-layouts.dtsi). 70 배열은 맨 윗줄 기능 키 10개를 생략 |
| Hummingbird | 26, 30 | 26, 30 | [26키 게시자의 도식](https://github.com/caksoylar/zmk-config/blob/83a27b5/keymap-drawer/hummingbird.svg)과 [ZMK의 30 위치](https://github.com/zmkfirmware/zmk/blob/603bc3c/app/boards/shields/hummingbird/hummingbird-layouts.dtsi) |
| Kinesis Advantage360 Pro | 36 | 36, 76 | [Phalanx 설정과 그림](https://github.com/mkovaxx/phalanx36-for-Adv360-Pro/tree/24f890e), [ZMK의 76 위치](https://github.com/MoErgo-sc/zmk/blob/ce69e85/app/boards/arm/adv360pro/adv360pro-layouts.dtsi). 36 배열은 기본 레이어의 타이핑 위치 |
| Kyria | 50 | 50 | [ZMK Kyria 물리 배열](https://github.com/zmkfirmware/zmk/blob/603bc3c/app/boards/shields/kyria/kyria-layouts.dtsi) |
| MiniDox | 36 | 36 | [MiniDox rev1 하드웨어 좌표](https://github.com/qmk/qmk_firmware/blob/master/keyboards/maple_computing/minidox/rev1/keyboard.json)와 [Miryoku의 36키 위치 순서](https://github.com/manna-harbour/miryoku_zmk/blob/559aa4b/miryoku/mapping/36/minidox.h) |
| Rollow | 34 | 34, 36, 42 | [Anachron 그림과 5열·6열 매트릭스](https://github.com/theol0403/anachron-zmk-config/tree/53e3e05). 열과 엄지 위치를 기준으로 그린 도식 |
| Splaytoraid40 | 40 | 40 | [제작자의 PCB 스위치 중심점](https://github.com/freya-irl/splaytoraid40/blob/main/ibom.html)과 [ZMK 매트릭스](https://codeberg.org/eldritch-empress/keymap/src/commit/64e7bf9/boards/shields/splaytoraid40/splaytoraid40.overlay) |
| Temper | 36 | 36 | [게시자의 스위치 위치 그림](https://github.com/valdirjunior011/zmk-config-temper/blob/1e3f473/keymap_img/temper.svg) |
| The Paintbrush | 8 | 8 | [하드웨어와 ZMK 참조 구현](https://github.com/artseyio/thepaintbrush#firmware)의 2×4 배열 |
| ʻākohekohe | 26 | 26 | [제작자의 26키 좌표](https://github.com/grassfedreeve/zmk-config-akohekohe/blob/1ede30b/config/akohekohe.json) |

기존 TOTEM 38은 [keymap-drawer의 위치 데이터](https://github.com/caksoylar/keymap-drawer/blob/467abe2a2fee3a1ec1658d8c3fe33d1cc562b53c/resources/extra_layouts/totem.json)로 갱신했습니다. 별도로 추가한 Lily58과 Aurora Lily58은 [공통 ZMK 물리 배열](https://github.com/zmkfirmware/zmk/blob/603bc3c75759ae59ead26d7e772f91157833a2e8/app/dts/layouts/kata0510/lily58.dtsi)에 따라 58개 스위치 위치를 표시합니다. 내장 배열은 총 33개입니다.

앱의 **Layouts**에서 가져오기 없이 배열을 볼 수 있습니다. 편집 중에는 바인딩 수가 같은 배열을 선택할 수 있습니다. 프로젝트 안의 리터럴 ZMK 물리 배열을 우선 적용하고, 그다음 파일명 또는 빌드 대상으로 내장 배열을 고릅니다. 일치가 불확실하면 바인딩 순서를 사용합니다. 배열의 키마다 원본 바인딩 인덱스를 연결해 저장과 빌드에 사용합니다. 매크로와 조건부 전처리가 있는 키맵은 인식한 배열을 미리 보고 **Source**에서 편집할 수 있습니다.

좌표에는 위에 명시한 ZMK Contributors, Cem Aksoylar 및 Rafael Romão의 MIT 라이선스 자료를 사용했습니다. 전재한 소프트웨어와 자료의 공지는 [라이선스 안내](../web/layout-notices.txt)에 있습니다.
