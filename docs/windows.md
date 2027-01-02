# Windows에서 사용하기

ZMK Keymap Builder를 Windows에 설치하고, 키맵을 고쳐 펌웨어 파일을 만드는 방법입니다.

> Windows판은 새로 추가했습니다. Docker를 사용한 펌웨어 빌드는 아직 실제 Windows PC에서 검증하지 않았습니다. 문제가 생기면 [Issues](https://github.com/dearinyang-star/zmk-vial/issues)에 빌드 로그와 함께 알려 주세요.

## 필요한 것

| 하려는 일 | 필요한 프로그램 |
|---|---|
| 키맵 편집, 로컬 폴더·파일 열기 | 없음 |
| GitHub 프로젝트 가져오기 | [Git for Windows](https://git-scm.com/downloads/win) |
| 펌웨어 빌드 | [Docker Desktop](https://www.docker.com/products/docker-desktop/) |

64비트(x64) Windows 10 또는 11에서 사용합니다. 펌웨어를 처음 빌드할 때는 인터넷 연결과 여유 디스크 공간이 필요합니다.

## 1. 설치

1. [GitHub Releases](https://github.com/dearinyang-star/zmk-vial/releases)에서 최신 버전의 `ZMK-Keymap-Builder-windows-x64-setup.exe`를 내려받습니다.
2. 파일을 실행합니다. 코드 서명이 없어서 **Windows의 PC 보호** 창이 뜰 수 있습니다. 이 저장소에서 받은 파일이 맞으면 **추가 정보 → 실행**을 누릅니다.
3. 안내에 따라 설치합니다. 현재 사용자에게만 설치되며 관리자 권한은 필요 없습니다.
4. 시작 메뉴에서 **ZMK Keymap Builder**를 엽니다.

화면 표시에 필요한 Microsoft Edge WebView2가 PC에 없으면 설치 중에 함께 내려받습니다.

## 2. 프로젝트 열기

첫 화면에서 한 가지를 고릅니다.

- **GitHub**: 공개 ZMK 구성 저장소의 주소를 입력하고 **Import project**를 누릅니다. 비공개 저장소는 PC에 먼저 받은 뒤 **Local folder**로 엽니다.
- **Local folder**: **Choose project folder…**를 눌러 ZMK 프로젝트 폴더를 선택합니다.
- **Open local keymap**: `.keymap` 파일 하나만 엽니다. 편집은 할 수 있지만 펌웨어는 빌드할 수 없습니다.

펌웨어를 빌드하려면 `config/west.yml` 또는 `west.yml`이 있는 프로젝트가 필요합니다. GitHub이나 폴더에서 가져온 프로젝트는 앱 안의 사본을 편집하므로 원본은 바뀌지 않습니다.

## 3. 키맵 편집

1. **Keymap**에서 레이어와 키를 선택합니다.
2. 새 바인딩을 고르고 **Apply binding**을 누릅니다.
3. 여러 키를 한 번에 바꾸려면 Ctrl을 누른 채 클릭합니다. 마지막 저장을 되돌리려면 Ctrl+Z를 누릅니다.

편집한 내용을 파일로 내보내려면 **Source → Export saved .keymap…**을 누릅니다. **Open local keymap**으로 연 파일은 **Source → Save to local file**로 같은 파일에 저장합니다. 콤보, 매크로, 타이밍 설정은 [편집 및 빌드](../README.md#편집-및-빌드)를 참고하세요.

## 4. 펌웨어 빌드

1. Docker Desktop을 실행하고 시작이 끝날 때까지 기다립니다. Docker Desktop은 기본값인 **Linux 컨테이너** 모드여야 합니다.
2. 앱에서 **Build**를 엽니다.
3. **Prepare build environment**가 보이면 누릅니다. 빌드용 이미지를 만드는 작업이며 처음 한 번만 필요합니다.
4. 빌드할 대상을 선택합니다. 좌우가 나뉜 키보드는 왼쪽과 오른쪽을 모두 선택합니다.
5. **Build firmware**를 누릅니다. 첫 빌드는 ZMK 소스를 내려받아서 더 오래 걸립니다.
6. 끝나면 대상마다 나오는 **Save …** 버튼으로 펌웨어 파일을 저장합니다.

## 5. 키보드에 넣기

앱은 펌웨어 파일을 만드는 데까지 담당합니다. UF2를 지원하는 컨트롤러라면 다음과 같이 넣습니다.

1. 키보드를 USB로 연결하고 컨트롤러의 안내에 따라 부트로더 모드로 들어갑니다. 리셋 버튼을 빠르게 두 번 누르는 제품이 많습니다.
2. 파일 탐색기에 나타난 USB 드라이브에 해당하는 쪽의 `.uf2` 파일을 복사합니다.
3. 드라이브가 저절로 사라질 때까지 기다립니다. 좌우가 나뉜 키보드는 반대쪽도 같은 방법으로 넣습니다.

## 문제 해결

| 증상 | 해결 방법 |
|---|---|
| `Git was not found` | Git for Windows를 설치하고 앱을 다시 시작합니다. |
| `Start Docker Desktop or your Docker engine` | Docker Desktop을 실행하고 시작이 끝나면 **Check again**을 누릅니다. |
| **Prepare build environment**가 실패함 | 작업 표시줄의 Docker 아이콘 메뉴에 **Switch to Linux containers**가 보이면 눌러 전환한 뒤 다시 시도합니다. 인터넷 연결도 확인합니다. |
| 빌드가 실패함 | **Show build log**에서 오류를 확인합니다. |
| 대상이 없음 | 프로젝트 루트에 `build.yaml`이 있는지 확인하거나 **Add a target or settings reset**에서 대상을 추가합니다. |

Docker 없이 빌드하는 **macOS (native)** 환경은 Windows에서 지원하지 않습니다.

## 저장 위치와 제거

앱은 프로젝트 사본과 펌웨어를 `%APPDATA%\app.zmk-keymap-builder.desktop`에 보관합니다. 제거하기 전에 필요한 키맵과 펌웨어를 내보내세요.

앱은 **Windows 설정 → 앱 → 설치된 앱**에서 제거합니다. Docker에 남은 빌드 캐시와 이미지는 아래 명령으로 지울 수 있습니다.

```powershell
docker volume rm zmk-keymap-builder-desktop-west
docker image rm zmk-keymap-builder-runner:desktop-v3
```

## 소스에서 빌드하기

Rust(MSVC), Python 3.12, Node.js를 준비하고 저장소 폴더의 Git Bash에서 실행합니다.

```sh
ZMK_DESKTOP_PYTHON=python ./scripts/prepare-desktop.sh
npx --yes @tauri-apps/cli@2.13.1 build --bundles nsis
```

설치 파일은 `src-tauri/target/release/bundle/nsis`에 생깁니다.
