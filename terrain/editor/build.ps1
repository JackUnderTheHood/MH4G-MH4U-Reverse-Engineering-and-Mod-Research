param(
    [Parameter(Mandatory=$true)][string]$Distribution,
    [ValidateSet('0.12.2','0.12.3','0.12.4')][string]$Revision = '0.12.4',
    [switch]$Synthetic,
    [switch]$CompileTests,
    [switch]$Pond,
    [switch]$AssetHosts
)
$ErrorActionPreference = 'Stop'
if ($Revision -ne '0.12.4' -and ($Synthetic -or $CompileTests -or $Pond)) {
    throw 'These test and optional pond hosts target 0.12.4. Select the historical revision for its editor and authoring hosts.'
}
$destination = [IO.Path]::GetFullPath($Distribution)
$source = [IO.Path]::GetFullPath($PSScriptRoot)
if ($destination.StartsWith($source.TrimEnd('\') + '\', [StringComparison]::OrdinalIgnoreCase) -or $destination -eq $source) {
    throw 'Use a separate private output folder outside the editor source directory.'
}
if (Test-Path -LiteralPath $destination) {
    if (Get-ChildItem -LiteralPath $destination -Force | Select-Object -First 1) { throw 'Choose an empty build output directory.' }
} else { New-Item -ItemType Directory -Path $destination | Out-Null }
$framework = Join-Path $env:WINDIR 'Microsoft.NET\Framework64\v4.0.30319'
$compiler = Join-Path $framework 'csc.exe'
if (!(Test-Path -LiteralPath $compiler -PathType Leaf)) { throw 'Windows x64 .NET Framework 4.x compiler is required.' }
$wpf = Join-Path $framework 'WPF'
$options = @('/nologo','/optimize+','/platform:x64','/codepage:65001','/warn:4',
    '/r:System.Core.dll','/r:System.Web.Extensions.dll','/r:System.Drawing.dll',
    '/r:System.Windows.Forms.dll','/r:System.IO.Compression.dll','/r:System.IO.Compression.FileSystem.dll',
    '/r:System.Xaml.dll',"/r:$wpf\WindowsBase.dll","/r:$wpf\PresentationCore.dll","/r:$wpf\PresentationFramework.dll")
Push-Location $PSScriptRoot
try {
    $sourceFiles = @{}
    foreach ($file in Get-ChildItem -LiteralPath src -File) { $sourceFiles[$file.Name] = $file.FullName }
    $guide = Join-Path $source 'docs\Guide.md'
    if ($Revision -ne '0.12.4') {
        $history = Join-Path $source "history\$Revision"
        $overlay = Get-Content -LiteralPath (Join-Path $history 'overlay.json') -Raw | ConvertFrom-Json
        foreach ($path in $overlay.omit) { $sourceFiles.Remove([IO.Path]::GetFileName($path)) }
        foreach ($path in $overlay.replace) {
            if ($path.StartsWith('src/')) { $sourceFiles[[IO.Path]::GetFileName($path)] = Join-Path $history $path }
            elseif ($path -eq 'docs/Guide.md') { $guide = Join-Path $history $path }
        }
    }
    $sources = $sourceFiles.GetEnumerator() | Where-Object { $_.Key -like '*.cs' } | Sort-Object Key | ForEach-Object Value
    $resources = @('Editor.xaml','Fields.xaml','Lighting.xaml','Seaway.xaml','Areas.xaml') | ForEach-Object { "/resource:$($sourceFiles[$_]),$_" }
    $options += $resources
    $executable = Join-Path $destination 'TerrainEditor.exe'
    $icon = Join-Path $destination 'terrain.ico'
    & .\tools\icon.ps1 -Destination $icon
    & $compiler @options /target:winexe "/win32icon:$icon" "/out:$executable" @sources
    if ($LASTEXITCODE) { throw 'Editor compilation failed.' }
    Copy-Item -LiteralPath $guide -Destination (Join-Path $destination 'Guide.md')
    if ($Pond) {
        $recipe = Join-Path (Split-Path -Parent $source) 'flattened-terrain\recipes\0.12.5-pond'
        $replacement = (Get-ChildItem -LiteralPath $recipe -Filter '*.cs').FullName
        $names = $replacement | ForEach-Object { [IO.Path]::GetFileName($_) }
        $pondSources = $sources | Where-Object { [IO.Path]::GetFileName($_) -notin $names }
        & $compiler @options /target:exe /main:Terrain.BuildPool "/out:$destination\BuildPool.exe" @pondSources @replacement
        if ($LASTEXITCODE) { throw 'Pond compiler failed.' }
    }
    if ($CompileTests) {
        $hostDirectory = Join-Path $destination 'asset-tests'
        New-Item -ItemType Directory -Path $hostDirectory | Out-Null
        Copy-Item -LiteralPath $executable -Destination $hostDirectory
        $tests = (Get-ChildItem -LiteralPath tests -Filter '*.cs' | Where-Object Name -ne 'SyntheticChecks.cs' | Sort-Object Name).FullName
        & $compiler @options /target:exe /main:Terrain.Tests "/r:$executable" "/out:$hostDirectory\TerrainEditor.Tests.exe" @tests
        if ($LASTEXITCODE) { throw 'Historical test compilation failed.' }
    }
    if ($AssetHosts) {
        $hosts = [ordered]@{
            BuildAreas = @('BuildAreas.cs','AreaProof.cs','AreaLightProof.cs','MountProof.cs')
            BuildTerraces = @('BuildTerraces.cs','FieldSheets.cs','VineViews.cs')
            BuildSeaway = @('BuildSeaway.cs','SeawaySheets.cs')
            BuildFields = @('BuildFields.cs')
            PlanExport = @('PlanExport.cs')
        }
        if ($Revision -eq '0.12.4') { $hosts.BuildFord = @('BuildFord.cs','FieldSheets.cs') }
        foreach ($name in $hosts.Keys) {
            $hostDir = Join-Path $destination $name
            New-Item -ItemType Directory -Path $hostDir | Out-Null
            Copy-Item -LiteralPath $executable -Destination $hostDir
            $hostSources = @($hosts[$name] | ForEach-Object { Join-Path (Join-Path $source 'tools') $_ })
            & $compiler @options /target:exe "/main:Terrain.$name" "/r:$executable" "/out:$hostDir\TerrainEditor.Tests.exe" @hostSources
            if ($LASTEXITCODE) { throw "$name host compilation failed." }
        }
    }
    if ($Synthetic) {
        $hostExe = Join-Path $destination 'TerrainEditor.Tests.exe'
        & $compiler @options /target:exe /main:Terrain.SyntheticChecks "/r:$executable" "/out:$hostExe" tests\SyntheticChecks.cs
        if ($LASTEXITCODE) { throw 'Synthetic test compilation failed.' }
        $plans = Join-Path (Split-Path -Parent $source) 'flattened-terrain\plans'
        & $hostExe $plans
        if ($LASTEXITCODE) { throw 'Synthetic checks failed.' }
    }
} finally { Pop-Location }
