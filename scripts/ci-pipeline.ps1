param(
  [string]$Branch = (git branch --show-current),
  [string]$ProjectDir = "spi_poc",
  [string]$ResultsRoot = "ci-results"
)

$ErrorActionPreference = "Continue"
$commit = git rev-parse --short HEAD
$branchSafe = $Branch -replace "/", "_"
$outDir = Join-Path $ResultsRoot "$branchSafe`_$commit"
New-Item -ItemType Directory -Path $outDir -Force | Out-Null

Write-Host "=== CI Pipeline: $Branch / $commit ===" -ForegroundColor Cyan

$configureLog = Join-Path $outDir "configure.log"
$buildLog = Join-Path $outDir "build.log"
$testLog = Join-Path $outDir "test.log"
$summary = Join-Path $outDir "result.txt"

function Run-Log([string]$label, [scriptblock]$cmd, [string]$logFile) {
  Write-Host "--- $label ---" -ForegroundColor Yellow
  $output = & $cmd 2>&1 | Tee-Object -FilePath $logFile
  if ($LASTEXITCODE -ne 0) {
    Write-Host "$label FAILED (exit $LASTEXITCODE). See $logFile" -ForegroundColor Red
  } else {
    Write-Host "$label succeeded." -ForegroundColor Green
  }
  return $LASTEXITCODE
}

Push-Location $ProjectDir

$configureResult = Run-Log "CMake configure" { cmake -S . -B build } $configureLog
$buildResult = Run-Log "CMake build" { cmake --build build --config Debug } $buildLog
$testResult = Run-Log "ctest unit tests" { ctest --test-dir build --output-on-failure } $testLog

Pop-Location

@"
Branch: $Branch
Commit: $commit
Configure: $configureResult
Build: $buildResult
Test: $testResult
"@ | Out-File -FilePath $summary -Encoding utf8

Write-Host "=== Results stored in $outDir ===" -ForegroundColor Cyan
