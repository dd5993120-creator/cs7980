# Keeps this PC out of sleep while a Colab queue pipeline runs (tools/s5_pipeline.sh or tools/s5_l4_attach.sh),
# and lets it sleep again once none has run for five minutes. The user chose this on 2026-11-29 ("keep it awake
# while queueing and running"). It changes no power setting, and the screen still turns off.
# It holds the PC awake only on AC power and lets Windows sleep as usual on battery: on 2026-11-30 the PC ran on
# battery from 10:37, was held awake, and drained until it slept at 16:03. (On battery, Windows' standby battery
# budget stops background work anyway.)
# Run: powershell.exe -NoProfile -ExecutionPolicy Bypass -File tools/keep_awake.ps1
Add-Type -AssemblyName System.Windows.Forms
Add-Type -Namespace KeepAwake -Name Native -MemberDefinition @'
[DllImport("kernel32.dll")]
public static extern uint SetThreadExecutionState(uint esFlags);
'@
$on = [uint32]2147483649   # ES_CONTINUOUS | ES_SYSTEM_REQUIRED
$off = [uint32]2147483648  # ES_CONTINUOUS alone: clears the request

function Write-Line([string]$text) { Write-Output "$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss') $text" }

function Test-Queue {
    $p = Get-CimInstance Win32_Process -Filter "Name='bash.exe'" |
        Where-Object { $_.CommandLine -match 's5_pipeline\.sh|s5_l4_attach\.sh' }
    return [bool]$p
}

# Anything but a clear "on battery" counts as AC, as before.
function Test-AC {
    return [System.Windows.Forms.SystemInformation]::PowerStatus.PowerLineStatus -ne [System.Windows.Forms.PowerLineStatus]::Offline
}

$held = $null
function Update-Hold {
    $ac = Test-AC
    if ($ac) { $r = [KeepAwake.Native]::SetThreadExecutionState($on) } else { $r = [KeepAwake.Native]::SetThreadExecutionState($off) }
    if ($r -eq 0) { Write-Line "SetThreadExecutionState failed"; exit 1 }
    if ($ac -ne $script:held) {
        if ($ac) { Write-Line "keep-awake on: on AC (system required; the screen may still turn off)" }
        else { Write-Line "keep-awake paused: on battery, the PC may sleep as usual" }
        $script:held = $ac
    }
}

Update-Hold
$missing = 0
try {
    while ($missing -lt 5) {
        Start-Sleep -Seconds 60
        if (Test-Queue) { $missing = 0 } else { $missing++ }
        Update-Hold
    }
} finally {
    [void][KeepAwake.Native]::SetThreadExecutionState($off)
    Write-Line "keep-awake off: no queue pipeline for five minutes"
}
