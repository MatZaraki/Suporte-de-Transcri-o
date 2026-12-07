@echo off
chcp 65001 >nul
title Painel de Transcricao
cd /d "%~dp0"

REM 1. Usa o ambiente do projeto (.venv). Se ainda nao existir, cria.
if exist ".venv\Scripts\python.exe" goto instalar

echo Preparando o ambiente pela primeira vez (so acontece uma vez)...
py -3 --version >nul 2>&1 && (py -3 -m venv .venv) && goto instalar
python --version >nul 2>&1 && (python -m venv .venv) && goto instalar

echo.
echo [ERRO] Python nao encontrado neste computador.
echo Instale pelo site python.org e marque a opcao "Add python.exe to PATH".
echo.
pause
exit /b 1

:instalar
REM 2. Instala as dependencias se faltar alguma
".venv\Scripts\python.exe" -c "import streamlit, assemblyai, dotenv, requests" >nul 2>&1 && goto abrir
echo Instalando as dependencias (pode levar alguns minutos)...
".venv\Scripts\python.exe" -m pip install --upgrade pip >nul
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 (
    echo.
    echo [ERRO] Nao foi possivel instalar as dependencias. Veja a mensagem acima.
    pause
    exit /b 1
)

:abrir
REM 3. Abre o painel e o navegador
echo.
echo Abrindo o painel em http://localhost:8501
echo Para fechar o painel, feche esta janela.
echo.
start "" cmd /c "timeout /t 5 >nul & start http://localhost:8501"
".venv\Scripts\python.exe" -m streamlit run dashboard.py --server.headless true --browser.gatherUsageStats false
echo.
echo O painel foi encerrado.
pause
