@echo off
chcp 65001 >nul
title LactIA - Inteligencia para Laticinios
cd /d "%~dp0"

set "PY="
for %%V in (314 313 312 315) do if not defined PY if exist "%LOCALAPPDATA%\Programs\Python\Python%%V\python.exe" set "PY=%LOCALAPPDATA%\Programs\Python\Python%%V\python.exe"
if not defined PY (
  py -3 --version >nul 2>nul && set "PY=py -3"
)
if not defined PY (
  echo Nao encontrei o Python instalado. Mande uma foto desta tela para o Claude.
  pause
  exit /b 1
)
echo Usando Python: %PY%

echo ============================================
echo   LactIA - instalando as bibliotecas...
echo ============================================
%PY% -m pip install -r requirements.txt
if errorlevel 1 (
  echo.
  echo ERRO ao instalar. Tire uma foto desta tela e mande para o Claude.
  pause
  exit /b 1
)

echo.
echo ============================================
echo   Rodando os testes...
echo ============================================
%PY% -m pytest -q

echo.
echo ============================================
echo   Abrindo o painel do LactIA no navegador...
echo   (para fechar, feche esta janela)
echo ============================================
start "" cmd /c "timeout /t 8 >nul & start http://localhost:8501"
%PY% -m streamlit run app.py --server.headless true --browser.gatherUsageStats false
pause
