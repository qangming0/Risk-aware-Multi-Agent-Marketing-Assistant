#!/usr/bin/env bash
# Start CaféCrew with real AI (Live). Loads .env from the repo root, or the file named by
# CAFECREW_ENV_FILE, into this process only. Prints variable NAMES and có/TRỐNG, never values.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
ENV_FILE="${CAFECREW_ENV_FILE:-$ROOT/.env}"

if [ -f "$ENV_FILE" ]; then
  # Parsed line by line as KEY=VALUE; nothing in the file is executed.
  while IFS= read -r line || [ -n "$line" ]; do
    line="${line%$'\r'}"
    [[ "$line" =~ ^[[:space:]]*(#|$) ]] && continue
    [[ "$line" =~ ^[[:space:]]*(export[[:space:]]+)?([A-Za-z_][A-Za-z0-9_]*)[[:space:]]*=[[:space:]]*(.*)$ ]] || continue
    key="${BASH_REMATCH[2]}"
    value="${BASH_REMATCH[3]}"
    value="${value%"${value##*[![:space:]]}"}"
    if [[ "$value" =~ ^\"(.*)\"$ || "$value" =~ ^\'(.*)\'$ ]]; then
      value="${BASH_REMATCH[1]}"
    else
      value="${value%%[[:space:]]#*}"
    fi
    # A variable already set in the shell wins over the file.
    if [ -z "${!key+x}" ]; then
      export "$key=$value"
    fi
  done < "$ENV_FILE"
  echo "Đã nạp biến từ: $ENV_FILE"
else
  echo "Không thấy file env ($ENV_FILE); dùng biến môi trường hiện có."
fi

export LLM_PROVIDER="${LLM_PROVIDER:-groq}"
status() { if [ -n "${!1:-}" ]; then echo "  $1: có"; else echo "  $1: TRỐNG"; fi; }
provider_key="$(printf '%s' "$LLM_PROVIDER" | tr '[:lower:]' '[:upper:]')_API_KEY"
echo "Nhà cung cấp chữ: $LLM_PROVIDER"
status "$provider_key"
status TAVILY_API_KEY
image="${IMAGE_PROVIDER:-}"
if [ -z "$image" ]; then
  if [ "$LLM_PROVIDER" = "openai" ]; then image="openai"; else image="none"; fi
fi
echo "Nhà cung cấp ảnh: $image"
case "$image" in
  gemini) status GEMINI_API_KEY ;;
  openai) status OPENAI_API_KEY ;;
  none) echo "  (không tạo poster thật; lượt có poster sẽ là PARTIAL)" ;;
  *) echo "IMAGE_PROVIDER phải là none, gemini hoặc openai." >&2; exit 1 ;;
esac
if [ -z "${!provider_key:-}" ]; then
  echo "Thiếu $provider_key: thêm vào $ENV_FILE rồi chạy lại." >&2
  exit 1
fi
[ -n "${TAVILY_API_KEY:-}" ] || echo "Cảnh báo: thiếu TAVILY_API_KEY, Live sẽ chạy không có tìm kiếm web."

export CAFECREW_DEFAULT_MODE=live
if [ "${CAFECREW_DRY_RUN:-}" = "1" ]; then echo "Dry run: kiểm tra xong, không mở app."; exit 0; fi
cd "$ROOT"
PYTHON="$ROOT/.venv/bin/python"
[ -x "$PYTHON" ] || PYTHON="python3"
exec "$PYTHON" -m streamlit run "$ROOT/app_supervisor.py" --browser.gatherUsageStats=false
