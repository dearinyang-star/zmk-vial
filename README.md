# ZMK Keymap Builder

Docker에서 ZMK 스플릿 키보드용 키맵을 편집하고 좌우 펌웨어를 빌드합니다.

## 실행

```sh
./devrun.sh
```

브라우저에서 [http://localhost:8080](http://localhost:8080)을 엽니다. GitHub 탭에 공개 ZMK 구성 저장소의 URL과 선택적으로 브랜치 또는 태그를 입력합니다. 로컬 프로젝트를 열거나 펌웨어를 호스트 폴더로 복사하려면 아래처럼 실행합니다. 출력 폴더에는 Docker 컨테이너의 쓰기 권한이 필요합니다.

```sh
mkdir -p ./firmware-output
./devrun.sh --source /path/to/zmk-config --output ./firmware-output
```

**Mounted folder**에서 `.`을 입력하면 마운트한 구성 저장소를 엽니다. 상위 폴더를 마운트했다면 저장소의 상대 경로를 지정합니다. 앱은 가져온 소스의 사본을 편집합니다. **Source → Download .keymap**으로 편집 파일을 호스트에 저장할 수 있습니다.

프로젝트 없이 작업하려면 **Paste keymap**, **Open local keymap**, **Open demo**를 사용합니다. Chromium에서는 **Source → Save to local file**로 브라우저에서 선택한 파일에 직접 저장할 수 있습니다. **Copy source**로 클립보드에 복사할 수 있습니다. 펌웨어 빌드에는 유효한 west 매니페스트나 준비된 로컬 워크스페이스가 필요합니다.

빌드할 예정이면 첫 화면의 **Ready-to-import folders**에서 마운트한 ZMK 프로젝트를 여세요. Corne 데모는 편집 연습용입니다. 데모의 변경을 옮기려면 `.keymap`을 내려받아 키 배치가 맞는 프로젝트의 **Source**에서 불러오세요. 프로젝트 선택 목록에는 가져온 폴더와 데모 여부가 표시됩니다.

이미 `west init`과 `west update`를 마친 로컬 워크스페이스가 있으면 `--workspace /path/to/workspace`를 함께 지정할 수 있습니다. 빌드는 해당 워크스페이스의 ZMK와 Zephyr를 사용합니다.

## 편집 및 빌드

1. **Keymap**에서 파일·레이어·키를 고른 뒤 ZMK 바인딩을 입력하거나 목록에서 선택하고 **Apply binding**을 누릅니다. **New keymap**에서 키 위치 개수를 지정하면 편집할 기본 레이어를 생성합니다.
2. **Source**에서 소스를 직접 수정하거나 **Load .keymap**으로 UTF-8 파일을 불러옵니다. **Check syntax**로 초안을 검사하고, **Check & apply**로 검사에 통과한 소스를 저장해 키맵 화면에 반영합니다. 오류 위치를 누르면 소스의 해당 위치로 이동합니다. include, 매크로 전개, 동작 이름 등은 펌웨어 빌드에서 확인합니다.
3. **Build**에서 좌우 대상을 확인하고 **Build firmware**를 누릅니다. 대상은 저장소 루트의 `build.yaml` 또는 `build.yml`에서 읽으며, 보드와 실드를 직접 추가할 수도 있습니다. **Settings reset board**를 선택한 뒤 **Add reset firmware**를 누르면 프로젝트 사본의 빌드 설정에 `settings_reset`을 추가하고 해당 대상을 선택합니다. 설정 파일은 **Download build.yaml** 또는 **Download build.yml**로 받을 수 있습니다.
4. 완료된 대상의 펌웨어를 개별 다운로드합니다. 호스트 출력 폴더를 지정했다면 그 안의 빌드 ID 하위 폴더에도 복사됩니다.

표준 구성의 `config/west.yml` 또는 루트 `west.yml`로 ZMK 의존성을 가져옵니다. 의존성은 Docker 볼륨에 캐시됩니다. 브랜치가 이동해 의존성을 다시 받아야 할 때는 **Refresh west dependencies**를 선택합니다. 가져온 프로젝트와 편집 내용, 빌드 기록은 컨테이너 이름별 Docker 볼륨에 저장됩니다.

**Layouts**에서 내장 배열 33개를 미리 볼 수 있습니다. 편집 화면은 프로젝트에 정의된 물리 배열이나 인식한 내장 배열을 표시합니다. **Keyboard layout**에서 바인딩 개수가 같은 배열을 직접 고를 수 있습니다. 배열을 확인할 수 없으면 바인딩 순서로 표시합니다. 모델별 조사 결과와 출처는 [KeymapDB 배열 조사](docs/keymapdb-layouts.md)에 있습니다.

### 커스텀 동작 만들기

1. **New keymap**으로 키맵을 만들거나 기존 키맵을 선택합니다. **Custom behaviors → Behaviors**에서 동작 유형과 이름을 정합니다.
2. **Macro**에서 단계 카드를 선택하고 **Tap**, **Press**, **Release** 중 하나와 키캡을 누릅니다. **Add step**으로 단계를 추가하고 화살표 버튼으로 순서를 바꿀 수 있습니다. 예를 들어 저장 단축키는 **Press Left Ctrl → Tap S → Release Left Ctrl**입니다. **Hold-Tap**과 **Auto Shift**는 **Tap**과 **Hold** 카드에서 동작을 나란히 확인합니다. **Create behavior**를 누르면 정의가 현재 키맵에 저장됩니다.
3. 저장된 동작 옆의 **Assign to a key**를 누르고 키캡을 클릭합니다. Hold-Tap과 Auto Shift의 키는 키 목록에서 선택하고, 레이어 동작은 레이어 목록에서 선택합니다. **Apply binding**을 눌러 할당을 저장합니다.

### Hold-Tap 타이밍 조정

1. **Properties → Hold-Tap defaults**에서 전체 기본값을 저장합니다. 기본 Mod-Tap·Layer-Tap과 현재 키맵에 정의된 Hold-Tap·Auto Shift에 적용합니다. 빈 항목은 기존 ZMK 소스 값을 따릅니다.
2. **Keymap**에서 레이어와 Hold-Tap이 할당된 키를 선택한 뒤 **Key properties**를 엽니다. 변경할 항목만 입력하고 **Save key properties**를 누릅니다. 빈 항목은 기본값을 상속합니다. **Use defaults for this key**로 키별 설정을 해제할 수 있습니다.

타이밍 설정은 다운로드하는 `.keymap`에 저장됩니다. 별도 include나 모듈에만 정의된 커스텀 동작의 속성은 해당 소스에서 조정합니다. Source에서 직접 관리할 때는 `ZMK Keymap Builder timing` 표시 범위가 속성 편집기로 다시 생성된다는 점에 유의하세요.

### 콤보 만들기

1. **Custom behaviors → Combos → New combo** 또는 키맵의 **Edit combos**에서 `combo_escape` 같은 이름을 입력하고 키보드 그림에서 동시에 누를 키를 두 개 이상 고릅니다.
2. **Result**에서 키코드나 저장한 커스텀 동작을 선택합니다. **Result binding**에 `&mo 1`처럼 ZMK 바인딩을 직접 넣을 수도 있습니다.
3. 입력 시간 제한, 적용 레이어, 직전 입력 대기, 키 해제 방식을 선택하고 **Save combo**를 누릅니다. 기존 콤보는 목록에서 선택해 수정하거나 삭제합니다. 매크로나 전처리 구성처럼 화면에서 풀어 읽을 수 없는 정의는 **Source**에서 편집합니다.

### 레이어, 동작 정의 및 소스 관리

- **Keymap → Layer settings**에서 레이어 표시 이름 변경, 복제, 이동, 삭제와 바인딩 일괄 변환을 합니다. 이동하면 해석 가능한 레이어 참조를 함께 갱신합니다. 콤보나 조건부 레이어가 사용하는 레이어를 삭제하려면 해당 규칙을 먼저 수정합니다. 같은 화면의 **Rotary encoders**에서는 레이어에 저장할 인코더 바인딩을 장치 정의 순서대로 지정합니다.
- **Custom behaviors → Conditional layers**에서 입력 레이어가 모두 활성화되면 켜지는 레이어를 지정합니다. **Definitions**에서 기존 커스텀 동작을 수정·복제·삭제하거나 Tap Dance, Mod-Morph, 인코더 동작, 매개변수 매크로 같은 동작을 만듭니다. 매크로의 **Macro shortcuts**에서 US 키보드 입력 문자열을 동작으로 변환하고 단계별 시간 및 매개변수 전달 제어를 추가합니다.
- **Keymap → Quick assign**을 켜면 키를 선택한 뒤 타이핑하거나 팔레트에서 골라 다음 키까지 연속으로 지정할 수 있습니다. **Compose a ZMK binding**에서는 보조키, Bluetooth, 조명, 마우스 명령을 고를 수 있습니다. 프로젝트에 있는 `keys_<locale>.h`를 키맵에 포함하면 해당 키코드가 팔레트에 나타납니다.
- **Keymap**에서 같은 레이어의 키를 ⌘ 또는 Ctrl을 누른 채 클릭해 선택에 추가하거나 해제합니다. **Apply binding to selection**으로 선택한 키에 한 번에 지정합니다. Hold-Tap이나 Auto Shift를 지정할 때 **Keep each key’s tap keycode**를 켜면 각 키의 기존 탭 키코드를 유지합니다. Hold-Tap 계열 키만 골랐다면 **Selected key properties**에서 입력한 타이밍 옵션만 일괄 적용하거나 선택한 키의 개별 옵션을 기본값으로 돌릴 수 있습니다.
- **Import layout JSON**에 QMK `info.json` 또는 키 배열 JSON을 불러옵니다. **Source → Format bindings**는 물리 레이아웃이나 행당 키 개수에 따라 정렬합니다. **Manage binding includes**에서 알려진 명령 헤더를 정리하며, 직접 작성한 헤더 행은 보존합니다. 소스 검사 결과에는 문법 진단과 기본 구조 경고가 표시됩니다.
- 바인딩 매크로를 한 키로 해석할 수 있으면 주변 키 편집 시 호출을 그대로 보존합니다. 여러 키로 펼쳐지거나 위치를 확정할 수 없는 전처리 표현은 **Source**에서 편집합니다.

펌웨어 결과는 대상이 생성한 UF2, HEX, BIN 중 사용 가능한 형식으로 제공합니다. 물리 키보드에는 내려받은 펌웨어를 별도로 플래싱합니다.

기존 화면 프로토타입은 [http://localhost:8080/Main](http://localhost:8080/Main)에서 열 수 있습니다.

## 검증 명령

```sh
python3 -m pip install -r server/requirements-syntax.txt ruamel.yaml==0.18.15
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=server python3 -m unittest discover -s tests -v
node --test tests/layouts.test.mjs
bash -n devrun.sh
```

로컬 단위 테스트에는 Python 3, PyYAML, Node.js가 필요합니다. Docker 이미지에는 펌웨어 툴체인과 PyYAML이 포함되어 있습니다.
