# 用 llm + Claude Sonnet 处理论文/图表（需先配置 API key）
#   python -m llm keys set anthropic
# 或设置环境变量 ANTHROPIC_API_KEY
#
# 用法:
#   .\scripts\llm_sonnet.ps1 review          # 审稿式读全文，输出到 manuscript\llm_review.txt
#   .\scripts\llm_sonnet.ps1 abstract-en     # 英文摘要草稿
#   .\scripts\llm_sonnet.ps1 fig 1           # 解读 Fig1（1|2|3）
#   .\scripts\llm_sonnet.ps1 chat            # 多轮对话

param(
    [Parameter(Position = 0)]
    [ValidateSet('review', 'abstract-en', 'fig', 'chat')]
    [string]$Task = 'review',

    [Parameter(Position = 1)]
    [ValidateSet('1', '2', '3')]
    [string]$FigNum = '1'
)

$ErrorActionPreference = 'Stop'
$Root = Split-Path $PSScriptRoot -Parent
Set-Location $Root

$Model = 'claude-sonnet-4.6'
$Llm = @('python', '-m', 'llm')

function Invoke-Llm {
    param([string[]]$Args)
    & @Llm @Args
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
}

function Test-LlmKey {
    $keys = & @Llm keys list 2>&1
    if ($env:ANTHROPIC_API_KEY) { return }
    if ($keys -match 'anthropic') { return }
    Write-Host '未检测到 Anthropic API key。请先运行:' -ForegroundColor Yellow
    Write-Host '  python -m llm keys set anthropic' -ForegroundColor Cyan
    exit 1
}

Test-LlmKey

$Paper = Join-Path $Root 'manuscript\论文_雅砻江水电短期出力Informer与LSTM对比.md'
$Metrics = Join-Path $Root 'results\metrics.json'
$OutDir = Join-Path $Root 'manuscript\llm_outputs'
New-Item -ItemType Directory -Force -Path $OutDir | Out-Null

switch ($Task) {
    'review' {
        $out = Join-Path $OutDir 'review_sonnet.txt'
        Write-Host "审稿意见 -> $out"
        $prompt = @'
你是水电与深度学习方向的审稿人。阅读附件中文论文稿，用中文给出：
1) 主要优点（3条以内）
2) 主要问题与修改建议（按引言/方法/实验/讨论/摘要分项，每条具体可改）
3) 创新点表述是否过度，如何改得更克制
4) 合成数据边界是否写清楚
不要编造文中没有的数值。
'@
        Invoke-Llm @('-m', $Model, $prompt, '-a', $Paper, '-a', $Metrics) | Tee-Object -FilePath $out
    }
    'abstract-en' {
        $out = Join-Path $OutDir 'abstract_en.txt'
        Write-Host "英文摘要 -> $out"
        $prompt = @'
Read the attached Chinese paper and metrics JSON. Write a Nature-style English abstract (150-220 words):
- State task (168h in, 24h out, Lianghekou synthetic data)
- Methods (LSTM vs Informer, same split)
- Key numbers from JSON only (MAE/RMSE/MAPE for both models)
- Cautious conclusion: small gap, need real SCADA validation
No em dashes. No invented results.
'@
        Invoke-Llm @('-m', $Model, $prompt, '-a', $Paper, '-a', $Metrics) | Tee-Object -FilePath $out
    }
    'fig' {
        $figMap = @{
            '1' = 'figures\Fig1_LSTM_Informer_comparison.svg'
            '2' = 'figures\Fig2_error_distribution.svg'
            '3' = 'figures\Fig3_horizon_MAE.svg'
        }
        $fig = Join-Path $Root $figMap[$FigNum]
        if (-not (Test-Path $fig)) { throw "找不到: $fig" }
        $out = Join-Path $OutDir "fig${FigNum}_caption.txt"
        Write-Host "图注建议 -> $out"
        $prompt = '根据附件图表，写一段中文图注（80-120字）和3条审稿人可能追问的问题。结合论文中 LSTM 略优、Informer MAPE 略低的结论，不要夸大差异。'
        Invoke-Llm @('-m', $Model, $prompt, '-a', $fig, '-a', $Metrics) | Tee-Object -FilePath $out
    }
    'chat' {
        Write-Host "多轮对话 (模型 $Model)，输入 exit 结束"
        Invoke-Llm @('chat', '-m', $Model)
    }
}
