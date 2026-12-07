@echo off
REM Abre o painel de transcricao no navegador.
cd /d "%~dp0"
python -c "import streamlit, assemblyai, dotenv" 2>nul || (
    echo Instalando dependencias pela primeira vez...
    python -m pip install -r requirements.txt
)
python -m streamlit run dashboard.py
pause
