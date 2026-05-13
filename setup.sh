#!/usr/bin/env bash
# setup.sh — creates venv via uv, installs deps, writes shims to ~/.local/bin
#
# Works on Linux and macOS (bash 3.2+).
#
# Usage:
#   chmod +x setup.sh && ./setup.sh
#
# After setup, set your API key:
#   export MOONSHOT_API_KEY="sk-..."
# Add to ~/.bashrc or ~/.zshrc for persistence.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VENV_DIR="$SCRIPT_DIR/.venv"
SHIM_DIR="$HOME/.local/bin"

# ── Detect OS ────────────────────────────────────────────────────────────────
OS="$(uname -s)"
case "$OS" in
    Linux*) PLATFORM="Linux" ;;
    Darwin*) PLATFORM="macOS" ;;
    *) echo "Unsupported OS: $OS" >&2; exit 1 ;;
esac
echo "Setting up kiwi on $PLATFORM..."

# ── Require uv ───────────────────────────────────────────────────────────────
if ! command -v uv &>/dev/null; then
    echo "uv not found — installing..."
    curl -LsSf https://astral.sh/uv/install.sh | sh
    # uv installs to ~/.local/bin; make it available for the rest of this script
    export PATH="$HOME/.local/bin:$PATH"
fi

# ── 1. Create virtualenv ──────────────────────────────────────────────────────
if [ ! -d "$VENV_DIR" ]; then
    echo "Creating virtual environment at $VENV_DIR ..."
    uv venv "$VENV_DIR"
else
    echo "Virtual environment already exists at $VENV_DIR"
fi

# ── 2. Install dependencies declared in pyproject.toml ───────────────────────
echo "Installing dependencies..."
uv sync --directory "$SCRIPT_DIR" --no-install-project

# ── 3. Write shims into ~/.local/bin ─────────────────────────────────────────
mkdir -p "$SHIM_DIR"
PYTHON="$VENV_DIR/bin/python"

# pairs: "command:script.py ..."  (bash 3.2-compatible, no associative arrays)
TOOLS="ask-kiwi:ask-kiwi.py kiwi-write:kiwi-write.py extract-chat:extract-chat.py"

for pair in $TOOLS; do
    cmd="${pair%%:*}"
    script="${pair##*:}"
    shim="$SHIM_DIR/$cmd"

    cat > "$shim" <<EOF
#!/usr/bin/env bash
exec "$PYTHON" "$SCRIPT_DIR/$script" "\$@"
EOF
    chmod +x "$shim"
    echo "  Created shim: $shim"
done

# ── Done ─────────────────────────────────────────────────────────────────────
echo ""
echo "Setup complete."
echo ""

# Warn if shim dir isn't on PATH yet
if [[ ":$PATH:" != *":$SHIM_DIR:"* ]]; then
    echo "Add $SHIM_DIR to your PATH (it may not be there yet):"
    echo "  echo 'export PATH=\"\$HOME/.local/bin:\$PATH\"' >> ~/.bashrc  # bash"
    echo "  echo 'export PATH=\"\$HOME/.local/bin:\$PATH\"' >> ~/.zshrc   # zsh"
    echo ""
fi

echo "Next step — set your Moonshot API key:"
echo "  export MOONSHOT_API_KEY=\"sk-...\""
echo ""
echo "To make it permanent, add that line to your ~/.bashrc or ~/.zshrc"
echo ""
echo "Test it:"
echo "  ask-kiwi --paths $SCRIPT_DIR/ask-kiwi.py --question 'What does this script do?'"
