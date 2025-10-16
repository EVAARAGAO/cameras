@echo off
echo Iniciando servidor de cameras RTSP...
cd /d "%~dp0"

REM Verifica se o ambiente virtual existe
if not exist ".venv" (
    echo Criando ambiente virtual...
    python -m venv .venv
)

REM Ativa o ambiente virtual
call .venv\Scripts\activate.bat

REM Instala dependencias
echo Instalando dependencias...
pip install -r requirements.txt

REM Inicia o servidor
echo Iniciando servidor...
python server.py

pause