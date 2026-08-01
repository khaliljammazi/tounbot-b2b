@echo off
REM Script de démarrage TounBot B2B - Windows

echo ============================================================
echo TOUNBOT B2B - SCRIPT DE DEMARRAGE
echo ============================================================
echo.

REM Vérifier Python
python --version >nul 2>&1
if errorlevel 1 (
    echo ❌ Python n'est pas installé ou pas dans le PATH
    pause
    exit /b 1
)

echo ✅ Python est installé
python --version
echo.

REM Vérifier Node.js
node --version >nul 2>&1
if errorlevel 1 (
    echo ❌ Node.js n'est pas installé
    echo. Veuillez installer Node.js depuis https://nodejs.org/
    pause
    exit /b 1
)

echo ✅ Node.js est installé
node --version
echo.

REM Vérifier MySQL
mysql --version >nul 2>&1
if errorlevel 1 (
    echo ⚠️  MySQL n'est pas dans le PATH
    echo. Assurez-vous que MySQL (XAMPP/WAMP) est installé et en cours d'exécution
    pause
) else (
    echo ✅ MySQL est installé
    mysql --version
    echo.
)

REM Créer l'environnement virtuel si nécessaire
if not exist "venv" (
    echo 📦 Création de l'environnement virtuel Python...
    python -m venv venv
    if errorlevel 1 (
        echo ❌ Erreur lors de la création de l'environnement virtuel
        pause
        exit /b 1
    )
    echo ✅ Environnement virtuel créé
    echo.
)

REM Activer l'environnement virtuel
echo 🔧 Activation de l'environnement virtuel...
call venv\Scripts\activate.bat

REM Installer les dépendances Python
echo 📦 Installation des dépendances Python...
cd backend
pip install -r requirements.txt
if errorlevel 1 (
    echo ❌ Erreur lors de l'installation des dépendances Python
    pause
    exit /b 1
)
echo ✅ Dépendances Python installées
cd ..
echo.

REM Installer les dépendances Node.js
echo 📦 Installation des dépendances Node.js...
cd frontend
if not exist "node_modules" (
    call npm.cmd install
    if errorlevel 1 (
        echo ❌ Erreur lors de l'installation des dépendances Node.js
        pause
        exit /b 1
    )
    echo ✅ Dépendances Node.js installées
) else (
    echo ℹ️  Dépendances Node.js déjà installées
)
cd ..
echo.

REM Vérifier le fichier .env
if not exist ".env" (
    echo ⚠️  Fichier .env non trouvé
    echo. Copie de .env.example vers .env...
    copy .env.example .env >nul
    echo ✅ Fichier .env créé
    echo.
    echo ⚠️  EDITEZ LE FICHIER .ENV POUR AJOUTER VOS CLES API!
    echo.
) else (
    echo ✅ Fichier .env trouvé
    echo.
)

REM Initialiser la base de données
echo 🗄️  Initialisation de la base de données...
python init_db.py
echo.

echo ============================================================
echo ✅ INITIALISATION TERMINEE
echo ============================================================
echo.
echo 📝 Prochaines étapes:
echo    1. Configurez vos clés API dans le fichier .env
echo    2. Assurez-vous que MySQL est en cours d'exécution
echo    3. Exécutez start_backend.bat pour démarrer le backend
echo    4. Exécutez start_frontend.bat pour démarrer le frontend
echo.
echo 🔐 Comptes par défaut:
echo    Admin: admin / admin123
echo    User:  user  / user123
echo    ⚠️  CHANGEZ CES MOTS DE PASSE EN PRODUCTION!
echo.
echo ============================================================
pause
