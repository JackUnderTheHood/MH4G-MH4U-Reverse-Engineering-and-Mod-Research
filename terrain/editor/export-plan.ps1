param(
    [Parameter(Mandatory=$true)][string]$ExportHost,
    [Parameter(Mandatory=$true)][string]$Plan,
    [Parameter(Mandatory=$true)][string]$Output,
    [ValidateSet('JPN','USA','EUR','all')][string]$Region = 'all',
    [ValidateSet('Azahar','Luma3DS','both')][string]$Platform = 'both',
    [ValidatePattern('^[A-Za-z]$')][string]$ShortDrive
)
$ErrorActionPreference = 'Stop'
$executable = (Get-Item -LiteralPath $ExportHost).FullName
$inputPlan = (Get-Item -LiteralPath $Plan).FullName
$destination = [IO.Path]::GetFullPath($Output)
if (Test-Path -LiteralPath $destination) { throw 'Choose a fresh private output folder.' }
if ([String]::IsNullOrWhiteSpace($ShortDrive)) {
    & $executable $inputPlan $destination $Region $Platform
    if ($LASTEXITCODE) { throw 'Plan export failed.' }
    return
}
# Some desktop .NET Framework systems still cap fully qualified paths at 260
# characters. Map only the user's chosen private output parent, then remove
# that temporary alias even when the authoring host fails.
$parent = (Get-Item -LiteralPath (Split-Path -Parent $destination)).FullName
$drive = $ShortDrive.ToUpperInvariant() + ':'
if (Get-PSDrive -Name $ShortDrive -ErrorAction SilentlyContinue) { throw 'Choose an unused temporary drive letter.' }
& subst.exe $drive $parent
if ($LASTEXITCODE) { throw 'Could not establish temporary private staging alias.' }
try {
    $mapped = $drive + '\' + (Split-Path -Leaf $destination)
    & $executable $inputPlan $mapped $Region $Platform
    if ($LASTEXITCODE) { throw 'Plan export failed.' }
} finally {
    & subst.exe $drive /D
    if ($LASTEXITCODE) { throw 'Remove the temporary staging drive alias before proceeding.' }
}
