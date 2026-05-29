import os
from config import BOT_TOKEN, OWNER_ID
import urllib.request
import json

def test_send():
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    payload = json.dumps({
        "chat_id": OWNER_ID,
        "text": "System testing direct message delivery"
    }).encode('utf-8')
    req = urllib.request.Request(url, data=payload, headers={'Content-Type': 'application/json'})
    try:
        with urllib.request.urlopen(req) as response:
            print("STATUS:", response.status)
            print("RESPONSE:", response.read().decode('utf-8'))
    except Exception as e:
        print("ERROR:", e)

if __name__ == "__main__":
    test_send()
