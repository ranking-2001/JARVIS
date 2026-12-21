@echo off
setlocal
cd /d "%~dp0"
powershell.exe -NoProfile -Command "$ErrorActionPreference='Stop'; $mac=(Get-NetAdapter -Name 'Wi-Fi').MacAddress; Write-Host 'MAC Wi-Fi del Acer' $mac; Get-NetIPAddress -InterfaceAlias 'Wi-Fi' -AddressFamily IPv4 | Select-Object IPAddress | Out-Host; Write-Host 'Para despertar en casa solo necesitas la MAC.'; $ip=Read-Host 'Para el agente indica la IPv4 privada o VPN (Intro para salir)'; if (!$ip) {exit}; $ip=([ipaddress]::Parse($ip)).ToString(); if (Get-Command py.exe -ErrorAction SilentlyContinue) {py.exe -3 jarvis_power.py --bind $ip --mac $mac} else {python.exe jarvis_power.py --bind $ip --mac $mac}"
pause
