@echo off
rem Stops ONLY the dictate pythonw (not the brain daemon) by matching command line.
powershell -NoProfile -Command "Get-CimInstance Win32_Process -Filter \"name='pythonw.exe'\" | Where-Object { $_.CommandLine -like '*dictate.py*' } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force }"
echo dictate stopped
