# Windows PowerShell 5.1 or PowerShell 7, current user, no administrator required.
param([string]$Board = 'ventunoq.local', [string]$UserName = 'arduino', [switch]$CheckOnly)
$ErrorActionPreference = 'Stop'
if($Board -notmatch '^[a-zA-Z0-9][a-zA-Z0-9.-]*$' -or $UserName -notmatch '^[a-z_][a-z0-9_-]*$'){throw "Invalid host or account"}
$ssh="$env:WINDIR\System32\OpenSSH\ssh.exe"
$base=Join-Path $HOME '.ssh'
$key=Join-Path $base 'id_ed25519_ventunoq'
$config=Join-Path $base 'config'
function Test-VentunoLogin {
    & $ssh -T -o BatchMode=yes -o StrictHostKeyChecking=yes -o ConnectTimeout=5 ventunoq 'test -x /usr/bin/grdctl && test -d ~/ArduinoApps/ventuno-q-rc-car'
    return ($LASTEXITCODE -eq 0)
}
if($CheckOnly){
    if(!(Test-VentunoLogin)){throw '기존 SSH 연결을 확인하세요.'}
    Write-Output '벤투노 SSH 연결 정상'
    return
}
if(!(Test-VentunoLogin)){
    if((Test-Path -LiteralPath $config) -and (Select-String -LiteralPath $config -Pattern '^\s*Host\s+.*\bventunoq\b' -Quiet)){
        throw '기존 ventunoq 설정을 유지했습니다. 보드 전원과 키를 확인하세요.'
    }
    [void][IO.Directory]::CreateDirectory($base)
    if(!(Test-Path -LiteralPath $key)){
        $start=New-Object Diagnostics.ProcessStartInfo
        $start.FileName=Join-Path (Split-Path $ssh) 'ssh-keygen.exe'
        $start.Arguments='-q -t ed25519 -N "" -C ventuno-pc -f "'+$key+'"'
        $start.UseShellExecute=$false
        $start.CreateNoWindow=$true
        $p=[Diagnostics.Process]::Start($start)
        $p.WaitForExit()
        if($p.ExitCode){throw 'SSH 키를 만들 수 없습니다.'}
    }
    $pub=(Get-Content -LiteralPath "$key.pub" -Raw).Trim()
    if($pub -notmatch '^ssh-ed25519 [A-Za-z0-9+/=]+( .*)?$'){throw '공개 키 형식을 확인하세요.'}
    Write-Host '보드의 SSH 호스트 키 지문을 확인하고 최초 한 번만 로그인하세요.'
    $blob=$pub.Split(' ')[1]
    $remote="set -eu; umask 077; mkdir -p ~/.ssh; touch ~/.ssh/authorized_keys; grep -Fq -- '$blob' ~/.ssh/authorized_keys || { echo; echo 'ssh-ed25519 $blob ventuno-pc'; } >> ~/.ssh/authorized_keys"
    & $ssh -T -o StrictHostKeyChecking=ask -o ConnectTimeout=8 "$UserName@$Board" $remote
    if($LASTEXITCODE){throw '최초 키 등록 실패'}
    $entry=@"
Host ventunoq
    HostName $Board
    User $UserName
    IdentityFile ~/.ssh/id_ed25519_ventunoq
    IdentitiesOnly yes
    StrictHostKeyChecking yes
    BatchMode yes
    ConnectTimeout 6
    ServerAliveInterval 10
    ServerAliveCountMax 3
Host *

"@
    $old=''
    if(Test-Path -LiteralPath $config){
        Copy-Item -LiteralPath $config -Destination ($config+'.before-vq-'+[Guid]::NewGuid().ToString('N'))
        $old=[IO.File]::ReadAllText($config)
    }
    [IO.File]::WriteAllText($config,$entry+[Environment]::NewLine+$old,[Text.UTF8Encoding]::new($false))
    if(!(Test-VentunoLogin)){throw '보드의 차량 설치와 SSH 설정을 확인하세요.'}
}
$dir=Join-Path $env:LOCALAPPDATA 'IRCVLab\VentunoMirror\1.0.5'
if(!(Test-Path "$dir\VentunoMirror.exe") -or !(Test-Path "$dir\VentunoReconnect.exe")){
    & "$PSScriptRoot\build.ps1" -Destination $dir
}
$shortcut=(New-Object -ComObject WScript.Shell).CreateShortcut((Join-Path ([Environment]::GetFolderPath('Desktop')) '벤투노 미러링.lnk'))
$shortcut.TargetPath="$dir\VentunoMirror.exe"
$shortcut.WorkingDirectory=$dir
$shortcut.IconLocation="$env:WINDIR\System32\mstsc.exe,0"
$shortcut.Save()
$name='VentunoQ-SSH-Reconnect'
$existing=Get-ScheduledTask -TaskName $name -ErrorAction SilentlyContinue
if(!$existing){
    $action=New-ScheduledTaskAction -Execute "$dir\VentunoReconnect.exe" -WorkingDirectory $dir
    $user=[Security.Principal.WindowsIdentity]::GetCurrent().Name
    $settings=New-ScheduledTaskSettingsSet -ExecutionTimeLimit ([TimeSpan]::Zero) -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable -RestartCount 5 -RestartInterval (New-TimeSpan -Minutes 1)
    Register-ScheduledTask -TaskName $name -Action $action -Trigger (New-ScheduledTaskTrigger -AtLogOn -User $user) -Settings $settings -Principal (New-ScheduledTaskPrincipal -UserId $user -LogonType Interactive -RunLevel Limited) | Out-Null
    Start-ScheduledTask -TaskName $name
} elseif($existing.Actions.Execute -ne "$dir\VentunoReconnect.exe"){
    if($existing.Actions.Execute -notlike "$env:LOCALAPPDATA\IRCVLab\Ventuno*\VentunoReconnect.exe"){
        throw '기존 예약 작업의 실행 경로가 달라서 유지했습니다.'
    }
    $action=New-ScheduledTaskAction -Execute "$dir\VentunoReconnect.exe" -WorkingDirectory $dir
    $oldExe=$existing.Actions.Execute
    Stop-ScheduledTask -TaskName $name
    for($i=0;$i -lt 40;$i++){
        if(!(Get-Process -Name VentunoReconnect -ErrorAction SilentlyContinue | Where-Object Path -eq $oldExe)){ break }
        Start-Sleep -Milliseconds 200
    }
    try {
        Set-ScheduledTask -TaskName $name -Action $action | Out-Null
        Start-Sleep -Milliseconds 1200
        Start-ScheduledTask -TaskName $name
        Start-Sleep -Seconds 2
        if(!(Get-Process -Name VentunoReconnect -ErrorAction SilentlyContinue | Where-Object Path -eq $action.Execute)){
            throw '새 수집기를 시작하지 못했습니다.'
        }
    } catch {
        Stop-ScheduledTask -TaskName $name -ErrorAction SilentlyContinue
        Set-ScheduledTask -TaskName $name -Action $existing.Actions | Out-Null
        Start-ScheduledTask -TaskName $name
        throw
    }
} elseif($existing.State -ne 'Running') {
    Start-ScheduledTask -TaskName $name
}
Write-Output '바탕화면에서 벤투노 미러링을 실행하세요.'
