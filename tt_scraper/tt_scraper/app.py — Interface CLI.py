"""
Interface CLI pour TounBot B2B
"""

import sys
import os

# Ajouter le dossier courant au path pour importer le package tounbot
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from tounbot.chatbot import TounBotB2B  # ← IMPORT ABSOLU


def run_cli():
    """Lance l'interface en ligne de commande"""
    print("=" * 60)
    print("🤖 TounBot B2B - Assistant virtuel Tunisie Telecom")
    print("=" * 60)
    print("\nأهلا وسهلا ! Je comprends le tunisien, le français et l'arabe.")
    print("Tapez 'quit' ou 'exit' pour quitter.\n")

    bot = TounBotB2B(use_rag=False)  # ← False = sans OpenAI

    while True:
        try:
            user_input = input("👤 Vous > ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\n👋 Au revoir !")
            break

        if user_input.lower() in ['quit', 'exit', 'quitter', 'خروج']:
            print("👋 Au revoir !")
            break

        if not user_input:
            continue

        result = bot.process_message(user_input)

        print(f"\n🤖 TounBot > {result['response']}\n")

        if result['suggested_actions']:
            print("💡 Actions suggérées :")
            for action in result['suggested_actions']:
                print(f"   • {action['label']}")
            print()

        if result['escalation_needed']:
            print("⚠️  Un agent humain est recommandé.")
            print(f"   📞 Appelez le 1298\n")


if __name__ == "__main__":
    run_cli()