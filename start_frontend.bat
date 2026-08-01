@echo off
REM Script de démarrage Frontend TounBot B2B - Windows

echo ============================================================
echo DEMARRAGE FRONTEND TOUNBOT B2B
echo ============================================================
echo.

REM Vérifier si node_modules existe
if not exist "frontend\node_modules" (
    echo ❌ Dépendances Node.js non installées
    echo. Exécutez d'abord setup.bat
    pause
    exit /b 1
)

REM Démarrer le frontend
echo 🚀 Démarrage de l'application React...
echo.
echo 📡 Frontend sera disponible sur: http://localhost:3000
echo 📡 API Backend: http://localhost:5000
echo.
echo ⚠️  Appuyez sur Ctrl+C pour arrêter le serveur
echo.
echo ============================================================
echo.

cd frontend
npm.cmd start

pause
