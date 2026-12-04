#!/usr/bin/env bash
set -euo pipefail

TARGET="all"
while [[ $# -gt 0 ]]; do
  case "$1" in
    --target)
      TARGET="${2:-all}"
      shift 2
      ;;
    -h|--help)
      echo "Usage: ./scripts/install.sh [--target all|antigravity|claude]"
      exit 0
      ;;
    *)
      echo "Unknown option: $1" >&2
      exit 1
      ;;
  esac
done

case "$TARGET" in
  all|antigravity|claude) ;;
  *)
    echo "Invalid --target '$TARGET'. Must be one of: all, antigravity, claude" >&2
    exit 1
    ;;
esac

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
BRIDGE_DIR="${AGY_RESEARCH_DIR:-$HOME/.agy_research}"

echo "[1/3] Installing web_research.py into $BRIDGE_DIR ..."
mkdir -p "$BRIDGE_DIR/reports"
cp "$REPO_ROOT/scripts/web_research.py" "$BRIDGE_DIR/web_research.py"
chmod +x "$BRIDGE_DIR/web_research.py"

ENV_PATH="$BRIDGE_DIR/.env"
if [[ ! -f "$ENV_PATH" ]]; then
  cp "$REPO_ROOT/.env.example" "$ENV_PATH"
  chmod 600 "$ENV_PATH"
  echo "  -> Created $ENV_PATH from .env.example (edit it with your Gmail App Password)."
else
  echo "  -> Existing $ENV_PATH preserved (not overwritten)."
fi

echo "[2/3] Installing agent skill(s) (target: $TARGET) ..."
if [[ "$TARGET" == "all" || "$TARGET" == "antigravity" ]]; then
  AGY_DIR="$HOME/.gemini/config/skills/deep-research-web"
  mkdir -p "$AGY_DIR"
  cp "$REPO_ROOT/skills/antigravity/deep-research-web/SKILL.md" "$AGY_DIR/SKILL.md"
  echo "  -> Installed Antigravity skill: $AGY_DIR/SKILL.md"
fi

if [[ "$TARGET" == "all" || "$TARGET" == "claude" ]]; then
  CLAUDE_DIR="$HOME/.claude/skills/deep-research-web"
  mkdir -p "$CLAUDE_DIR"
  cp "$REPO_ROOT/skills/claude-code/deep-research-web/SKILL.md" "$CLAUDE_DIR/SKILL.md"
  echo "  -> Installed Claude Code skill: $CLAUDE_DIR/SKILL.md"
fi

echo "[3/3] Running offline self-test ..."
PY="$(command -v python3 || command -v python)"
"$PY" -I "$REPO_ROOT/tests/test_web_research.py"

echo ""
echo "Installation complete! Next steps:"
echo "  1. Edit $ENV_PATH with your Gmail address & 16-char Google App Password."
echo "  2. Paste prompts/gemini_scheduled_action_prompt.md into https://gemini.google.com/scheduled"
echo "  3. Run: $PY \"$BRIDGE_DIR/web_research.py\" status"
