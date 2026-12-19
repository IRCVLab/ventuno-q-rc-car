param([string]$Destination = (Join-Path $PSScriptRoot 'build'))
$ErrorActionPreference = 'Stop'
$compiler = "$env:WINDIR\Microsoft.NET\Framework64\v4.0.30319\csc.exe"
[void][IO.Directory]::CreateDirectory($Destination)
foreach($name in 'VentunoMirror','VentunoReconnect'){
    & $compiler /nologo /target:winexe /platform:x64 /optimize+ /r:Microsoft.CSharp.dll /r:System.Windows.Forms.dll /r:System.Drawing.dll "/out:$Destination\$name.exe" "$PSScriptRoot\$name.cs"
    if($LASTEXITCODE){ throw "Build failed for $name" }
}
