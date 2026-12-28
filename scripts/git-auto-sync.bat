@echo off
REM ========================================================
REM Script Batch de Sincronização e Commit Automático (Delbor)
REM ========================================================
powershell -ExecutionPolicy Bypass -File "%~dp0git-auto-sync.ps1" %*
