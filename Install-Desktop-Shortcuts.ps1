param(
    [string]$DesktopPath = [Environment]::GetFolderPath('Desktop'),
    [string]$PythonWindowless = 'C:\Python315\pythonw.exe'
)
$ErrorActionPreference = 'Stop'
try {
    if (-not (Test-Path -LiteralPath $pythonWindowless -PathType Leaf)) {
        throw "Missing $pythonWindowless. Repair the Python installation."
    }
    if (-not (Test-Path -LiteralPath (Join-Path $PSScriptRoot 'combat_lab\launcher.py'))) {
        throw 'Keep this installer in the Mystaria Combat Lab project folder.'
    }
    if (-not (Test-Path -LiteralPath $DesktopPath -PathType Container)) {
        throw 'Your desktop folder is unavailable. Check OneDrive or Windows folder settings.'
    }
    $shell = New-Object -ComObject WScript.Shell
    $entries = @{
        'Mystaria Combat Lab' = 'start'
        'Stop Mystaria Combat Lab' = 'stop'
        'Mystaria Combat Lab Status' = 'status'
        'Mystaria Combat Lab Credentials' = 'credentials'
    }
    foreach ($name in $entries.Keys) {
        $shortcut = $shell.CreateShortcut((Join-Path $DesktopPath ($name + '.lnk')))
        $shortcut.TargetPath = $pythonWindowless
        $shortcut.Arguments = '-m combat_lab.launcher ' + $entries[$name]
        $shortcut.WorkingDirectory = $PSScriptRoot
        $shortcut.Description = 'Manage only Mystaria Combat Lab; use your existing tunnel and plugin.'
        $shortcut.IconLocation = "$env:SystemRoot\System32\shell32.dll,21"
        $shortcut.Save()
    }
    Write-Host 'Installed four Mystaria Combat Lab desktop shortcuts. No administrator access is needed.'
} catch {
    Write-Error "Could not install desktop shortcuts: $($_.Exception.Message)"
    exit 1
}
