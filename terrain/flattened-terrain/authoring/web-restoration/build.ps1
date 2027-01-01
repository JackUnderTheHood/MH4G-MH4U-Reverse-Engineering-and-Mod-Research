
param(
    [Parameter(Mandatory=$true)][string]$Editor,
    [string]$ExpectedSha='311528b0221c386f9b1f38a55fed71b7ac6c7794c3cc3c4e106e032db36fa58d'
)
$ErrorActionPreference='Stop'
if (!(Test-Path -LiteralPath (Join-Path (Split-Path -Parent $PSScriptRoot) '.mh4t-author-workspace'))) { throw 'Stage a private author workspace first.' }
$framework = Join-Path $env:WINDIR 'Microsoft.NET\Framework64\v4.0.30319'
$wpf = Join-Path $framework 'WPF'
$copy = Join-Path $PSScriptRoot 'TerrainEditor.exe'
$test = Join-Path $PSScriptRoot 'TerrainEditor.Tests.exe'
if ((Get-FileHash -LiteralPath $Editor).Hash -ne $ExpectedSha -or (Get-Item -LiteralPath $Editor).VersionInfo.FileVersion -ne '0.12.2.0') { throw 'Require verified 0.12.2 editor assembly.' }
Copy-Item -LiteralPath $Editor -Destination $copy
$options = @('/nologo','/optimize+','/platform:x64','/codepage:65001','/target:exe','/main:Terrain.Rebuild',
    '/r:System.Core.dll','/r:System.Xaml.dll','/r:System.IO.Compression.dll','/r:System.IO.Compression.FileSystem.dll',
    "/r:$wpf\WindowsBase.dll","/r:$wpf\PresentationCore.dll","/r:$wpf\PresentationFramework.dll","/r:$copy","/out:$test")
& "$framework\csc.exe" @options "$PSScriptRoot\Rebuild.cs"
if ($LASTEXITCODE) { throw 'Rebuild host compilation failed.' }
