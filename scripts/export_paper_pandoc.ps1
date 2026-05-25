# Pandoc + XeLaTeX -> PDF
$ErrorActionPreference = "Stop"
$Root = Split-Path $PSScriptRoot -Parent
$Tools = "d:\agent\tools"
$Pandoc = Join-Path $Tools "pandoc-3.9.0.2\pandoc.exe"
$MiktexBin = "$env:LOCALAPPDATA\Programs\MiKTeX\miktex\bin\x64"
$env:Path = "$(Split-Path $Pandoc);$MiktexBin;" + $env:Path

if (-not (Test-Path $Pandoc)) { throw "Pandoc not found. Run scripts/install_pandoc_miktex.ps1" }
if (-not (Test-Path (Join-Path $MiktexBin "xelatex.exe"))) { throw "xelatex not found. Run install_pandoc_miktex.ps1" }

$Md = Join-Path $Root "manuscript\论文_雅砻江水电短期出力Informer与LSTM对比.md"
$Meta = Join-Path $Root "manuscript\pandoc-metadata.yaml"
$FigMd = Join-Path $Root "manuscript\pandoc-figures.md"
$Out = Join-Path $Root "manuscript\论文_雅砻江水电短期出力Informer与LSTM对比.pdf"

@"
## Figures

![Fig1](../figures/Fig1_LSTM_Informer_comparison.png){ width=100% }

![Fig2](../figures/Fig2_error_distribution.png){ width=90% }

![Fig3](../figures/Fig3_horizon_MAE.png){ width=90% }
"@ | Set-Content -Path $FigMd -Encoding UTF8

Push-Location (Join-Path $Root "manuscript")
try {
    $log = & $Pandoc $Md $FigMd `
        --metadata-file pandoc-metadata.yaml `
        --from markdown `
        --to pdf `
        --pdf-engine=xelatex `
        --pdf-engine-opt=-interaction=nonstopmode `
        --resource-path=".:..;../figures" `
        --output $Out `
        --verbose 2>&1
    $log | Out-String | Write-Host
    if (-not (Test-Path $Out)) { throw "PDF not created. See log above." }
    $size = (Get-Item $Out).Length
    Write-Host "OK: $Out ($size bytes)"
}
finally {
    Pop-Location
}
