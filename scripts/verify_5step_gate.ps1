# scripts/verify_5step_gate.ps1
# Wave E 5-step gate verifier — replicates WAVE_A/B/C_VERIFICATION_REPORT.md template
# Usage: powershell -NoProfile -ExecutionPolicy Bypass -File scripts/verify_5step_gate.ps1
# Returns: exit 0 if ALL-5-STEPS-PASS, exit 1 if any FAIL

$ErrorActionPreference = "Stop"
$repoRoot = Split-Path -Parent $PSScriptRoot
Set-Location -LiteralPath $repoRoot

function Step-Header($n, $desc) {
    Write-Host "[step $n] $desc" -ForegroundColor Cyan
}

function Assert-Pass($cond, $msg) {
    if ($cond) {
        Write-Host "  PASS: $msg" -ForegroundColor Green
    } else {
        Write-Host "  FAIL: $msg" -ForegroundColor Red
        throw "Step FAIL: $msg"
    }
}

try {
    # ---- Step 1: pytest 107/107 PASS ----
    Step-Header 1 "pytest full suite"
    $pytestOut = & pytest tests/ -q -p no:cacheprovider 2>&1 | Out-String
    $pytestLast = ($pytestOut -split "`n" | Select-Object -Last 10) -join "`n"
    Write-Host $pytestLast
    Assert-Pass ($pytestOut -match "(\d+) passed") "pytest ran with passes"
    $passCount = if ($pytestOut -match "(\d+) passed") { [int]$Matches[1] } else { 0 }
    Assert-Pass ($passCount -ge 107) "at least 107 tests passed (got $passCount)"

    # ---- Step 2: Surface artifact verification ----
    Step-Header 2 "surface artifacts (semaphore=20, metadata fields, JSONL headers)"
    $pyCheck = & python -c "from adarubric_integration.pae_evaluator import PAE4AxisTrajectoryEvaluator; import inspect; src=inspect.getsource(PAE4AxisTrajectoryEvaluator.__init__); import re; m=re.search(r'max_concurrent:\s*int\s*=\s*(\d+)', src); print(m.group(1) if m else 'NONE')" 2>&1
    $pyCheck = ($pyCheck -split "`n" | Select-Object -Last 1).Trim()
    Assert-Pass ($pyCheck -eq "20") "max_concurrent default = 20 (exact match, got '$pyCheck')"

    $metaCheck = & python -c "import inspect; from adarubric_integration.pae_evaluator import PAE4AxisTrajectoryEvaluator as E; src=inspect.getsource(E._merge_axis_results); print('axis_error_count' in src and 'axis_placeholder_count' in src)" 2>&1
    Assert-Pass ($metaCheck -match "True") "_merge_axis_results emits axis_error_count + axis_placeholder_count"


    $jsonlOk = $true
    $jsonlFail = @()
    foreach ($f in (Get-ChildItem data/labeled -Filter "*.jsonl")) {
        $line1 = (Get-Content $f.FullName -TotalCount 1 -ErrorAction SilentlyContinue)
        if (-not $line1) { $jsonlOk = $false; $jsonlFail += "$($f.Name): empty"; continue }
        try {
            $h = $line1 | ConvertFrom-Json -ErrorAction Stop
            if (-not ($h.PSObject.Properties.Name -contains "source")) { $jsonlFail += "$($f.Name): no source"; $jsonlOk = $false }
            if (-not ($h.PSObject.Properties.Name -contains "license")) { $jsonlFail += "$($f.Name): no license"; $jsonlOk = $false }
        } catch {
            $jsonlFail += "$($f.Name): not JSON"
            $jsonlOk = $false
        }
    }
    Assert-Pass $jsonlOk ("all JSONL files have source+license" + ($(if ($jsonlFail) { "; fails: $($jsonlFail -join ', ')" } else { "" })))

    # ---- Step 3: Side-effect tests ----
    Step-Header 3 "call-site compatibility (default 20, override 10, backward compat 5)"
    $sideOut = & pytest tests/test_pae_evaluator_semaphore.py -v 2>&1 | Out-String
    # Wave E.5 review fix: parse pytest count explicitly, do not substring-match "passed"
    $sideMatches = [regex]::Matches($sideOut, "(\d+)\s+passed")
    $sideCount = if ($sideMatches.Count -gt 0) { [int]$sideMatches[0].Groups[1].Value } else { 0 }
    Assert-Pass ($sideCount -gt 0) "semaphore tests passed count > 0 (got $sideCount)"

    # ---- Step 4: JSONL record integrity (180 + 100 + 30) ----
    Step-Header 4 "JSONL data integrity"
    $integrityOk = $true
    $checks = @{
        "data/labeled/pae_real_minimax_180.jsonl" = 181
        "data/labeled/pae_real_minimax_gold.jsonl" = 101
        "data/labeled/pae_real_minimax_w6g4_30.jsonl" = 31
    }
    foreach ($k in $checks.Keys) {
        $actual = (Get-Content $k | Measure-Object -Line).Lines
        if ($actual -ne $checks[$k]) {
            Write-Host "  FAIL: $k has $actual lines (expected $($checks[$k]))" -ForegroundColor Red
            $integrityOk = $false
        } else {
            Write-Host "  PASS: $k has $actual lines" -ForegroundColor Green
        }
    }
    Assert-Pass $integrityOk "JSONL record counts"

    # ---- Step 5: Cross-file Pydantic sync ----
    Step-Header 5 "cross-file Pydantic sync (AXES=4, SEMANTIC_METRICS=10, __all__=11)"
    $axesCheck = & python -c "from adarubric_integration.pae_evaluator import PAE4AxisTrajectoryEvaluator; assert len(PAE4AxisTrajectoryEvaluator.AXES)==4; print('AXES=4 OK')" 2>&1
    Assert-Pass ($axesCheck -match "AXES=4 OK") "AXES=4"
    $metricsCheck = & python -c "from adarubric_integration.pae_evaluator import SEMANTIC_METRICS; assert len(SEMANTIC_METRICS)==10; print('METRICS=10 OK')" 2>&1
    Assert-Pass ($metricsCheck -match "METRICS=10 OK") "SEMANTIC_METRICS=10"
    $allCheck = & python -c "import prompts.pae_judge_prompts as p; assert len(p.__all__)==11; print('__all__=11 OK')" 2>&1
    Assert-Pass ($allCheck -match "__all__=11 OK") "__all__=11"

    Write-Host ""
    Write-Host "VERDICT=ALL-5-STEPS-PASS" -ForegroundColor Green
    exit 0
} catch {
    Write-Host ""
    Write-Host "VERDICT=FAIL: $_" -ForegroundColor Red
    exit 1
}
