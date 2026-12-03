param([string]$ScriptName = "create_landscape_test.py")
$root=(Get-Location).Path
$exe='C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe'
$p=Start-Process $exe -WindowStyle Hidden -ArgumentList @("$root\UE5Sandbox.uproject",'-run=pythonscript',"-script=$root\Tools\$ScriptName",'-nullrhi','-unattended','-NoP4','-NoSound','-NoSplash',"-abslog=$root\Saved\Diagnostics\BuildLandscape.log") -PassThru
$p.WaitForExit()
rg 'LogPython: (Error|Warning)|LANDSCAPE_SCATTER|LANDSCAPE_TEST_OK|Fatal error' Saved/Diagnostics/BuildLandscape.log | Select-Object -First 23
exit $p.ExitCode

