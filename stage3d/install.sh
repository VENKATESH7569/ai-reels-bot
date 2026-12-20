#!/usr/bin/env bash
set -euo pipefail
bash .github/install-media.sh libegl1 libegl-mesa0 libgl1-mesa-dri
python -m pip install moderngl==5.12.0
npm ci --prefix stage3d --ignore-scripts --no-audit --no-fund
LIBGL_ALWAYS_SOFTWARE=1 python -c 'import moderngl as m; print(m.create_standalone_context(backend="egl").info["GL_RENDERER"])'
