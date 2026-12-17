@echo off
rem Arrastrar el ISO original sobre este archivo
python "%~dp0apply_patch.py" %*
pause
