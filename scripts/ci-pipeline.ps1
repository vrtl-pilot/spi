param(
  [string]$Branch = (git branch --show-current),
  [string]$Folders = "",
  [string]$ResultsRoot = "ci-results"
)

$ErrorActionPreference = "Continue"
$commit = git rev-parse --short HEAD
$branchSafe = $Branch -replace "/", "_"

Write-Host "=== CI Pipeline: $Branch / $commit ===" -ForegroundColor Cyan

# Detect changed CMake folders if not specified
if ([string]::IsNullOrWhiteSpace($Folders)) {
  $changed = git diff --name-only HEAD~1 HEAD 2>$null | ForEach-Object { Split-Path $_ -Parent } | Select-Object -Unique
  $folders = @()
  foreach ($dir in $changed) {
    if ($dir -and (Test-Path (Join-Path $dir "CMakeLists.txt"))) {
      $folders += $dir
    }
  }
} else {
  $folders = $Folders -split ","
}

if ($folders.Count -eq 0) {
  Write-Host "No changed CMake folders found." -ForegroundColor Yellow
  exit 0
}

Write-Host "Changed folders: $($folders -join ', ')" -ForegroundColor Cyan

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

foreach ($folder in $folders) {
  Write-Host "=== Processing $folder ===" -ForegroundColor Cyan

  $outDir = Join-Path $ResultsRoot "$branchSafe`_$commit`_$folder"
  New-Item -ItemType Directory -Path $outDir -Force | Out-Null

  Push-Location $folder

  $configureResult = Run-Log "CMake configure" { cmake -S . -B build } "configure.log"
  $buildResult = Run-Log "CMake build" { cmake --build build } "build.log"
  $testResult = Run-Log "ctest unit tests" { ctest --test-dir build --output-on-failure --output-junit test-results.xml } "test.log"

  # Coverage
  $coverageResult = "skipped"
  if (Test-Path "build/CMakeFiles") {
    $covOutput = & lcov --capture --directory build --output-file coverage.info --rc lcov_branch_coverage=0 --ignore-errors inconsistent 2>&1
    if ($LASTEXITCODE -eq 0) {
      & lcov --remove coverage.info '/usr/*' --output-file coverage.info 2>$null
      & genhtml coverage.info --output-directory coverage-html 2>$null
      $coverageResult = "success"
    } else {
      $coverageResult = "failure"
    }
  }

  Pop-Location

  # Store results
  if (Test-Path (Join-Path $folder "configure.log")) {
    Copy-Item (Join-Path $folder "configure.log") $outDir -Force
  }
  if (Test-Path (Join-Path $folder "build")) {
    Compress-Archive -Path (Join-Path $folder "build/*") -DestinationPath (Join-Path $outDir "build-logs.zip") -Force
  }
  if (Test-Path (Join-Path $folder "test-results.xml")) {
    Copy-Item (Join-Path $folder "test-results.xml") $outDir -Force
  }
  if (Test-Path (Join-Path $folder "coverage.info")) {
    Copy-Item (Join-Path $folder "coverage.info") $outDir -Force
  }
  if (Test-Path (Join-Path $folder "coverage-html")) {
    Compress-Archive -Path (Join-Path $folder "coverage-html/*") -DestinationPath (Join-Path $outDir "coverage-html.zip") -Force
  }

  $summary = Join-Path $outDir "result.txt"
  @"
Branch: $Branch
Commit: $commit
Folder: $folder
Configure: $configureResult
Build: $buildResult
Test: $testResult
Coverage: $coverageResult
"@ | Out-File -FilePath $summary -Encoding utf8

  Write-Host "=== Done $folder ===" -ForegroundColor Cyan
}

Write-Host "=== All results stored in $ResultsRoot ===" -ForegroundColor Cyan
