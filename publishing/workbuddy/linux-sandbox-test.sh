#!/usr/bin/env bash
# 在干净的 Linux 容器里从零跑一遍打好的 WorkBuddy 包，模拟平台沙箱（无 Chrome、无系统库、只读 skill 目录）。
# 用法：python3 scripts/package-workbuddy.py && bash publishing/workbuddy/linux-sandbox-test.sh [zip]
# 输出：日志在 $OUT/sandbox.log，帧和成片在 $OUT/。首次装浏览器约 10 分钟。
set -euo pipefail
ROOT=$(cd "$(dirname "$0")/../.." && pwd)
ZIP=${1:-$(ls -t "$ROOT"/dist/topic-to-video-workbuddy-*.zip | head -1)}
OUT=${OUT:-$(mktemp -d)}
mkdir -p "$OUT/pkg" "$OUT/out"
unzip -oq "$ZIP" -d "$OUT/pkg"
cat > "$OUT/run.sh" <<'IN'
set -x
pip install -q uv >/dev/null 2>&1 || { echo 'BOOTSTRAP FAILED: pip install uv'; exit 1; }  # 不依赖 apt：测试脚本自己不该被软件源抖动拖垮
S=/skill/topic-to-video/studio.py
mkdir -p /ws && cd /ws                      # 沙箱约定：工作目录下的 ./output/ 收成品
uv run $S selftest; echo "SELFTEST EXIT $?"
uv run $S install-browser; echo "INSTALL EXIT $?"
uv run $S selftest --full; echo "SELFTEST_FULL EXIT $?"
uv run $S new demo '为什么飞机能飞' --kind mechanism --portrait
uv run $S demo check; echo "CHECK EXIT $?"
uv run $S demo all; echo "ALL EXIT $?"
uv run $S demo deliver; echo "DELIVER EXIT $?"
ls -la /ws/output; cp /ws/output/*.mp4 ~/VideoStudio/episodes/demo/work/stills/*.png /out/ 2>/dev/null || true
IN
docker run --rm -v "$OUT/pkg:/skill:ro" -v "$OUT/out:/out" -v "$OUT/run.sh:/run.sh:ro" python:3.12-slim bash /run.sh > "$OUT/sandbox.log" 2>&1 || true
grep -E "EXIT|FAIL|  ok|!!|deliver ok" "$OUT/sandbox.log"
echo "log: $OUT/sandbox.log  files: $OUT/out"
