$ErrorActionPreference = 'Stop'
$repoRaw = 'https://raw.githubusercontent.com/nghhoag05-art/Locket-60s-AI/main/'
$manifestPath = Join-Path $PSScriptRoot 'assets\filters\render-presets.json'
$assetDir = Join-Path $PSScriptRoot 'assets\filters'

if (-not (Test-Path -LiteralPath $manifestPath)) {
    Write-Host 'Khong tim thay assets\filters\render-presets.json. Hay chay script tai thu muc goc Locket-AI-Backend.' -ForegroundColor Red
    exit 1
}

$manifest = Get-Content -LiteralPath $manifestPath -Raw -Encoding UTF8 | ConvertFrom-Json
$assets = @($manifest.presets.PSObject.Properties | ForEach-Object { $_.Value.asset } | Sort-Object -Unique)
$downloaded = 0
$skipped = 0
$failed = @()

foreach ($asset in $assets) {
    if ($asset -notmatch '^assets/filters/[a-f0-9]{64}\.png$') {
        Write-Host "Bo qua duong dan khong hop le: $asset" -ForegroundColor Yellow
        continue
    }
    $name = Split-Path $asset -Leaf
    $destination = Join-Path $assetDir $name
    if ((Test-Path -LiteralPath $destination) -and (Get-Item -LiteralPath $destination).Length -gt 100) {
        $skipped++
        continue
    }
    $url = $repoRaw + $asset
    try {
        Invoke-WebRequest -Uri $url -OutFile $destination -TimeoutSec 30
        if (-not (Test-Path -LiteralPath $destination) -or (Get-Item -LiteralPath $destination).Length -lt 100) {
            throw 'Tep tai ve rong hoac qua nho.'
        }
        $downloaded++
        Write-Host "Da tai: $name" -ForegroundColor Green
    }
    catch {
        Remove-Item -LiteralPath $destination -Force -ErrorAction SilentlyContinue
        $failed += $name
        Write-Host "Tai that bai: $name" -ForegroundColor Red
    }
}

Write-Host "`nDa co san/bo qua: $skipped | Moi tai: $downloaded | Loi: $($failed.Count)"
if ($failed.Count -gt 0) {
    Write-Host 'Cac tep can thu lai:' -ForegroundColor Yellow
    $failed | ForEach-Object { Write-Host $_ }
    exit 2
}
Write-Host 'Hoan tat: da co du tat ca anh duoc khai bao trong render-presets.json.' -ForegroundColor Green
