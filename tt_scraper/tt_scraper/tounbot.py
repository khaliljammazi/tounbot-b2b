import tounbot  # ← Importe le fichier tounbot.py

# Utiliser le chatbot
bot = tounbot.TounBotB2B(use_rag=False)
result = bot.process_message("سلام، عندي panne")
print(result['response'])