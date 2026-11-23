# Source-only deployment to an EXISTING Combat Lab. Uses its original launcher.
[CmdletBinding()]
param(
    [Parameter(Mandatory=$true)][string]$InstallPath,
    [string]$PythonPath='C:\Python315\python.exe',
    [string]$GitPath='C:\Program Files\Git\cmd\git.exe',
    [string]$ExpectedMainCommit
)
$ErrorActionPreference='Stop'
$taskBaseCommit='1c45a4ab2b3fa5faf96ff8480d0605ec68d34639'
$taskInstallation=(Resolve-Path -LiteralPath $InstallPath).Path
if (!(Test-Path -LiteralPath (Join-Path $taskInstallation 'combat_lab\launcher.py'))) {
    throw 'This is not an existing Combat Lab installation.'
}
function Invoke-TaskGit {
    param([Parameter(ValueFromRemainingArguments=$true)][string[]]$Arguments)
    $taskOutput=& $GitPath -C $taskInstallation @Arguments
    if ($LASTEXITCODE -ne 0) { throw "Git failed: $($Arguments[0])" }
    return $taskOutput
}
function Assert-TaskIdle {
    $taskCounts=Invoke-TaskPythonSource @'
import os, sqlite3, pathlib, json
path = pathlib.Path(os.environ['LOCALAPPDATA']) / 'MystariaCombatLab/v1/experiments.sqlite3'
with sqlite3.connect(path.as_uri() + '?mode=ro', uri=True) as db:
    counts = dict(db.execute("SELECT state,count(*) FROM jobs WHERE state IN ('running','queued') GROUP BY state"))
print(json.dumps(counts))
'@
    $taskQueue=$taskCounts | ConvertFrom-Json
    if ($taskQueue.running -or $taskQueue.queued) { throw 'Active/queued experiments exist. Let them finish, then rerun; none were cancelled.' }
}
function Invoke-TaskPython {
    param([Parameter(ValueFromRemainingArguments=$true)][string[]]$Arguments)
    & $PythonPath @Arguments
    if ($LASTEXITCODE -ne 0) { throw "Validation/launcher failed: $($Arguments -join ' ')" }
}
function Invoke-TaskPythonSource {
    param([string]$Source)
    # Windows PowerShell 5.1 strips embedded quotes in native -c arguments.
    # Stdin preserves Python source verbatim across PowerShell 5.1 and 7.
    $taskOutput=$Source | & $PythonPath -
    if ($LASTEXITCODE -ne 0) { throw 'Deployment Python check failed; no unsafe continuation.' }
    return $taskOutput
}
Push-Location -LiteralPath $taskInstallation
try {
    $taskOrigin=Invoke-TaskGit remote get-url origin
    if ($taskOrigin -notin @('https://github.com/MyStalker/mystaria-combat-lab.git','git@github.com:MyStalker/mystaria-combat-lab.git')) {
        throw 'Unexpected origin; refusing to deploy.'
    }
    $taskDirty=Invoke-TaskGit status --porcelain --untracked-files=normal
    if ($taskDirty) { throw 'Local changes/untracked files exist. Preserve and reconcile them before deployment; no reset/stash was performed.' }
    Assert-TaskIdle
    Invoke-TaskGit fetch origin main
    $taskPublished=Invoke-TaskGit rev-parse origin/main
    if ($ExpectedMainCommit -and $taskPublished -ne $ExpectedMainCommit) { throw 'Remote main differs from the reviewed release. Review before proceeding.' }
    $taskVersion=Invoke-TaskGit show 'origin/main:combat_lab/__init__.py'
    if ($taskVersion -notmatch '0\.9\.0') { throw 'Remote main is not the reviewed Upgrade 2 release.' }
    $taskOriginalHead=Invoke-TaskGit rev-parse HEAD
    & $GitPath -C $taskInstallation merge-base --is-ancestor HEAD origin/main
    $taskAncestor=$LASTEXITCODE
    if ($taskAncestor -gt 1) { throw 'Cannot inspect source ancestry.' }
    if ($taskAncestor -eq 1) {
        & $GitPath -C $taskInstallation diff --quiet HEAD $taskBaseCommit --
        if ($LASTEXITCODE -ne 0) { throw 'Local history diverges and source is not the known 0.8.0 baseline. No files replaced.' }
    }
    # Preserve every old local branch and commit, including imported installation history.
    $taskDeployBranch='deployment/hp-d20-2-'+(Get-Date -Format 'yyyyMMdd-HHmmss')
    Invoke-TaskGit switch -c $taskDeployBranch origin/main
    if ((Invoke-TaskGit rev-parse HEAD) -ne $taskPublished) { throw 'Installed source ref mismatch.' }
    Invoke-TaskPython -m unittest discover -s tests -q
    Invoke-TaskPython scripts/validate_examples.py --smoke
    Invoke-TaskPython scripts/validate_hp_d20.py
    # These are the same launcher stop/start functions used by the existing shortcuts.
    Assert-TaskIdle
    Invoke-TaskPython -m combat_lab.launcher stop --console --confirm-stop
    Invoke-TaskPython -m combat_lab.launcher start --console
    Invoke-TaskPythonSource @'
import os, sqlite3, pathlib
path = pathlib.Path(os.environ['LOCALAPPDATA']) / 'MystariaCombatLab/v1/experiments.sqlite3'
with sqlite3.connect(path.as_uri() + '?mode=ro', uri=True) as db:
    row = db.execute('SELECT version FROM worker_capabilities WHERE id=1').fetchone()
assert row and row[0] == 'hp-d20-2', 'Restarted worker does not advertise hp-d20-2'
print('Running worker capability: hp-d20-2')
'@
    Invoke-TaskPythonSource @'
import json
from combat_lab.hp_d20_v2_batch import source_provenance
from combat_lab import VERSION
print(json.dumps(dict(engine_version=VERSION, installed_source=source_provenance()), indent=2))
'@
    Write-Output "Installed remote main $taskPublished in $taskInstallation. Previous HEAD preserved: $taskOriginalHead."
    Write-Output 'Worker restarted through the existing launcher. Refresh the EXISTING ChatGPT plugin, then run the connected seed-42 checks. Local readiness alone does not verify executed live source.'
} finally {
    Pop-Location
}
