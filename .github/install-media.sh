#!/usr/bin/env bash
set -euo pipefail
# Only Ubuntu packages are needed. Unrelated package mirrors must not block the render.
opts=(-o Acquire::Retries=3)
if [[ -s /etc/apt/sources.list.d/ubuntu.sources ]]; then
  opts+=(-o Dir::Etc::sourcelist=/etc/apt/sources.list.d/ubuntu.sources -o Dir::Etc::sourceparts=-)
fi
sudo apt-get "${opts[@]}" update -qq
sudo apt-get "${opts[@]}" install -y -qq "$@"
