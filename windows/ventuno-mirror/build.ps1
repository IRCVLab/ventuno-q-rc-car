param([string]$Destination = (Join-Path $PSScriptRoot 'build'))
$ErrorActionPreference = 'Stop'
$compiler = "$env:WINDIR\Microsoft.NET\Framework64\v4.0.30319\csc.exe"
[void][IO.Directory]::CreateDirectory($Destination)
foreach($name in 'VentunoMirror','VentunoReconnect'){
    $sources = @("$PSScriptRoot\$name.cs")
    if ($name -eq "VentunoMirror") { $sources += "$PSScriptRoot\MirrorLink.cs" }
    & $compiler /nologo /codepage:65001 /target:winexe /platform:x64 /optimize+ /r:Microsoft.CSharp.dll /r:System.Windows.Forms.dll /r:System.Drawing.dll "/out:$Destination\$name.exe" @sources
    if($LASTEXITCODE){ throw "Build failed for $name" }
}
