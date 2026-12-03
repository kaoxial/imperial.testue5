[CmdletBinding()]
param(
    [Parameter(Mandatory)][ValidatePattern('^[a-zA-Z0-9_-]+$')][string]$Label,
    [ValidateSet('Game','Editor')][string]$Mode = 'Game',
    [string]$Console = 't.MaxFPS 0,r.ScreenPercentage 100',
    [switch]$Flight,
    [switch]$LeaveRunning
)
$ErrorActionPreference = 'Stop'
$root = (Get-Item (Join-Path $PSScriptRoot '..')).FullName
$diag = Join-Path $root 'Saved\Diagnostics'
$output = Join-Path $diag $Label
if (Test-Path $output) { throw "Benchmark label already exists: $output" }
New-Item $output -ItemType Directory | Out-Null
$exe = 'C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe'
$baseline = [int](& nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits | Select-Object -First 1)
$artifacts = 'LandscapePerformance.csv','Landscape_ground.png','Landscape_aerial.png'
if ($Flight) { $artifacts += 'Landscape_flight.png' }
foreach ($name in $artifacts) {
    $old = Join-Path $diag $name
    if (Test-Path $old) { Move-Item -LiteralPath $old -Destination (Join-Path $output ("Previous_" + $name)) }
}
$start = [DateTime]::UtcNow
$args = @("`"$root\UE5Sandbox.uproject`"", '/Game/LandscapeTest', '-LandscapeBench', '-LandscapeMemReport',
    '-NoP4', '-NoSound', '-NoVSync', '-NoSplash', '-ForceRes', "-abslog=`"$output\Run.log`"",
    "-ExecCmds=`"$Console`"")
if ($Flight) {
    $args += '-LandscapeFlightBench'
}
$lastView = if ($Flight) { 'flight' } else { 'aerial' }
if ($Mode -eq 'Game') {
    $args += @('-game','-windowed','-ResX=2560','-ResY=1440')
} else {
    $args += '-ini:EditorSettings:[/Script/UnrealEd.EditorPerformanceSettings]:bThrottleCPUWhenNotForeground=False'
    $args += "-ExecutePythonScript=`"$root\Tools\start_landscape_pie.py`""
}
$p = Start-Process $exe -ArgumentList $args -PassThru
$p.Id | Set-Content (Join-Path $output 'Process.id')
Write-Output "$Label ($Mode) started. GPU baseline $baseline MiB. PID $($p.Id)."
$done = $false
for ($sample=0; $sample -lt 135; $sample++) {
    Start-Sleep -Seconds 1
    $p.Refresh()
    if ($p.HasExited) { break }
    $device = [int](& nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits | Select-Object -First 1)
    $proc = Get-CimInstance Win32_PerfFormattedData_GPUPerformanceCounters_GPUProcessMemory -Filter "Name LIKE 'pid_$($p.Id)_%'" -ErrorAction SilentlyContinue
    $local = if ($proc) { [Math]::Round(($proc | Measure-Object DedicatedUsage -Sum).Sum / 1MB) }
    $shared = if ($proc) { [Math]::Round(($proc | Measure-Object SharedUsage -Sum).Sum / 1MB) }
    [pscustomobject]@{
        Seconds = [Math]::Round(([DateTime]::UtcNow - $start).TotalSeconds,1)
        WorkingSetMiB = [Math]::Round($p.WorkingSet64 / 1MB)
        DedicatedProcessMiB = $local
        SharedProcessMiB = $shared
        DedicatedDeviceMiB = $device
        BaselineDeviceMiB = $baseline
    } | Export-Csv (Join-Path $output 'Memory.csv') -NoTypeInformation -Append
    $report = Join-Path $diag $artifacts[0]
    if ((Test-Path $report) -and (Get-Content $report -Tail 1) -like "$lastView,*" -and (Test-Path (Join-Path $diag $artifacts[-1]))) {
        $done = $true
        Start-Sleep -Seconds 4
        break
    }
}
foreach ($name in $artifacts) {
    $file = Join-Path $diag $name
    if (Test-Path $file) { Copy-Item -LiteralPath $file -Destination $output }
}
$reports = Join-Path $root 'Saved\Profiling\MemReports'
if (Test-Path $reports) {
    $memReport = Get-ChildItem $reports -Recurse -Filter *.memreport | Where-Object LastWriteTimeUtc -GT $start | Sort-Object LastWriteTime -Descending | Select-Object -First 1
    if ($memReport) { Copy-Item -LiteralPath $memReport.FullName -Destination (Join-Path $output 'Rendering.memreport') }
}
$p.Refresh()
if (!$LeaveRunning -and !$p.HasExited) {
    [void]$p.CloseMainWindow()
    if (!$p.WaitForExit(4000) -and $Mode -eq 'Editor') {
        $p.Refresh()
        [void]$p.CloseMainWindow()
    }
    if (!$p.HasExited -and !$p.WaitForExit(18000)) { throw "The benchmark window for $Label remained open. PID $($p.Id)" }
}
if (!$done) { throw "Benchmark did not capture both views. Inspect $output\Run.log" }
Get-Content (Join-Path $output 'LandscapePerformance.csv')

