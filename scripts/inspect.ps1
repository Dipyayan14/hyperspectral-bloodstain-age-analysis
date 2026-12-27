param($Root, $Config)
$ErrorActionPreference = 'Stop'
$ages = Import-Csv data/ages.csv
$headers = Get-ChildItem "$Root/data" -Filter *.hdr
if ((Compare-Object $headers.Name $ages.filename) -or
    ($ages.filename | Group-Object | Where-Object Count -ne 1)) {
    throw 'Expected exactly one mapping per ENVI header'
}
foreach ($row in $ages) {
    $stem = $row.code.Replace('(','_').Replace(')','')
    if ($row.filename -cne "$stem.hdr") { throw "Check mapping for $stem" }
    $header = Get-Content -Raw "$Root/data/$stem.hdr"
    $lines = [int][regex]::Match($header,'(?m)^lines = (\d+)').Groups[1].Value
    $width = [int][regex]::Match($header,'(?m)^samples = (\d+)').Groups[1].Value
    $bands = [int][regex]::Match($header,'(?m)^bands = (\d+)').Groups[1].Value
    $other = $row.code -eq $Config.cross_instrument.code
    $camera = if ($other) { $Config.cross_instrument } else { $Config.soc710 }
    if ($bands -ne $camera.bands -or (Get-Item "$Root/data/$stem.float").Length -ne 4*$lines*$width*$bands) {
        throw "Unexpected cube dimensions for $stem"
    }
    # Verify the distributed NPY v1 layout before reading any class IDs.
    $zip = [IO.Compression.ZipFile]::OpenRead((Resolve-Path "$Root/anno/$stem.npz").Path)
    try {
        $entry = $zip.GetEntry('gt.npy')
        if (!$entry -or $zip.Entries.Count -ne 1) { throw "Unexpected NPZ contents for $stem" }
        $stream = $entry.Open()
        $bytes = [byte[]]::new($entry.Length)
        $stream.ReadExactly($bytes)
    } finally { $zip.Dispose() }
    $offset = 10 + [BitConverter]::ToUInt16($bytes,8)
    $meta = [Text.Encoding]::ASCII.GetString($bytes,10,$offset-10)
    if ([BitConverter]::ToString($bytes,0,8) -ne '93-4E-55-4D-50-59-01-00' -or
        !$meta.Contains("'descr': '<i4'") -or !$meta.Contains("'fortran_order': False") -or
        !$meta.Contains("'shape': ($lines, $width)") -or $bytes.Length-$offset -ne 4*$lines*$width) {
        throw "Unexpected annotation for $stem $meta"
    }
    $gt = [int[]]::new($lines*$width)
    [Buffer]::BlockCopy($bytes,$offset,$gt,0,$bytes.Length-$offset)
    $blood = 0
    $uncertain = 0
    foreach ($id in $gt) {
        if ($id -eq $Config.blood_class) { $blood++ }
        elseif ($id -eq $Config.uncertain_class) { $uncertain++ }
    }
    $onRow = if (!$other) {
        $start = $Config.soc710.reported_damaged_row*$width
        @($gt[$start..($start+$width-1)] -eq $Config.blood_class).Count
    }
    [pscustomobject]@{
        code=$row.code; filename=$row.filename; annotation="$stem.npz"
        lines=$lines; samples=$width; bands=$bands; blood=$blood
        uncertain=$uncertain; blood_on_damaged_row=$onRow
    }
}
