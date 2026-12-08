# Mesure de puissance de Qwen4 (compose\qwen4-w4a16.yml doit tourner) à la limite donnée.
# Usage : powershell -File bench\power\run-qwen4-power.ps1 350
param([Parameter(Mandatory = $true)][int]$Watts)
$Host.UI.RawUI.WindowTitle = "Banc puissance Qwen4 $Watts W"
$projet = Resolve-Path (Join-Path $PSScriptRoot "..\..")
Set-Location $projet
$env:PYTHONUTF8 = "1"
& "$projet\.venv\Scripts\python.exe" -u bench\power\power_test.py --watts $Watts --model qwen4-35b-a3b --prefix qwen4-w4a16 2>&1 |
    Tee-Object -FilePath "bench\power\run-qwen4-pl$Watts.log"
"FIN BANC PUISSANCE $Watts W $(Get-Date -Format 'HH:mm:ss')" | Tee-Object -FilePath "bench\power\run-qwen4-pl$Watts.log" -Append
