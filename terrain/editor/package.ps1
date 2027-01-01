param(
    [Parameter(Mandatory=$true)][string]$Distribution,
    [Parameter(Mandatory=$true)][string]$Output
)
$ErrorActionPreference = 'Stop'
$root = [IO.Path]::GetFullPath($Distribution)
$zip = [IO.Path]::GetFullPath($Output)
$source = [IO.Path]::GetFullPath($PSScriptRoot)
if ($zip.StartsWith($source.TrimEnd('\') + '\', [StringComparison]::OrdinalIgnoreCase) -or (Test-Path -LiteralPath $zip)) {
    throw 'Choose a new private ZIP output outside the editor source directory.'
}
$files = @('TerrainEditor.exe','Guide.md') | ForEach-Object { Join-Path $root $_ }
Compress-Archive -LiteralPath $files -DestinationPath $zip
Add-Type -AssemblyName System.IO.Compression.FileSystem
$archive = [System.IO.Compression.ZipFile]::OpenRead($zip)
try {
    if ($archive.Entries.Count -ne 2) { throw 'Unexpected package contents' }
    foreach ($entry in $archive.Entries) {
        if ($entry.FullName -notin @('Guide.md','TerrainEditor.exe')) { throw 'Unexpected package path' }
        $stream = $entry.Open()
        try {
            if ((Get-FileHash -LiteralPath (Join-Path $root $entry.FullName)).Hash -ne (Get-FileHash -InputStream $stream).Hash) {
                throw 'Package readback mismatch'
            }
        } finally { $stream.Dispose() }
    }
} finally { $archive.Dispose() }
Get-FileHash -LiteralPath $zip
