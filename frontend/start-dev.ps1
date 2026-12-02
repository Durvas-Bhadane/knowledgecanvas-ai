param(
    [ValidateRange(1,65535)][int]$Port = 5174,
    [string]$ApiUrl = 'http://127.0.0.1:8001'
)
$ErrorActionPreference = 'Stop'
$frontendRoot = $PSScriptRoot
$parsedApi = $null
if (-not [Uri]::TryCreate($ApiUrl, [UriKind]::Absolute, [ref]$parsedApi) -or $parsedApi.Scheme -notin @('http','https')) {
    throw 'ApiUrl must be an absolute http:// or https:// URL.'
}
if (-not (Get-Command npm.cmd -ErrorAction SilentlyContinue)) {
    throw 'Node.js and npm are required. Install a supported Node.js release, then reopen PowerShell.'
}
if (-not (Test-Path -LiteralPath (Join-Path $frontendRoot 'node_modules'))) {
    throw 'Install the frontend dependencies first: cd frontend; npm ci'
}
try {
    $null = Invoke-RestMethod -Uri ($ApiUrl.TrimEnd('/') + '/health') -TimeoutSec 5
} catch {
    Write-Warning "Backend health check failed at $ApiUrl. Start the KnowledgeCanvas API before using the workspace."
}
Write-Host "KnowledgeCanvas frontend: http://localhost:$Port"
Write-Host "API proxy: $ApiUrl"
Write-Host "The backend FRONTEND_URL must allow http://localhost:$Port. Press Ctrl+C to stop."
$previousProxy = $env:API_PROXY_TARGET
try {
    $env:API_PROXY_TARGET = $ApiUrl.TrimEnd('/')
    Push-Location -LiteralPath $frontendRoot
    & npm.cmd run dev -- --host 127.0.0.1 --port $Port --strictPort
    if ($LASTEXITCODE -ne 0) { throw "Frontend exited with code $LASTEXITCODE. If the port is occupied, choose another -Port value; no existing service was stopped." }
} finally {
    Pop-Location
    $env:API_PROXY_TARGET = $previousProxy
}
