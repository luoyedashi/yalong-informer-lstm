# 安装 Pandoc（zip 便携）+ MiKTeX Basic（用户级，含 XeLaTeX）
$ErrorActionPreference = "Stop"
$Tools = "d:\agent\tools"
$PandocDir = Join-Path $Tools "pandoc-3.9.0.2"
$PandocZip = Join-Path $Tools "pandoc-3.9.0.2-windows-x86_64.zip"
$MiktexExe = Join-Path $Tools "basic-miktex-25.12-x64.exe"

New-Item -ItemType Directory -Force -Path $Tools | Out-Null

if (-not (Test-Path (Join-Path $PandocDir "pandoc.exe"))) {
    Write-Host "下载 Pandoc 3.9.0.2 ..."
    Invoke-WebRequest -Uri "https://github.com/jgm/pandoc/releases/download/3.9.0.2/pandoc-3.9.0.2-windows-x86_64.zip" -OutFile $PandocZip -UseBasicParsing
    Expand-Archive -Path $PandocZip -DestinationPath $Tools -Force
}

$miktexBin = "$env:LOCALAPPDATA\Programs\MiKTeX\miktex\bin\x64"
if (-not (Test-Path (Join-Path $miktexBin "xelatex.exe"))) {
    Write-Host "下载 MiKTeX Basic（约 140 MB，首次较慢）..."
    if (-not (Test-Path $MiktexExe)) {
        # 官方 CTAN 镜像
        $urls = @(
            "https://mirrors.mit.edu/CTAN/systems/win32/miktex/setup/windows-x64/basic-miktex-25.12-x64.exe",
            "https://ctan.math.illinois.edu/systems/win32/miktex/setup/windows-x64/basic-miktex-25.12-x64.exe"
        )
        foreach ($u in $urls) {
            try {
                Invoke-WebRequest -Uri $u -OutFile $MiktexExe -UseBasicParsing
                if ((Get-Item $MiktexExe).Length -gt 50MB) { break }
            } catch { }
        }
        if ((Get-Item $MiktexExe).Length -lt 50MB) { throw "MiKTeX 安装包下载不完整" }
    }
    Write-Host "安装 MiKTeX（用户级，静默）..."
    Start-Process -FilePath $MiktexExe -ArgumentList "--unattended","--auto-install=yes" -Wait
}

$env:Path = "$PandocDir;$miktexBin;" + $env:Path
[Environment]::SetEnvironmentVariable("Path", "$PandocDir;$miktexBin;" + [Environment]::GetEnvironmentVariable("Path", "User"), "User")

Write-Host "Pandoc: " (Join-Path $PandocDir "pandoc.exe")
& (Join-Path $PandocDir "pandoc.exe") --version | Select-Object -First 1
Write-Host "XeLaTeX: " (Join-Path $miktexBin "xelatex.exe")
& (Join-Path $miktexBin "xelatex.exe") --version | Select-Object -First 1

Write-Host "安装 LaTeX 中文包 ctex / xecjk / fontspec ..."
& (Join-Path $miktexBin "mpm.exe") --install=ctex --install=xecjk --install=fontspec --install=unicode-math --install=geometry --install=hyperref --install=booktabs --install=longtable --install=graphicx --install=float --install=caption --quiet 2>$null
& (Join-Path $miktexBin "initexmf.exe") --update-fndb --quiet
Write-Host "Done. Run scripts/export_paper_pandoc.ps1"
