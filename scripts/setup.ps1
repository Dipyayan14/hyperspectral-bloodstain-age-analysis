$ErrorActionPreference = 'Stop'
Set-Location (Split-Path $PSScriptRoot)
$raw = 'data/raw'
New-Item -ItemType Directory -Force $raw | Out-Null
$url = 'https://zenodo.org/api/records/3984905'
$archive = "$raw/HyperBlood.zip"
if (!(Test-Path "$raw/record.json")) {
    curl.exe -fsSL $url -o "$raw/record.json"
    if ($LASTEXITCODE) { throw 'Zenodo metadata download failed' }
}
$record = Get-Content -Raw "$raw/record.json" | ConvertFrom-Json
$file = $record.files[0]
if ($record.doi -ne '10.5281/zenodo.3984905' -or $file.key -ne 'HyperBlood.zip' -or
    $file.checksum -ne 'md5:fb0eb022d05c90b0781550d9759a8f49') { throw 'Unexpected Zenodo record' }
if (!(Test-Path $archive) -or (Get-Item $archive).Length -lt $file.size) {
    curl.exe -fsSL --connect-timeout 30 --speed-limit 1024 --speed-time 90 -C - "$url/files/HyperBlood.zip/content" -o $archive
    if ($LASTEXITCODE) { throw 'Archive download failed' }
}
if ((Get-Item $archive).Length -ne $file.size -or
    "md5:$((Get-FileHash $archive -Algorithm MD5).Hash)" -ne $file.checksum) {
    throw 'Archive failed verification'
}
$commit = git rev-parse HEAD
if ($LASTEXITCODE) { throw 'A Git commit is required for provenance' }
$dest = "$raw/extracted"
[IO.Compression.ZipFile]::ExtractToDirectory((Resolve-Path $archive).Path, [IO.Path]::GetFullPath($dest, $PWD.Path), $true)
$hashes = [ordered]@{}
$inputs = Get-Item 'data/ages.csv', "$raw/record.json", $archive, 'scripts/setup.ps1', 'scripts/inspect.ps1', 'config.json'
$inputs += Get-ChildItem $dest -File -Recurse
foreach ($item in ($inputs | Sort-Object FullName)) {
    $name = [IO.Path]::GetRelativePath($PWD.Path, $item.FullName).Replace('\','/')
    $hashes[$name] = (Get-FileHash -LiteralPath $item.FullName -Algorithm SHA256).Hash
    Write-Output "$name $($item.Length)"
}
$config = Get-Content -Raw config.json | ConvertFrom-Json
$inventory = & "$PSScriptRoot/inspect.ps1" -Root "$dest/HyperBlood" -Config $config
$inventory | Format-Table
[ordered]@{
    git_commit = $commit
    git_status = @(git status --porcelain)
    config = @{ doi = $record.doi; source = $url; checksum = $file.checksum; project = $config }
    inventory = $inventory
    sha256 = $hashes
} | ConvertTo-Json -Depth 5 | Set-Content "$raw/manifest.json" -Encoding utf8NoBOM
