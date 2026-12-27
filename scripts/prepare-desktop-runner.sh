#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
docker build -t zmk-keymap-builder-runner:desktop-v3 .
