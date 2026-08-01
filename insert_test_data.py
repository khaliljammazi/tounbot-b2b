import mysql.connector

conn = mysql.connector.connect(
    host='localhost',
    user='root',
    password='',
    database='tt_chatbot_b2b'
)

cursor = conn.cursor()

# Insérer une conversation de test
cursor.execute('''
    INSERT INTO chat_conversations 
    (user_id, session_id, user_message, bot_response, intent_detected, escalation_needed, response_time_ms)
    VALUES (1, 'test_session', 'Quels sont vos offres internet?', 'Nous avons plusieurs offres internet fibre dont Fast Link et Box 5GTT Pro', 'internet_offers', 0, 850)
''')

conn.commit()
print('Test conversation insérée avec succès')
conn.close()