# 마라톤 수집 감시 (Windows): WSL의 watchdog.sh를 부르고, 문제가 있으면 Windows 알림을 띄웁니다.
#   한 번 확인:      powershell -ExecutionPolicy Bypass -File watchdog.ps1
#   매일 자동 확인:  powershell -ExecutionPolicy Bypass -File watchdog.ps1 -Install    (해제: -Uninstall)
# Airflow도 WSL도 꺼질 수 있어서 둘 다의 바깥인 Windows 작업 스케줄러에서 돕니다.
param(
    [switch]$Install,
    [switch]$Uninstall,
    [string]$At = '09:30',   # DAG는 06:00에 시작해 10분쯤 걸립니다
    [string]$Distro = 'Ubuntu-22.04',
    [int]$TimeoutSec = 180
)
$ErrorActionPreference = 'Stop'
$TaskName = 'marathon-watchdog'
$LogFile = Join-Path $env:LOCALAPPDATA 'marathon\watchdog.log'

if ($Uninstall) {
    Unregister-ScheduledTask -TaskName $TaskName -Confirm:$false
    "해제했습니다: $TaskName"
    exit 0
}
if ($Install) {
    $action = New-ScheduledTaskAction -Execute 'powershell.exe' `
        -Argument "-NoProfile -WindowStyle Hidden -ExecutionPolicy Bypass -File `"$PSCommandPath`" -Distro $Distro"
    # StartWhenAvailable: 그 시각에 PC가 꺼져 있었으면 켜진 뒤에 돕니다
    $settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries
    Register-ScheduledTask -TaskName $TaskName -Action $action -Settings $settings -Force `
        -Trigger (New-ScheduledTaskTrigger -Daily -At $At) -Description '마라톤 수집이 멈추면 알림' | Out-Null
    "등록했습니다: $TaskName (매일 $At)"
    exit 0
}

function Show-Toast([string]$Title, [string]$Body) {
    $null = [Windows.UI.Notifications.ToastNotificationManager, Windows.UI.Notifications, ContentType = WindowsRuntime]
    $null = [Windows.Data.Xml.Dom.XmlDocument, Windows.Data.Xml.Dom.XmlDocument, ContentType = WindowsRuntime]
    $xml = New-Object Windows.Data.Xml.Dom.XmlDocument
    $t = [Security.SecurityElement]::Escape($Title)
    $b = [Security.SecurityElement]::Escape($Body)
    $xml.LoadXml("<toast scenario=`"reminder`"><visual><binding template=`"ToastGeneric`"><text>$t</text><text>$b</text></binding></visual><actions><action content=`"확인`" arguments=`"ok`"/></actions></toast>")
    $app = '{1AC14E77-02E7-4E5D-B744-2EB1AE5198B7}\WindowsPowerShell\v1.0\powershell.exe'
    [Windows.UI.Notifications.ToastNotificationManager]::CreateToastNotifier($app).Show(
        (New-Object Windows.UI.Notifications.ToastNotification $xml))
}

# 확인을 못 한 것도 문제로 봅니다 (WSL이 안 뜨거나 멈춘 경우)
$code = 1
try {
    $full = Join-Path $PSScriptRoot 'watchdog.sh'
    $wslPath = '/mnt/' + $full.Substring(0, 1).ToLower() + $full.Substring(2).Replace('\', '/')
    $psi = New-Object Diagnostics.ProcessStartInfo 'wsl.exe', "-d $Distro -- bash `"$wslPath`""
    $psi.UseShellExecute = $false
    $psi.CreateNoWindow = $true
    $psi.RedirectStandardOutput = $true
    $psi.RedirectStandardError = $true
    $psi.StandardOutputEncoding = [Text.Encoding]::UTF8
    $psi.StandardErrorEncoding = [Text.Encoding]::UTF8
    $psi.EnvironmentVariables['WSL_UTF8'] = '1'   # wsl.exe 자체 오류는 기본이 UTF-16이라 글자가 깨집니다
    $p = [Diagnostics.Process]::Start($psi)
    $stdout = $p.StandardOutput.ReadToEndAsync()
    $stderr = $p.StandardError.ReadToEndAsync()
    if ($p.WaitForExit($TimeoutSec * 1000)) {
        $code = $p.ExitCode
        $msg = $stdout.Result.Trim()
        if (-not $msg) { $msg = "감시 스크립트 실패 (종료 코드 $code): " + $stderr.Result.Trim() }
    } else {
        $p.Kill()
        $msg = "감시 스크립트가 ${TimeoutSec}초 안에 끝나지 않음"
    }
} catch {
    $msg = "감시 실행 실패: $($_.Exception.Message)"
}

# 알림 XML에 넣을 수 없는 제어 문자를 지웁니다
$msg = $msg -replace '[\x00-\x08\x0B\x0C\x0E-\x1F]', ''
New-Item -ItemType Directory -Force (Split-Path $LogFile) | Out-Null
"$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss') [$code] $($msg -replace '\r?\n', ' | ')" | Out-File $LogFile -Append -Encoding utf8
$msg
if ($code -ne 0) { Show-Toast '마라톤 수집 이상' $msg }
exit $code
