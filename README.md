# ZMK Keymap Builder

ZMK 키보드의 키맵을 화면에서 편집하고 펌웨어를 빌드합니다. macOS 앱, Windows 앱, Docker로 실행하는 웹앱으로 사용할 수 있습니다.

| 환경 | 시작하기 | 펌웨어 빌드 |
|---|---|---|
| macOS (Apple Silicon) | [Releases](https://github.com/dearinyang-star/zmk-vial/releases)에서 `ZMK-Keymap-Builder-macos-arm64.zip` · [사용 방법](#macos-앱) | 앱이 설치하는 빌드 도구 또는 Docker |
| Windows (x64) | [Releases](https://github.com/dearinyang-star/zmk-vial/releases)에서 `ZMK-Keymap-Builder-windows-x64-setup.exe` · [사용 방법](docs/windows.md) | Docker Desktop |
| 웹 브라우저 | [Docker로 실행](#docker로-실행) | Docker |

키맵 편집 방법은 모든 환경이 같으며 [편집 및 빌드](#편집-및-빌드)에 있습니다.

## macOS 앱

Rust/Tauri 앱은 **편집·검사와 Apple Silicon용 네이티브 빌드 환경 설치**를 지원합니다. **Build**에서 macOS 또는 Docker 빌드 환경을 선택할 수 있습니다.

[GitHub Releases](https://github.com/dearinyang-star/zmk-vial/releases)에서 받은 ZIP을 풀면 `.app`이 나옵니다. Apple Developer ID 서명과 공증이 없어 처음 열 때 macOS가 막으면 **시스템 설정 → 개인정보 보호 및 보안**에서 **그래도 열기**를 누릅니다.

소스에서 직접 빌드하려면 Apple Silicon Mac에서 Xcode Command Line Tools, Rust, Python 3.12, Node.js를 준비합니다. 앱을 빌드하고 Finder에서 열려면 저장소에서 다음을 실행합니다.

```sh
./scripts/prepare-desktop.sh
npx --yes @tauri-apps/cli@2.13.1 build --debug --bundles app
open "src-tauri/target/debug/bundle/macos/ZMK Keymap Builder.app"
```

**Local folder**에서 ZMK 프로젝트를 가져오거나 **Open local keymap**으로 단독 파일을 엽니다. 앱은 프로젝트 사본을 `~/Library/Application Support/app.zmk-keymap-builder.desktop`에 보관합니다. Source와 Build의 저장 버튼은 macOS 파일 대화상자를 사용합니다. **Open local keymap**으로 열었거나 한 번 저장한 파일은 **Source → Save to local file**이 같은 파일에 바로 저장하며, 그사이 다른 프로그램이 파일을 바꿨으면 저장을 멈추고 알립니다. 저장하지 않은 변경이나 진행 중인 빌드·도구 설치가 있으면 창을 닫거나 ⌘Q를 누를 때 확인을 받습니다.

펌웨어를 빌드하려면 `west.yml`이 있는 ZMK 프로젝트에서 **Build**를 엽니다. **macOS (native)**에서 **Install build tools**를 한 번 누르면 앱이 Python, `west`, Git, CMake, Ninja, Zephyr SDK의 ARM 컴파일러를 사용자 캐시에 설치합니다. GitHub 프로젝트를 가져오기 전에도 같은 버튼으로 도구를 설치할 수 있습니다. 첫 설치와 ZMK 의존성 다운로드에는 인터넷이 필요합니다. 도구가 준비되면 대상을 선택하고 **Build firmware**를 누른 뒤 대상별 결과 파일을 저장합니다. 네이티브 빌드는 Zephyr 3.5와 4.1의 ARM 대상을 지원하며, 프로젝트의 빌드 스크립트는 현재 Mac 사용자 권한으로 실행됩니다. 신뢰하는 프로젝트를 사용하세요.

**Docker**를 선택하면 기존 Linux 컨테이너 경로를 사용할 수 있습니다. Docker를 실행한 뒤 이미지가 없으면 **Prepare build environment**를 누릅니다. 빌드 컨테이너에는 작업 사본과 빌드 캐시 볼륨이 연결됩니다. 저장소에서 작업 이미지를 직접 만들려면 다음 명령을 사용합니다.

```sh
./scripts/prepare-desktop-runner.sh
```

위 명령으로 생성한 앱은 개발용 번들입니다. Apple 배포용 서명·공증, Linux 번들, 기기 플래시는 별도로 검증합니다. 구조와 검증 기준은 [macOS 앱 설계](docs/macos-design.md)에 있습니다.

## Windows 앱

설치, 프로젝트 열기, 펌웨어 빌드와 문제 해결은 [Windows에서 사용하기](docs/windows.md)에 있습니다. 키맵 편집은 설치 후 바로 할 수 있고, GitHub 프로젝트를 가져오려면 Git이, 펌웨어를 빌드하려면 Docker Desktop이 필요합니다.

## Docker로 실행

Docker Desktop 또는 Docker Engine을 실행한 뒤, 저장소 폴더의 Bash에서 아래 명령을 실행합니다. 스크립트가 이미지를 빌드하고 컨테이너를 시작합니다.

```sh
docker info
./devrun.sh
```

같은 컴퓨터의 브라우저에서 [http://localhost:8080](http://localhost:8080)을 엽니다. **GitHub**에서 공개 ZMK 구성 저장소의 URL과 필요에 따라 브랜치 또는 태그를 입력합니다. 로컬에 받은 프로젝트를 열거나 펌웨어를 호스트 폴더로 복사하려면 다음과 같이 실행합니다.

```sh
mkdir -p ./firmware-output
./devrun.sh --source /path/to/zmk-config --output ./firmware-output
```

**Mounted folder**에서 `.`을 입력하면 마운트한 구성 저장소를 엽니다. 상위 폴더를 마운트했다면 저장소의 상대 경로를 지정합니다. 앱에서 수정한 내용은 가져온 프로젝트 사본에 저장됩니다. **Source → Download .keymap**으로 편집한 파일을 호스트에 저장할 수 있습니다. `--output`을 지정할 때는 컨테이너가 쓸 수 있는 기존 폴더를 사용합니다.

프로젝트 없이 작업하려면 **Paste keymap**, **Open local keymap**, **Open demo**를 사용합니다. Chromium에서는 **Source → Save to local file**로 브라우저에서 선택한 파일에 직접 저장할 수 있습니다. **Copy source**로 클립보드에 복사할 수 있습니다. 펌웨어 빌드에는 유효한 west 매니페스트나 준비된 로컬 워크스페이스가 필요합니다.

빌드할 예정이면 첫 화면의 **Ready-to-import folders**에서 마운트한 ZMK 프로젝트를 여세요. Corne 데모는 편집 연습용입니다. 데모의 변경을 옮기려면 `.keymap`을 내려받아 키 배치가 맞는 프로젝트의 **Source**에서 불러오세요. 프로젝트 선택 목록에는 가져온 폴더와 데모 여부가 표시됩니다.

이미 `west init`과 `west update`를 마친 로컬 워크스페이스가 있으면 같은 실행 명령에 `--workspace /path/to/workspace`를 추가합니다. 빌드는 해당 워크스페이스의 ZMK와 Zephyr를 사용합니다.

실행 상태와 로그를 확인하거나 컨테이너를 중지하려면 다음 명령을 사용합니다.

```sh
curl -fsS http://localhost:8080/healthz
docker logs vial-web
./devrun.sh --stop
```

`--port 8081`로 접속 포트를, `--name zmk-local`로 컨테이너 이름을 바꿀 수 있습니다. 이름을 바꿨다면 로그나 중지 명령에도 같은 이름을 사용합니다. 같은 이름으로 다시 실행하면 기존 컨테이너가 교체되고, 프로젝트 사본·빌드 기록·의존성 캐시는 이름별 볼륨(`vial-web-data` 등)에 유지됩니다. 볼륨을 삭제하면 그 안의 데이터도 삭제됩니다.

### Docker 사용 범위와 한계

- **로컬 단일 사용자용입니다.** 포트는 호스트의 `127.0.0.1`에 연결됩니다. 로그인과 사용자별 데이터 분리가 없고, 컨테이너당 한 번에 한 빌드가 실행됩니다.
- **신뢰하는 ZMK 프로젝트만 빌드하세요.** 프로젝트와 준비된 워크스페이스는 읽기 전용으로 마운트되지만, 가져온 프로젝트의 빌드 코드는 앱과 같은 컨테이너에서 실행됩니다. 실행 권한 범위에는 앱의 데이터 볼륨과, 지정한 경우 쓰기 가능한 호스트 출력 폴더가 포함됩니다. 외부 사용자의 프로젝트를 받는 서비스에는 작업별 빌드 격리가 필요합니다.
- **처음에는 이미지와 의존성을 내려받을 수 있어야 합니다.** 캐시가 없으면 컨테이너 이미지, Python 패키지, ZMK 및 west 의존성을 받는 데 네트워크와 디스크 공간이 필요합니다. 비공개 GitHub 저장소는 로컬에 받은 사본을 `--source`로 열 수 있습니다. 빌드에 필요한 의존성은 별도로 접근할 수 있어야 합니다.
- **Docker는 펌웨어 파일 생성까지 담당합니다.** 빌드가 끝나면 대상별 파일을 내려받아 해당 컨트롤러의 절차에 따라 플래시합니다. UF2 생성 확인과 별도로 실기기 플래시, 좌우 연결, 복구를 검증해야 합니다.

## 편집 및 빌드

1. **Keymap**에서 파일·레이어·키를 고른 뒤 ZMK 바인딩을 입력하거나 목록에서 선택하고 **Apply binding**을 누릅니다. **New keymap**에서 키 위치 개수를 지정하면 편집할 기본 레이어를 생성합니다.
2. **Source**에서 소스를 직접 수정하거나 **Load .keymap**으로 UTF-8 파일을 불러옵니다. **Check syntax**로 초안을 검사하고, **Check & apply**로 검사에 통과한 소스를 저장해 키맵 화면에 반영합니다. 오류 위치를 누르면 소스의 해당 위치로 이동합니다. include, 매크로 전개, 동작 이름 등은 펌웨어 빌드에서 확인합니다.
3. **Build**에서 좌우 대상을 확인하고 **Build firmware**를 누릅니다. 대상은 저장소 루트의 `build.yaml` 또는 `build.yml`에서 읽으며, **Add a target or settings reset**을 펼쳐 보드와 실드를 직접 추가할 수도 있습니다. 같은 곳에서 **Settings reset board**를 선택한 뒤 **Add reset firmware**를 누르면 프로젝트 사본의 빌드 설정에 `settings_reset`이 추가됩니다. 초기화 펌웨어가 필요할 때 목록에서 해당 대상을 체크합니다. 설정 파일은 **Download build.yaml** 또는 **Download build.yml**로 받을 수 있습니다.
4. 완료된 대상의 펌웨어를 개별 다운로드합니다. 호스트 출력 폴더를 지정했다면 그 안의 빌드 ID 하위 폴더에도 복사됩니다.

표준 구성의 `config/west.yml` 또는 루트 `west.yml`로 ZMK 의존성을 가져옵니다. 브랜치가 이동해 의존성을 다시 받아야 할 때는 **Refresh west dependencies**를 선택합니다.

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
- **Keymap**에서 ⌘Z 또는 Ctrl+Z로 마지막 키맵 저장을 되돌립니다. 입력창 안에서는 글자 편집만 취소합니다.
- **Keymap**에서 같은 레이어의 키를 ⌘ 또는 Ctrl을 누른 채 클릭해 선택에 추가하거나 해제합니다. **Apply binding to selection**으로 선택한 키에 한 번에 지정합니다. Hold-Tap이나 Auto Shift를 지정할 때 **Keep each key’s tap keycode**를 켜면 각 키의 기존 탭 키코드를 유지합니다. Hold-Tap 계열 키만 골랐다면 **Selected key properties**에서 입력한 타이밍 옵션만 일괄 적용하거나 선택한 키의 개별 옵션을 기본값으로 돌릴 수 있습니다.
- 키보드 그림 아래의 **Import layout JSON**으로 QMK `info.json` 또는 키 배열 JSON을 불러옵니다. **Source → Format and includes**의 **Format bindings**는 물리 레이아웃이나 행당 키 개수에 따라 정렬합니다. 같은 곳의 **Manage binding includes**에서 알려진 명령 헤더를 정리하며, 직접 작성한 헤더 행은 보존합니다. 소스 검사 결과에는 문법 진단과 기본 구조 경고가 표시됩니다.
- 여러 키로 펼쳐지는 매크로나 분기마다 키 개수가 같은 조건문은 해당 위치에 **Source**를 표시합니다. 이 키를 누르면 관련 소스로 이동하며, 같은 레이어의 나머지 키는 화면에서 편집할 수 있습니다. 키 위치가 달라지는 레이어는 **Source**에서 편집합니다. `#if`로 레이어가 추가되거나 빠질 수 있으면 화면은 소스 순서로 표시되며, 레이어 이동과 숫자 기반 규칙은 **Source**에서 조정합니다.

펌웨어 결과는 대상이 생성한 UF2, HEX, BIN 중 사용 가능한 형식으로 제공합니다. 물리 키보드에는 내려받은 펌웨어를 별도로 플래싱합니다.

기존 화면 프로토타입은 [http://localhost:8080/screens/Main.html](http://localhost:8080/screens/Main.html)에서 열 수 있습니다.

## 검증 명령

```sh
python3 -m pip install -r server/requirements-syntax.txt ruamel.yaml==0.18.15
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=server python3 -m unittest discover -s tests -v
node --test tests/layouts.test.mjs
node --test tests/desktop-transport.test.mjs
cargo test --manifest-path src-tauri/Cargo.toml --tests
bash -n devrun.sh
```

로컬 단위 테스트에는 Python 3, PyYAML, Node.js가 필요합니다. Docker 이미지에는 펌웨어 툴체인과 PyYAML이 포함되어 있습니다.

## 릴리스

`v`로 시작하는 버전 태그를 푸시하면 GitHub Actions가 macOS 앱과 Windows 설치 파일을 빌드해 GitHub Releases에 사전 릴리스로 올립니다. 브랜치 푸시로는 릴리스하지 않습니다. 태그를 만들기 전에 `src-tauri/Cargo.toml`과 `Cargo.lock`의 버전을 맞춥니다.

```sh
git tag v0.1.2 && git push origin v0.1.2
```
