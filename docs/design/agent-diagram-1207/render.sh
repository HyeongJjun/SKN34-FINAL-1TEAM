# 시안 HTML을 1600x900 PNG로 (bash render.sh a-flow)
D=$(cd "$(dirname "$0")" && pwd -W)
for n in "$@"; do
  "/c/Program Files/Google/Chrome/Application/chrome.exe" --headless=new --disable-gpu --hide-scrollbars --window-size=1600,900 --screenshot="$D/$n.png" "file:///$D/$n.html" 2>/dev/null
done
