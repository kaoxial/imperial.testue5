$ErrorActionPreference='Stop'
$root=(Get-Location).Path
$exe='C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe'
$diag="$root\Saved\Diagnostics"
$gpuBefore = (& nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits | Select-Object -First 1).Trim()
Write-Output "Device VRAM before launch: $gpuBefore MiB"
$p=Start-Process $exe -ArgumentList @("$root\UE5Sandbox.uproject",'/Game/LandscapeTest','-game','-windowed','-ResX=2560','-ResY=1440','-ForceRes','-LandscapeBench','-NoSplash','-NoP4','-NoSound','-NoVSync','-ExecCmds="t.MaxFPS 0,r.ScreenPercentage 100"',"-abslog=$diag\LandscapeGame.log") -PassThru
$p.Id | Set-Content "$diag\LandscapeGame.pid"
$timestamp = [DateTime]::UtcNow
$first = $true
for ($sample=0; $sample -lt 100; $sample++) {
    Start-Sleep -Seconds 1
    $p.Refresh()
    if ($p.HasExited) { Write-Output "Exited: $($p.ExitCode)"; break }
    $device = (& nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits | Select-Object -First 1).Trim()
    $procDedicated = $null
    try {
        $segments = Get-CimInstance Win32_PerfFormattedData_GPUPerformanceCounters_GPUProcessMemory -Filter "Name LIKE 'pid_$($p.Id)_%'" -ErrorAction Stop
        if ($segments) { $procDedicated = [Math]::Round(($segments | Measure-Object DedicatedUsage -Sum).Sum / 1MB) }
    } catch {}
    $record = [pscustomobject]@{
        Seconds = [Math]::Round(([DateTime]::UtcNow - $timestamp).TotalSeconds,1)
        ProcessId = $p.Id
        WorkingSetMiB = [Math]::Round($p.WorkingSet64 / 1MB)
        PrivateMiB = [Math]::Round($p.PrivateMemorySize64 / 1MB)
        DedicatedProcessMiB = $procDedicated
        DedicatedDeviceMiB = [int]$device
        BaselineDeviceMiB = [int]$gpuBefore
    }
    $record | Export-Csv "$diag\LandscapeMemory.csv" -NoTypeInformation -Append
    if ((Test-Path "$diag\LandscapePerformance.csv") -and (Get-Content "$diag\LandscapePerformance.csv" -Tail 1) -like 'aerial,*' -and (Test-Path "$diag\Landscape_aerial.png")) { break }
}
Write-Output "Landscape game PID: $($p.Id)"
if (Test-Path "$diag\LandscapePerformance.csv") { Get-Content "$diag\LandscapePerformance.csv" -Tail 2 }
