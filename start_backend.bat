@echo off
REM Script de démarrage Backend TounBot B2B - Windows

echo ============================================================
echo DEMARRAGE BACKEND TOUNBOT B2B
echo ============================================================
echo.

REM Activer l'environnement virtuel
if not exist "venv" (
    echo ❌ Environnement virtuel non trouvé
    echo. Exécutez d'abord setup.bat
    pause
    exit /b 1
)

call venv\Scripts\activate.bat

REM Vérifier si le fichier .env existe
if not exist ".env" (
    echo ❌ Fichier .env non trouvé
    echo. Créez un fichier .env à partir de .env.example
    pause
    exit /b 1
)

REM Démarrer le backend
echo 🚀 Démarrage du serveur Flask...
echo.
echo 📡 Backend sera disponible sur: http://localhost:5000
echo 📡 API Health Check: http://localhost:5000/api/health
echo.
echo ⚠️  Appuyez sur Ctrl+C pour arrêter le serveur
echo.
echo ============================================================
echo.

python -m backend.main

pause
