# Narrow, staged deployment entry point. No policy/ACL changes or credentials.
[CmdletBinding()]
param(
    [Parameter(Mandatory=$true)][string]$ExpectedMainCommit,
    [string]$InstallPath,
    [string]$PythonPath='C:\Python315\python.exe',
    [string]$GitPath='C:\Program Files\Git\cmd\git.exe',
    [switch]$PreflightOnly
)
$ErrorActionPreference='Stop'
if (!$InstallPath) {
    $taskLink='C:\AI_Stuff\Combat Test Tunnel\Mystaria Combat Lab.lnk'
    if (!(Test-Path -LiteralPath $taskLink)) { throw 'Supply existing -InstallPath.' }
    $taskShortcut=(New-Object -ComObject WScript.Shell).CreateShortcut($taskLink)
    if ($taskShortcut.Arguments -ne '-m combat_lab.launcher start') { throw 'Unexpected shortcut.' }
    $InstallPath=$taskShortcut.WorkingDirectory
}
$taskSource=(Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '..')).Path
$taskArguments=@('-m','combat_lab.deployment','--install',$InstallPath,'--expected',$ExpectedMainCommit,'--python',$PythonPath,'--git',$GitPath)
if ($PreflightOnly) { $taskArguments+='--preflight-only' }
Push-Location -LiteralPath $taskSource
try {
    & $PythonPath @taskArguments
    if ($LASTEXITCODE -ne 0) { throw 'Guarded deployment stopped; inspect reported error. No permission escalation attempted.' }
} finally { Pop-Location }
