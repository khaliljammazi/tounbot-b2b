#!/usr/bin/env python3
"""
TounBot B2B - Chatbot Tunisie Telecom Entreprise
Point d'entrée principal
"""

import sys
import os

# Ajouter le dossier parent au path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from tounbot.app import run_cli


def main():
    """Point d'entrée principal"""
    run_cli()


if __name__ == "__main__":
    main()