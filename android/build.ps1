param(
    [Parameter(Mandatory)][string]$ApkPath,
    [string]$AndroidJar = "$env:ANDROID_HOME/platforms/android-35/android.jar",
    [string]$BuildTools = "$env:ANDROID_HOME/build-tools/35.0.0",
    [string]$Jdk = $env:JAVA_HOME,
    [string]$KeyDirectory = "$env:LOCALAPPDATA/IRCVLab/VentunoFPV"
)

$ErrorActionPreference = 'Stop'
foreach ($tool in @($AndroidJar, "$BuildTools/aapt2.exe", "$Jdk/bin/javac.exe")) {
    if (!(Test-Path -LiteralPath $tool -PathType Leaf)) { throw "Missing build dependency: $tool" }
}

function Run-Tool([string]$Program, [string[]]$Arguments) {
    & $Program @Arguments
    if ($LASTEXITCODE -ne 0) { throw "$Program exited with $LASTEXITCODE" }
}

$work = Join-Path ([IO.Path]::GetTempPath()) ('ventuno-fpv-' + [guid]::NewGuid())
$classes = Join-Path $work 'classes'
New-Item -ItemType Directory -Path $work, $classes, $KeyDirectory -Force | Out-Null
$key = Join-Path $KeyDirectory 'ventuno-fpv.p12'
$keySecret = Join-Path $KeyDirectory 'signing-password.xml'

if (!(Test-Path -LiteralPath $key) -and !(Test-Path -LiteralPath $keySecret)) {
    $bytes = New-Object byte[] 32
    $rng = [Security.Cryptography.RandomNumberGenerator]::Create()
    try { $rng.GetBytes($bytes) } finally { $rng.Dispose() }
    $secret = [Convert]::ToBase64String($bytes) | ConvertTo-SecureString -AsPlainText -Force
    $secret | Export-Clixml -LiteralPath $keySecret
}
if (!(Test-Path -LiteralPath $keySecret)) { throw "Signing password is missing." }
$env:JAVA_HOME = $Jdk
$secret = Import-Clixml -LiteralPath $keySecret
$secretPointer = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secret)
try {
    $env:VENTUNO_FPV_SIGNING_PASSWORD = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($secretPointer)
    if (!(Test-Path -LiteralPath $key)) {
        Run-Tool "$Jdk/bin/keytool.exe" @('-genkeypair', '-keystore', $key, '-storetype', 'PKCS12',
            '-storepass:env', 'VENTUNO_FPV_SIGNING_PASSWORD', '-alias', 'ventuno-fpv', '-keyalg', 'RSA',
            '-keysize', '3072', '-validity', '10950', '-dname', 'CN=IRCVLab VENTUNO FPV')
    }

    Run-Tool "$BuildTools/aapt2.exe" @('compile', '--dir', "$PSScriptRoot/res", '-o', "$work/res.zip")
    Run-Tool "$BuildTools/aapt2.exe" @('link', '-o', "$work/unsigned.apk", '-I', $AndroidJar,
        '--manifest', "$PSScriptRoot/AndroidManifest.xml", "$work/res.zip")

    $sources = @(Get-ChildItem "$PSScriptRoot/src" -Recurse -File -Filter '*.java' | ForEach-Object FullName)
    Run-Tool "$Jdk/bin/javac.exe" (@('-encoding', 'UTF-8', '-source', '8', '-target', '8',
        '-bootclasspath', "$AndroidJar;$BuildTools/core-lambda-stubs.jar", '-d', $classes) + $sources)
    Run-Tool "$Jdk/bin/jar.exe" @('--create', '--file', "$work/classes.jar", '-C', $classes, '.')
    Run-Tool "$BuildTools/d8.bat" @('--release', '--min-api', '26', '--lib', $AndroidJar,
        '--output', $work, "$work/classes.jar")

    Add-Type -AssemblyName System.IO.Compression.FileSystem
    $zip = [IO.Compression.ZipFile]::Open("$work/unsigned.apk", [IO.Compression.ZipArchiveMode]::Update)
    try {
        [IO.Compression.ZipFileExtensions]::CreateEntryFromFile($zip, "$work/classes.dex", 'classes.dex') | Out-Null
    } finally { $zip.Dispose() }

    $out = [IO.Path]::GetFullPath($ApkPath)
    Run-Tool "$BuildTools/zipalign.exe" @('-f', '4', "$work/unsigned.apk", "$work/aligned.apk")
    Run-Tool "$BuildTools/apksigner.bat" @('sign', '--ks', $key, '--ks-key-alias', 'ventuno-fpv',
        '--ks-pass', 'env:VENTUNO_FPV_SIGNING_PASSWORD', '--v4-signing-enabled', 'false',
        '--out', $out, "$work/aligned.apk")
    Run-Tool "$BuildTools/apksigner.bat" @('verify', '--verbose', '--print-certs', $out)
} finally {
    [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($secretPointer)
    Remove-Item Env:VENTUNO_FPV_SIGNING_PASSWORD -ErrorAction SilentlyContinue
    $verifiedRoot = [IO.Path]::GetFullPath([IO.Path]::GetTempPath()).TrimEnd([char[]]@('\', '/')) + '\'
    $verifiedWork = (Resolve-Path -LiteralPath $work).ProviderPath
    if ($verifiedWork.StartsWith($verifiedRoot, [StringComparison]::OrdinalIgnoreCase) -and
        (Split-Path -Leaf $verifiedWork) -like 'ventuno-fpv-*') {
        Remove-Item -LiteralPath $verifiedWork -Recurse -Force
    }
}
