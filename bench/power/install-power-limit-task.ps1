# Installe (ou remplace) la tâche planifiée qui applique la limite GPU à chaque démarrage de Windows.
# Usage : powershell -ExecutionPolicy Bypass -File bench\power\install-power-limit-task.ps1 300
# Désinstaller (console admin) : Unregister-ScheduledTask -TaskName "IA-Locale - Limite GPU" -Confirm:$false
param([ValidateRange(200, 400)][int]$Watts = 300)

$admin = ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole(
    [Security.Principal.WindowsBuiltInRole]::Administrator)
if (-not $admin) {
    Start-Process powershell.exe -Verb RunAs -ArgumentList "-NoProfile -ExecutionPolicy Bypass -File `"$PSCommandPath`" $Watts"
    exit
}

$name = "IA-Locale - Limite GPU"
$script = Join-Path $PSScriptRoot "apply-power-limit.ps1"
$action = New-ScheduledTaskAction -Execute "powershell.exe" `
    -Argument "-NoProfile -NonInteractive -ExecutionPolicy Bypass -WindowStyle Hidden -File `"$script`" -Watts $Watts"
$trigger = New-ScheduledTaskTrigger -AtStartup
$trigger.Delay = "PT20S"
$principal = New-ScheduledTaskPrincipal -UserId "SYSTEM" -LogonType ServiceAccount -RunLevel Highest
$settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries `
    -ExecutionTimeLimit (New-TimeSpan -Minutes 5) -StartWhenAvailable
Register-ScheduledTask -TaskName $name -Action $action -Trigger $trigger -Principal $principal `
    -Settings $settings -Description "Limite de puissance des 2 RTX 3090 à $Watts W (projet IA locale)" -Force | Out-Null

Write-Host "Tâche '$name' installée ($Watts W au démarrage). Test immédiat..."
Start-ScheduledTask -TaskName $name
Start-Sleep 8
Get-Content (Join-Path $PSScriptRoot "apply-power-limit.log") -Tail 1
Write-Host "`nCette fenêtre se ferme dans 10 s."
Start-Sleep 10
