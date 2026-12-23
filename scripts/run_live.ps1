# Start CaféCrew with real AI (Live) on Windows PowerShell. Loads .env from the repo root, or the
# file named by CAFECREW_ENV_FILE, into this process only. Prints NAMES and có/TRỐNG, never values.
$ErrorActionPreference = 'Stop'
$Root = Split-Path -Parent $PSScriptRoot
$EnvFile = if ($env:CAFECREW_ENV_FILE) { $env:CAFECREW_ENV_FILE } else { Join-Path $Root '.env' }

if (Test-Path -LiteralPath $EnvFile) {
    # Parsed line by line as KEY=VALUE; nothing in the file is executed.
    foreach ($line in Get-Content -LiteralPath $EnvFile -Encoding UTF8) {
        if ($line -match '^\s*(#|$)') { continue }
        if ($line -notmatch '^\s*(export\s+)?([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.*)$') { continue }
        $key = $Matches[2]; $value = $Matches[3].Trim()
        if ($value -match '^"(.*)"$' -or $value -match "^'(.*)'$") { $value = $Matches[1] }
        else { $value = ($value -replace '\s+#.*$', '') }
        # A variable already set in the shell wins over the file.
        if (-not (Test-Path "Env:$key")) { Set-Item -Path "Env:$key" -Value $value }
    }
    Write-Host "Đã nạp biến từ: $EnvFile"
} else {
    Write-Host "Không thấy file env ($EnvFile); dùng biến môi trường hiện có."
}

if (-not $env:LLM_PROVIDER) { $env:LLM_PROVIDER = 'groq' }
function Show-Status($Name) {
    $item = Get-Item -Path "Env:$Name" -ErrorAction SilentlyContinue
    if ($item -and $item.Value) { Write-Host "  ${Name}: có" } else { Write-Host "  ${Name}: TRỐNG" }
}
$ProviderKey = $env:LLM_PROVIDER.ToUpper() + '_API_KEY'
Write-Host "Nhà cung cấp chữ: $($env:LLM_PROVIDER)"
Show-Status $ProviderKey
Show-Status 'TAVILY_API_KEY'
$Image = if ($env:IMAGE_PROVIDER) { $env:IMAGE_PROVIDER } elseif ($env:LLM_PROVIDER -eq 'openai') { 'openai' } else { 'none' }
Write-Host "Nhà cung cấp ảnh: $Image"
switch ($Image) {
    'gemini' { Show-Status 'GEMINI_API_KEY' }
    'openai' { Show-Status 'OPENAI_API_KEY' }
    'none'   { Write-Host '  (không tạo poster thật; lượt có poster sẽ là PARTIAL)' }
    default  { Write-Error 'IMAGE_PROVIDER phải là none, gemini hoặc openai.' }
}
$Present = Get-Item -Path "Env:$ProviderKey" -ErrorAction SilentlyContinue
if (-not ($Present -and $Present.Value)) { Write-Error "Thiếu ${ProviderKey}: thêm vào $EnvFile rồi chạy lại." }
if (-not $env:TAVILY_API_KEY) { Write-Host 'Cảnh báo: thiếu TAVILY_API_KEY, Live sẽ chạy không có tìm kiếm web.' }

$env:CAFECREW_DEFAULT_MODE = 'live'
if ($env:CAFECREW_DRY_RUN -eq '1') { Write-Host 'Dry run: kiểm tra xong, không mở app.'; exit 0 }
Set-Location $Root
$Python = Join-Path $Root '.venv\Scripts\python.exe'
if (-not (Test-Path $Python)) { $Python = 'python' }
& $Python -m streamlit run (Join-Path $Root 'app_supervisor.py') --browser.gatherUsageStats=false
