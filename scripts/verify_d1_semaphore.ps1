# scripts/verify_d1_semaphore.ps1
# Wave D.1 pre-condition gate (does NOT call live API)
# Usage: $env:MINIMAX_API_KEY="..."; powershell -NoProfile -ExecutionPolicy Bypass -File scripts/verify_d1_semaphore.ps1
# Returns: exit 0 if all preconditions met, exit 1 otherwise

$ErrorActionPreference = "Stop"
$repoRoot = Split-Path -Parent $PSScriptRoot
Set-Location -LiteralPath $repoRoot

$failures = @()

# 1) MINIMAX_API_KEY set + length > 20
if (-not $env:MINIMAX_API_KEY) {
    $failures += "MINIMAX_API_KEY not set (required for live API call)"
} elseif ($env:MINIMAX_API_KEY.Length -le 20) {
    $failures += "MINIMAX_API_KEY too short (got $($env:MINIMAX_API_KEY.Length) chars; expected > 20)"
} else {
    Write-Host "  PASS: MINIMAX_API_KEY set, length=$($env:MINIMAX_API_KEY.Length)" -ForegroundColor Green
}

# 2) data file present + >= 180 records
$dataFile = "data/labeled/pae_airline_retail.jsonl"
if (-not (Test-Path $dataFile)) {
    $failures += "$dataFile missing"
} else {
    $lines = (Get-Content $dataFile | Measure-Object -Line).Lines
    if ($lines -lt 180) {
        $failures += "$dataFile has $lines lines (expected >= 180)"
    } else {
        Write-Host "  PASS: $dataFile has $lines lines" -ForegroundColor Green
    }
}

# 3) pae_evaluator.py default max_concurrent=20
$pyOut = & python -c "import inspect, re; from adarubric_integration.pae_evaluator import PAE4AxisTrajectoryEvaluator; src = inspect.getsource(PAE4AxisTrajectoryEvaluator.__init__); m = re.search(r'max_concurrent:\s*int\s*=\s*(\d+)', src); print(m.group(1) if m else 'NONE')" 2>&1
if ($pyOut -match "20") {
    Write-Host "  PASS: pae_evaluator max_concurrent default = 20" -ForegroundColor Green
} else {
    $failures += "pae_evaluator max_concurrent default != 20 (got '$pyOut')"
}

# 4) batch script syntax
$batchScript = "scripts/score_real_minimax_180_batch.py"
if (-not (Test-Path $batchScript)) {
    $failures += "$batchScript missing"
} else {
    $compileOut = & python -m py_compile $batchScript 2>&1
    if ($LASTEXITCODE -eq 0) {
        Write-Host "  PASS: $batchScript syntax OK" -ForegroundColor Green
    } else {
        $failures += "$batchScript syntax error: $compileOut"
    }
}

# 5) env gate: PYTHONIOENCODING=utf-8 required (Wave E.5 fix — was INFO-only, blocking now)
#    Korean Windows cp949 crashes on τ²-bench startup emoji per PLAN.md R16 + REPRODUCE.md §3.
if (-not $env:PYTHONIOENCODING) {
    $failures += "PYTHONIOENCODING not set (Korean Windows cp949 UnicodeError risk — set PYTHONIOENCODING=utf-8)"
} elseif ($env:PYTHONIOENCODING -ne "utf-8") {
    $failures += "PYTHONIOENCODING='$($env:PYTHONIOENCODING)' (expected 'utf-8')"
} else {
    Write-Host "  PASS: PYTHONIOENCODING=utf-8 set" -ForegroundColor Green
}

# 6) PYTHONUTF8=1 recommended (warn, not blocking)
if (-not $env:PYTHONUTF8) {
    Write-Host "  WARN: PYTHONUTF8 not set (recommended PYTHONUTF8=1)" -ForegroundColor Yellow
} else {
    Write-Host "  PASS: PYTHONUTF8=$($env:PYTHONUTF8)" -ForegroundColor Green
}

# verdict
if ($failures.Count -gt 0) {
    Write-Host ""
    Write-Host "VERDICT=D1-PRECONDITIONS-FAIL" -ForegroundColor Red
    foreach ($f in $failures) { Write-Host "  - $f" -ForegroundColor Red }
    exit 1
} else {
    Write-Host ""
    Write-Host "VERDICT=D1-PRECONDITIONS-PASS" -ForegroundColor Green
    exit 0
}
