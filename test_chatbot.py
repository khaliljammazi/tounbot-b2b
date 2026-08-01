import requests

# Test the chatbot API
url = "http://127.0.0.1:5000/api/chat"
session_id = "test_session_123"

# First login to get session cookie
login_data = {
    "username": "admin",
    "password": "admin123"
}

session = requests.Session()
session.post("http://127.0.0.1:5000/api/auth/login", json=login_data)

# Test chatbot
chat_data = {
    "message": "Bonjour, quels sont vos offres internet?",
    "session_id": session_id
}

response = session.post(url, json=chat_data)

print("Status Code:", response.status_code)
print("Response:", response.json())