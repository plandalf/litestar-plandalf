#!/bin/sh
set -eu
export VIRTUAL_ENV="$PWD/.sandbox/venv" UV_CACHE_DIR="$PWD/.sandbox/cache"
export PATH="$VIRTUAL_ENV/bin:$PATH"
trap './sandbox.sh stop' EXIT
mkdir -p .sandbox/school
cp -R demo/templates .sandbox/school/
for phase in install reinstall removed restore; do
 if test "$phase" = removed; then
  uv pip uninstall litestar-plandalf
  cp demo/removed.py .sandbox/school/app.py
  python -c 'import importlib.util;assert not importlib.util.find_spec("litestar_plandalf")'
 else
  cp demo/app.py .sandbox/school/
  uv pip install --reinstall-package litestar-plandalf dist/*.whl
 fi
 ./sandbox.sh start
 python tests/http_check.py "$phase"
 ./sandbox.sh stop
done
