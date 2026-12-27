# ZMK Keymap Builder macOS 앱 설계

## 목표와 기준

`macos` 브랜치는 `main`의 `e0ad842`에서 시작합니다. 기존 `main` 작업 트리에 있는 2차 사용성 개선과 부분 시각 편집은 브랜치 생성 시점에 미커밋 상태입니다. 해당 변경이 별도 커밋이 되면 macOS 브랜치에 통합하고, 그 버전을 기능 동등성 검증의 기준으로 삼습니다.

macOS 사용자는 Finder에서 앱을 열고, 기존 웹판과 같은 **Keymap**, **Custom behaviors**, **Properties**, **Source**, **Build** 화면을 이용합니다. 첫 대상은 Apple Silicon입니다. Intel Mac과 최저 macOS 버전은 실제 WebKit, Python 배포물, 펌웨어 도구 검증 뒤에 결정합니다. 편집과 검사에는 Docker가 필요하지 않으며, 펌웨어 생성은 선택한 빌드 환경에서 수행합니다.

## 권장 구성

**Rust/Tauri 2 + JavaScript/Preact + Python**을 제안합니다. Tauri는 macOS의 WKWebView로 현재 화면을 렌더링합니다. Rust는 앱 창, 메뉴, 파일 선택과 프로세스 수명을 담당합니다. Python은 키맵 파싱, 검증, 소스 보존, 프로젝트 관리, 빌드 상태 모델을 유지합니다. 앱 배포물에 Python 실행 파일과 문법 파서 의존성을 포함합니다. [Tauri WebView](https://v2.tauri.app/reference/webview-versions/) · [외부 바이너리 번들](https://v2.tauri.app/develop/sidecar/) · [네이티브 파일 대화상자](https://v2.tauri.app/plugin/dialog/)

```mermaid
flowchart TD
    UI["기존 Preact UI"] --> Desktop["macOS 파일·프로젝트 API"]
    UI --> Browser["기존 Docker 웹 API"]
    Desktop --> App["Tauri / Rust"]
    App --> Service["Python 편집·빌드 서비스"]
    Browser --> Service
    Service --> State["프로젝트 사본·빌드 기록"]
    Service --> Native["macOS 도구 체인"]
    Service --> Container["Linux 컨테이너 빌드"]
```

| 언어 | 구성 | 이 프로젝트에서의 장단점 |
| --- | --- | --- |
| **Rust** | Tauri 2, WKWebView, Python 보조 프로세스 | 기존 웹 UI와 Python을 함께 재사용할 수 있습니다. Rust의 앱 연결 코드와 Python 바이너리를 각각 패키징하고 서명해야 합니다. [Tauri 보조 프로세스](https://v2.tauri.app/develop/sidecar/) |
| **TypeScript / JavaScript** | Electron, Chromium, Python 보조 프로세스 | 현재 Chromium 계열 환경의 렌더링과 개발 경험을 재사용하기 쉽습니다. Chromium과 Node.js를 번들에 포함하고, 파일 기능은 격리된 preload를 통해 연결합니다. [Electron 보안](https://www.electronjs.org/docs/latest/tutorial/security) |
| **Go** | Wails, WKWebView, Python 보조 프로세스 | 기존 화면을 유지하며 Go에서 앱 수명과 작업 프로세스를 관리할 수 있습니다. Python 보조 프로세스 배포와 WebKit 호환성은 여전히 검증해야 합니다. [Wails 아키텍처](https://v3.wails.io/concepts/architecture/) |
| **Python** | PySide6와 Qt WebEngine | 편집·빌드 코드와 앱 연결부를 한 언어로 관리하고 기존 웹 화면을 탑재할 수 있습니다. Qt WebEngine 배포 크기와 적용 라이선스, macOS 서명 구성을 확인해야 합니다. [Qt WebEngine](https://doc.qt.io/qtforpython-6/overviews/qtwebengine-overview.html) · [Qt for Python 상업 사용](https://doc.qt.io/qtforpython-6/commercial/index.html) |
| **Swift** | AppKit 또는 SwiftUI, WKWebView, Python 보조 프로세스 | macOS 메뉴와 문서 동작에 직접 접근할 수 있습니다. 기존 화면을 WKWebView에 넣으면 UI를 공유할 수 있습니다. 화면을 네이티브 뷰로 다시 작성하면 비교·유지보수 범위가 커집니다. [Apple WKWebView](https://developer.apple.com/documentation/webkit/wkwebview) |

파일 대화상자, 키보드 단축키, 화면 배치가 WKWebView에서 기준을 충족하면 Tauri로 진행합니다. 핵심 입력·렌더링이 WebKit에서 반복적으로 달라지고 파일·키보드 어댑터로 해결되지 않으면 Electron을 비교 후보로 검증합니다. 기능별 펌웨어 동작은 기존 ZMK 소스와 빌드 도구가 결정하므로 앱 언어를 바꿔도 툴체인 검증은 별도로 진행합니다.

## 기존 화면과 macOS 연결 범위

| 화면 | 유지할 동작 | macOS 연결 |
| --- | --- | --- |
| 프로젝트 열기 | 공개 저장소, 로컬 폴더, 단독 키맵, 붙여넣기, 데모 | 폴더와 파일은 시스템 대화상자에서 고릅니다. 프로젝트 폴더는 사본으로 가져오고 원본 경로를 표시합니다. |
| Keymap | 물리 배열, 레이어, 팔레트, Quick assign, 다중 키 선택 | ⌘·Ctrl 클릭과 Esc를 기준 웹판과 비교합니다. 메뉴의 열기·저장·실행 취소가 입력창 기본 동작이나 키캡 편집과 충돌하지 않게 검증합니다. |
| Custom behaviors / Properties | 콤보, 조건부 레이어, 매크로, Hold-Tap, Auto Shift, 기본·키별 타이밍 | Python과 같은 구조를 사용합니다. macOS용 키맵 문법이나 설정 포맷을 추가할 필요가 없습니다. |
| Source | 직접 편집, 진단 위치, 적용, 소스 내보내기 | Chromium 전용 `showOpenFilePicker`와 `showSaveFilePicker`를 시스템 열기·저장 대화상자로 연결합니다. 외부 수정이 감지되면 덮어쓰기 전에 알려 줍니다. |
| Build | 대상별 상태, 좌우 결과, 로그, 설정 초기화 펌웨어 | 결과물을 시스템 저장 대화상자로 내보내고 Finder에서 표시합니다. 일반 펌웨어와 설정 초기화 파일을 구분합니다. 플래시는 보드 절차를 안내합니다. |

`web/`에 웹과 데스크톱용 I/O 어댑터를 둡니다. 브라우저에서는 기존 HTTP API를 호출하고, 데스크톱에서는 앱에 번들된 화면이 Rust 명령을 호출합니다. `server/app.py`의 HTTP 처리에 묶인 요청 파싱·응답 코드와 프로젝트·키맵·빌드 동작을 분리합니다. 공통 서비스에는 리비전 충돌, 진단 위치, 저장 경고, 빌드 상태를 그대로 전달합니다.

Rust는 Python 보조 프로세스와 표준 입출력의 요청 ID가 있는 메시지로 통신합니다. 로그는 프로토콜 출력과 분리합니다. 데스크톱 경로에는 로컬 서버 포트를 열 필요가 없습니다. 앱 명령은 프로젝트 열기, 바인딩 저장, 빌드 시작, 결과 내보내기처럼 허용한 동작만 받으며, 웹 화면에 임의 쉘 실행이나 전체 파일시스템 권한을 부여하지 않습니다. 외부 링크는 시스템 브라우저에서 엽니다.

## 저장, 빌드 및 배포

- **저장 위치.** 프로젝트 사본, 빌드 기록, 보관할 펌웨어는 앱별 `Application Support`에 둡니다. west 체크아웃과 재생성할 수 있는 빌드 캐시는 `Caches`에 둡니다. Docker판의 볼륨은 그대로 사용하고, macOS로 옮길 때는 사용자에게 가져올 프로젝트 폴더나 파일을 선택하게 합니다. 프로젝트 사본과 내보낼 산출물의 경로를 검증하고, 복사나 저장이 도중에 실패하면 기존 파일을 유지합니다. [Apple Application Support 경로](https://developer.apple.com/documentation/foundation/url/applicationsupportdirectory)
- **macOS 네이티브 빌드.** Docker 없이 빌드하기 위한 우선 검증 경로입니다. 앱에서 발견하거나 사용자가 선택한 macOS 도구 체인으로 `west`, Git, Python, CMake, Ninja, Zephyr SDK를 검증합니다. Finder에서 실행할 때는 터미널의 셸 초기화에 의존하지 않고 검증한 절대 경로를 사용합니다. 앱에 번들된 편집용 Python과 프로젝트별 Zephyr 빌드 환경은 따로 관리합니다. 초기에는 검증한 ZMK 매니페스트 조합에 대해서만 네이티브 빌드를 안내합니다. Zephyr의 현재 설치 문서는 macOS를 다루며 x86-64 macOS는 지원 대상에서 제외합니다. [Zephyr 설치 가이드](https://docs.zephyrproject.org/latest/develop/getting_started/index.html) · [ZMK 로컬 툴체인](https://zmk.dev/docs/development/local-toolchain/setup)
- **Linux 컨테이너 빌드.** 기존 빌드 환경을 호환 경로로 유지합니다. 사용자가 설치한 컨테이너 엔진을 확인하고, 작업 단위로 프로젝트 사본을 읽기 전용으로 전달합니다. 작업 전용 쓰기 공간과 산출물 경로를 쓰며 사용자 홈 폴더, 다른 프로젝트, 앱 데이터 전체를 마운트하지 않습니다. 임의 프로젝트의 CMake가 네이티브 빌드에서 사용자 권한으로 실행된다는 점을 시작 전에 알리고, 신뢰하는 프로젝트로만 사용 범위를 정합니다.
- **빌드 수명.** 초기 버전은 기존과 동일하게 한 번에 한 작업을 실행합니다. 빌드 중 앱을 닫을 때 종료 확인을 제공하고, 취소가 승인되면 작업 프로세스 그룹이나 해당 작업 컨테이너를 종료합니다. 중단 상태와 로그를 남기고 재실행 때 정리합니다.
- **배포.** 먼저 Apple Silicon용 `.app`을 검증하고 `.dmg`로 제공합니다. 배포 전 앱과 내장 실행 파일의 라이선스 고지, Developer ID 서명, Hardened Runtime, 공증, Gatekeeper 환경에서의 실행을 확인합니다. 배포 번들에는 실제 키맵 빌더에 필요한 웹 리소스만 포함하도록 구성합니다. [Tauri macOS 번들](https://v2.tauri.app/distribute/macos-application-bundle/) · [Apple 공증 안내](https://developer.apple.com/documentation/security/notarizing-macos-software-before-distribution)

## 구현 순서와 완료 기준

1. **앱 시작과 파일 연결.** Finder에서 단독 실행하고 기존 화면을 띄웁니다. 로컬 HTTP 포트를 열지 않고 보조 프로세스가 시작·종료되는지 확인합니다. 한글 경로, 공백이 있는 경로, 파일 대화상자 취소, 외부 수정 감지를 시험합니다.
2. **편집 동등성.** Corne 프로젝트를 가져와 다중 선택, 콤보, 매크로, Hold-Tap 속성을 수정합니다. 같은 편집 요청의 결과를 기존 웹판과 비교합니다. 소스 원문 보존, 경고 후 저장 취소, 리비전 충돌, 부분 시각 편집을 회귀 테스트에 포함합니다.
3. **빌드 환경 검증.** 같은 Corne 프로젝트와 매니페스트 리비전으로 macOS 네이티브 빌드와 Linux 컨테이너 빌드를 수행합니다. 좌우 대상, 실제 Kconfig, 아티팩트 형식, 빌드 오류 위치를 비교합니다. 일반 펌웨어와 설정 초기화 대상을 각각 생성하고 취소·재시작도 확인합니다.
4. **배포 후보 검증.** 깨끗한 macOS 환경에서 별도 Python 설치 없이 앱을 열고 편집합니다. 서명·공증 후 파일 선택과 결과 내보내기를 다시 시험합니다. 지원 기종으로 안내하기 전에 실기기에서 플래시, 좌우 연결, 설정 초기화 후 복구를 확인합니다.

### 구현 상태

Apple Silicon용 Tauri 개발 번들에 기존 Preact 편집 화면과 Python 서비스를 포함했습니다. Tauri와 Python 사이에서 프로젝트·편집·아티팩트 API를 표준 입출력으로 연결하고, 파일 열기·저장·클립보드는 macOS 기능을 사용합니다.

첫 개발 번들은 Docker 작업 컨테이너에서 펌웨어를 생성합니다. Corne 좌우 UF2 생성과 결과 내보내기는 번들에 포함된 Python 서비스로 확인했습니다. macOS 네이티브 Zephyr 빌드, 배포용 공증, 실기기 플래시는 위 완료 기준에 따라 별도로 검증합니다.
