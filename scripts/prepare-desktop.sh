#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/.."
python="${ZMK_DESKTOP_PYTHON:-python3.12}"
target="$(rustc -vV | sed -n 's/^host: //p')"
root="$PWD"
venv_bin=bin
if [[ "$target" == *-windows-* ]]; then
  # PyInstaller needs Windows paths, and Git Bash must not rewrite its SOURCE:DEST arguments.
  root="$(pwd -W)"
  venv_bin=Scripts
  export MSYS_NO_PATHCONV=1
fi
work="$root/src-tauri/target/sidecar"
output="$root/src-tauri/binaries"
mkdir -p "$work" "$output"
frontend="$root/src-tauri/target/frontend"
mkdir -p "$frontend/vendor"
cp web/index.html web/bootstrap.mjs web/builder.css web/builder.js web/behavior-catalog.js \
  web/binding-tools.js web/combos.js web/custom-behaviors.js web/desktop-transport.mjs web/dialogs.mjs \
  web/key-labels.mjs web/keyboard-layout.mjs web/layers.js web/layout-catalog.mjs web/layout-notices.txt \
  web/timing.js web/zmk-keycodes.js LICENSE "$frontend/"
cp web/vendor/preact.module.js web/vendor/preact.LICENSE "$frontend/vendor/"
runner="$work/runner"
mkdir -p "$runner/server" "$runner/web"
cp Dockerfile .dockerignore "$runner/"
cp server/*.py server/requirements-syntax.txt server/zmk-keycode-aliases.txt "$runner/server/"
cp web/zmk-keycodes.js "$runner/web/"
"$python" -m venv "$work/venv"
venv_python="$work/venv/$venv_bin/python"
"$venv_python" -m pip install --disable-pip-version-check --only-binary=:all: \
  -r server/requirements-syntax.txt -r server/requirements-desktop.txt
"$venv_python" -m PyInstaller --noconfirm --onefile --name "zmk-service-$target" \
  --distpath "$output" --workpath "$work/build" --specpath "$work" \
  --add-data "$root/web/zmk-keycodes.js:web" --add-data "$root/server/zmk-keycode-aliases.txt:." \
  --add-data "$runner:runner" server/desktop_service.py
