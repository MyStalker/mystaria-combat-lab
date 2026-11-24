# Guarded source-only deployment through the EXISTING installation and launcher.
[CmdletBinding()]
param(
    [Parameter(Mandatory=$true)][string]$ExpectedMainCommit,
    [string]$InstallPath,
    [string]$PythonPath='C:\Python315\python.exe',
    [string]$GitPath='C:\Program Files\Git\cmd\git.exe'
)
$ErrorActionPreference='Stop'
if ($ExpectedMainCommit -notmatch '^[0-9a-f]{40}$') { throw 'An exact reviewed main commit is required.' }
if (!$InstallPath) {
    $taskLinks=@(
        (Join-Path ([Environment]::GetFolderPath('Desktop')) 'Mystaria Combat Lab.lnk'),
        'C:\AI_Stuff\Combat Test Tunnel\Mystaria Combat Lab.lnk'
    )
    $taskLink=$taskLinks | Where-Object { Test-Path -LiteralPath $_ } | Select-Object -First 1
    if (!$taskLink) { throw 'Existing shortcut not found. Supply -InstallPath with the existing Combat Lab source directory.' }
    $taskShortcut=(New-Object -ComObject WScript.Shell).CreateShortcut($taskLink)
    if ($taskShortcut.Arguments -ne '-m combat_lab.launcher start') { throw 'Unexpected shortcut; supply -InstallPath explicitly.' }
    $InstallPath=$taskShortcut.WorkingDirectory
}
$taskInstallation=(Resolve-Path -LiteralPath $InstallPath).Path
if (!(Test-Path -LiteralPath (Join-Path $taskInstallation 'combat_lab\launcher.py'))) { throw 'Not an existing Combat Lab installation.' }
function Invoke-TaskGit {
    param([Parameter(ValueFromRemainingArguments=$true)][string[]]$Arguments)
    $taskOutput=& $GitPath -C $taskInstallation @Arguments
    if ($LASTEXITCODE -ne 0) { throw "Git failed: $($Arguments[0]); deployment stopped." }
    return $taskOutput
}
function Invoke-TaskPython {
    param([Parameter(ValueFromRemainingArguments=$true)][string[]]$Arguments)
    & $PythonPath @Arguments
    if ($LASTEXITCODE -ne 0) { throw "Validation/launcher failed: $($Arguments -join ' ')" }
}
function Invoke-TaskPythonSource {
    param([string]$Source)
    $taskOutput=$Source | & $PythonPath -
    if ($LASTEXITCODE -ne 0) { throw 'Deployment Python check failed; no unsafe continuation.' }
    return $taskOutput
}
function Assert-TaskIdle {
    $taskCounts=Invoke-TaskPythonSource @'
import json,os,pathlib,sqlite3
p=pathlib.Path(os.environ['LOCALAPPDATA'])/'MystariaCombatLab/v1/experiments.sqlite3'
with sqlite3.connect(p.as_uri()+'?mode=ro',uri=True) as db:
    print(json.dumps(dict(db.execute("SELECT state,count(*) FROM jobs WHERE state IN ('running','queued') GROUP BY state"))))
'@
    $taskQueue=$taskCounts | ConvertFrom-Json
    if ($taskQueue.running -or $taskQueue.queued) { throw 'Let active/queued experiments finish, then rerun. Nothing was cancelled.' }
}
Push-Location -LiteralPath $taskInstallation
try {
    $taskOrigin=Invoke-TaskGit remote get-url origin
    if ($taskOrigin -notin @('https://github.com/MyStalker/mystaria-combat-lab.git','git@github.com:MyStalker/mystaria-combat-lab.git')) { throw 'Unexpected origin.' }
    if (Invoke-TaskGit status --porcelain --untracked-files=normal) { throw 'Preserve/reconcile local changes first. No reset or stash was performed.' }
    Assert-TaskIdle
    Invoke-TaskGit fetch origin main
    $taskPublished=Invoke-TaskGit rev-parse origin/main
    if ($taskPublished -ne $ExpectedMainCommit) { throw 'Main moved since review. Review the newer release before installing.' }
    $taskVersion=Invoke-TaskGit show 'origin/main:combat_lab/__init__.py'
    if ($taskVersion -notmatch '0\.13\.1') { throw 'Remote main is not Upgrade 3.4.' }
    $taskPrevious=Invoke-TaskGit rev-parse HEAD
    & $GitPath -C $taskInstallation merge-base --is-ancestor HEAD origin/main
    if ($LASTEXITCODE -ne 0) { throw 'Installed history diverges. No source replaced; reconcile without losing local branches.' }
    $taskDeployBranch='deployment/training-1-'+(Get-Date -Format 'yyyyMMdd-HHmmss')
    Invoke-TaskGit switch -c $taskDeployBranch origin/main
    if ((Invoke-TaskGit rev-parse HEAD) -ne $ExpectedMainCommit) { throw 'Installed commit mismatch.' }
    Invoke-TaskPython -m unittest discover -s tests -q
    Invoke-TaskPython scripts/validate_examples.py --smoke
    Invoke-TaskPython scripts/validate_hp_d20.py
    Invoke-TaskPython scripts/verify_training_exports.py
    Assert-TaskIdle
    Invoke-TaskPython -m combat_lab.launcher stop --console --confirm-stop
    Invoke-TaskPython -m combat_lab.launcher start --console
    Invoke-TaskPythonSource @'
import json,os,pathlib,sqlite3
from combat_lab import VERSION
from combat_lab.training_batch import source_provenance
p=pathlib.Path(os.environ['LOCALAPPDATA'])/'MystariaCombatLab/v1/experiments.sqlite3'
with sqlite3.connect(p.as_uri()+'?mode=ro',uri=True) as db:
    row=db.execute('SELECT version FROM worker_capabilities WHERE id=1').fetchone()
    runtime=db.execute('SELECT engine_version,source_json FROM worker_runtime WHERE id=1').fetchone()
    beat=db.execute('SELECT heartbeat FROM worker WHERE id=1').fetchone()
import time
assert row and row[0]=='specialty-weapons-1','Running worker is not specialty-weapons-1'
assert beat and 0 <= time.time()-beat[0] < 10,'Worker heartbeat is stale'
assert runtime and runtime[0]==VERSION=='0.13.1','Running engine version mismatch'
installed_source=source_provenance()
running_source=json.loads(runtime[1])
assert running_source['engine_source_sha256']==installed_source['engine_source_sha256'],'Running source mismatch'
assert running_source['source_commit']==installed_source['source_commit'],'Running checkout mismatch'
from combat_lab.mcp import TOOLS
from combat_lab.mcp_discovery import diagnostics
adapter_discovery=diagnostics(TOOLS,VERSION)
assert adapter_discovery['tools_list_bytes']<32768,'Discovery catalog exceeds the project regression budget'
print(json.dumps(dict(engine_version=runtime[0],worker_capability=row[0],source=running_source,adapter_discovery=adapter_discovery),indent=2))
'@
    Write-Output "Installed $taskPublished. Previous HEAD preserved: $taskPrevious."
    Write-Output 'Refresh the EXISTING Combat Lab plugin. Ask ChatGPT to run all representative Upgrade 3.4 seed-42 examples twice and compare digests. Deployment is not independently verified until those connected runs succeed.'
} finally {
    Pop-Location
}
