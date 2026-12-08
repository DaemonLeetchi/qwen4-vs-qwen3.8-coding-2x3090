# Applique une limite de puissance aux 2 RTX 3090 (droits administrateur nécessaires).
# Usage : clic droit > Exécuter avec PowerShell, ou depuis n'importe quelle console :
#   powershell -ExecutionPolicy Bypass -File bench\power\set-power-limit.ps1 300
# Plage acceptée par les cartes : 100 à 400 W ; valeur d'usine : 350 W.
# La limite n'est PAS conservée au redémarrage de Windows (une tâche planifiée viendra plus tard).
param([Parameter(Mandatory = $true)][ValidateRange(200, 400)][int]$Watts)

$admin = ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole(
    [Security.Principal.WindowsBuiltInRole]::Administrator)
if (-not $admin) {
    # Relance la même commande en administrateur (fenêtre UAC à accepter)
    Start-Process powershell.exe -Verb RunAs -ArgumentList "-NoProfile -ExecutionPolicy Bypass -File `"$PSCommandPath`" $Watts"
    exit
}

nvidia-smi -i 0 -pl $Watts
nvidia-smi -i 1 -pl $Watts
nvidia-smi --query-gpu=index,name,power.limit,power.default_limit --format=csv
Write-Host "`nLimite appliquée : $Watts W. Cette fenêtre se ferme dans 10 s."
Start-Sleep 10
