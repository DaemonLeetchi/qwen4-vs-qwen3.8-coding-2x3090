# Applique la limite de puissance aux 2 RTX 3090. Lancé au démarrage de Windows par la tâche
# planifiée "IA-Locale - Limite GPU" (compte SYSTEM), installée par install-power-limit-task.ps1.
# Réessaie pendant 2 min si le pilote NVIDIA n'est pas encore prêt. Journal : apply-power-limit.log
param([int]$Watts = 300)

$log = Join-Path $PSScriptRoot "apply-power-limit.log"
function Write-Log($msg) { "$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')  $msg" | Out-File $log -Append -Encoding utf8 }
$smi = "$env:SystemRoot\System32\nvidia-smi.exe"

for ($i = 1; $i -le 12; $i++) {
    & $smi -pl $Watts | Out-Null
    $limits = & $smi --query-gpu=power.limit --format=csv,noheader,nounits 2>$null
    $ok = $LASTEXITCODE -eq 0 -and $limits -and -not ($limits | Where-Object { [math]::Abs([double]$_ - $Watts) -gt 1 })
    if ($ok) { Write-Log "OK : limite $Watts W appliquée (essai $i) -> $($limits -join ' / ') W"; exit 0 }
    Start-Sleep 10
}
Write-Log "ÉCHEC : limite $Watts W non appliquée après 12 essais (lu : $($limits -join ' / '))"
exit 1
