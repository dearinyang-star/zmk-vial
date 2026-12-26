#!/usr/bin/env bash
set -euo pipefail
ZMK_CALLER_DIR="$PWD"
cd "$(dirname "$0")"

if [ -f .env ]; then set -a; . ./.env; set +a; fi
PORT="${PORT:-8080}"
NAME="${NAME:-vial-web}"
SOURCE=""
OUTPUT=""
WORKSPACE=""
DEV=0
INTERACTIVE=0
STOP=0

usage() {
  cat <<USAGE
사용법: ./devrun.sh [옵션]
  -p, --port PORT    접속 포트 (기본 8080)
  -n, --name NAME    컨테이너 이름 (기본 vial-web)
      --source DIR   읽기 전용으로 마운트할 ZMK 프로젝트 또는 상위 폴더
      --workspace DIR 준비된 로컬 ZMK west 워크스페이스를 읽기 전용으로 사용
      --output DIR   펌웨어를 복사할 기존 호스트 폴더
  -d, --dev          web/ 폴더를 읽기 전용으로 마운트
  -i, --it           터미널에 붙여 실행 (Ctrl+C로 종료)
  -s, --stop         컨테이너 중지
  -h, --help         도움말
.env 파일이 있으면 PORT와 NAME을 읽습니다.
USAGE
}

while [ $# -gt 0 ]; do
  case "$1" in
    -p|--port) PORT="${2:?포트를 입력하세요}"; shift ;;
    -n|--name) NAME="${2:?이름을 입력하세요}"; shift ;;
    --source) SOURCE="$(cd "$ZMK_CALLER_DIR" && cd "${2:?소스 폴더를 입력하세요}" && pwd -P)"; shift ;;
    --workspace) WORKSPACE="$(cd "$ZMK_CALLER_DIR" && cd "${2:?west 워크스페이스를 입력하세요}" && pwd -P)"; shift ;;
    --output) OUTPUT="$(cd "$ZMK_CALLER_DIR" && cd "${2:?출력 폴더를 입력하세요}" && pwd -P)"; shift ;;
    -d|--dev) DEV=1 ;;
    -i|--it) INTERACTIVE=1 ;;
    -s|--stop) STOP=1 ;;
    -h|--help) usage; exit 0 ;;
    *) echo "알 수 없는 옵션: $1" >&2; usage >&2; exit 1 ;;
  esac
  shift
done

if [ "$STOP" = 1 ]; then
  docker rm -f "$NAME" >/dev/null 2>&1 || true
  echo "중지했습니다: $NAME"
  exit 0
fi

args=(--rm --init --name "$NAME" -p "127.0.0.1:${PORT}:8080" --cap-drop=ALL
      --security-opt=no-new-privileges
      --mount "type=volume,source=${NAME}-data,target=/data")
if [ "$DEV" = 1 ]; then args+=(--mount "type=bind,source=$PWD/web,target=/app/web,readonly"); fi
if [ -n "$SOURCE" ]; then
  args+=(--mount "type=bind,source=$SOURCE,target=/sources,readonly" -e "ZMK_SOURCE_NAME=${SOURCE##*/}")
fi
if [ -n "$WORKSPACE" ]; then
  args+=(--mount "type=bind,source=$WORKSPACE,target=/firmware,readonly" -e ZMK_MOUNTED_WEST=1)
fi
if [ -n "$OUTPUT" ]; then
  args+=(--mount "type=bind,source=$OUTPUT,target=/output" -e ZMK_HOST_OUTPUT=1)
fi

docker build -t vial-web .

docker rm -f "$NAME" >/dev/null 2>&1 || true
echo "주소: http://localhost:${PORT}"
if [ "$INTERACTIVE" = 1 ]; then exec docker run -it "${args[@]}" vial-web; fi
docker run -d "${args[@]}" vial-web >/dev/null
echo "실행했습니다. 중지하려면 ./devrun.sh --stop -n ${NAME}"
