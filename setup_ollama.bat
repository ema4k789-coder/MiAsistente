@echo off
chcp 65001 >nul
title Setup Ollama - Modelos mi-ia-modular-v2

echo ========================================
echo  SETUP OLLAMA - Modelos especializados
echo  mi-ia-modular-v2
echo ========================================
echo.

:: Verificar si ollama esta instalado
where ollama >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Ollama no esta instalado o no esta en el PATH.
    echo   Instalalo desde: https://ollama.com/
    echo.
    pause
    exit /b 1
)

echo [OK] Ollama detectado.
echo.

:: Funcion para crear modelo desde Modelfile
:crear_modelo
set "modelo=%~1"
set "modelfile=%~2"

echo [INFO] Creando modelo: %modelo%
echo   Usando: %modelfile%

ollama rm %modelo% >nul 2>&1

ollama create %modelo% -f "%modelfile%"
if errorlevel 1 (
    echo [ERROR] Fallo al crear %modelo%
) else (
    echo [OK] Modelo %modelo% creado correctamente.
)
echo.
goto :eof

:: Descargar modelos base si no existen
echo [INFO] Verificando modelos base...
ollama list | findstr /i "qwen2.5-coder" >nul 2>&1
if errorlevel 1 (
    echo [INFO] Descargando qwen2.5-coder:7b (puede tardar varios minutos...)
    ollama pull qwen2.5-coder:7b
    if errorlevel 1 (
        echo [ADVERTENCIA] No se pudo descargar qwen2.5-coder:7b. Intentando qwen2.5-coder:3b...
        ollama pull qwen2.5-coder:3b
    )
) else (
    echo [OK] qwen2.5-coder ya disponible.
)

ollama list | findstr /i "gemma3" >nul 2>&1
if errorlevel 1 (
    echo [INFO] Descargando gemma3:4b (puede tardar varios minutos...)
    ollama pull gemma3:4b
) else (
    echo [OK] gemma3 ya disponible.
)

echo.
echo [INFO] Creando modelos especializados...
echo.

rem 3B por defecto: esta PC no tiene GPU y el 7B consume demasiada RAM
call :crear_modelo "mi-programador" "Modelfile-prog-3b"
call :crear_modelo "mi-poliglota" "Modelfile-idiomas"
call :crear_modelo "mi-electronica" "Modelfile-elec"
call :crear_modelo "mi-musica" "Modelfile-mus"
call :crear_modelo "mi-asistente" "Modelfile"

echo.
echo ========================================
echo  SETUP COMPLETADO
echo ========================================
echo.
echo Modelos disponibles:
ollama list
echo.
echo Inicia la aplicacion: MiAsistente.exe (o python app.py)
echo.
pause