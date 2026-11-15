@echo off
title Minecraft Py
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
    echo Ambiente Python nao encontrado. Criando agora...
    where uv >nul 2>nul
    if errorlevel 1 (
        echo.
        echo Nao encontrei o Python nem o uv.
        echo Instale o Python 3.12 em https://www.python.org/downloads/
        echo marcando "Add python.exe to PATH" e rode de novo.
        pause
        exit /b 1
    )
    uv venv .venv --python 3.12
    uv pip install --python ".venv\Scripts\python.exe" ursina
)

".venv\Scripts\python.exe" main.py
if errorlevel 1 (
    echo.
    echo O jogo fechou com um erro. Copie a mensagem acima.
    pause
)
