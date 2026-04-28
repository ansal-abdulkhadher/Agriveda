import requests
import json

# Your API Key
API_KEY = "AIzaSyACZCXRbP5EtWuhIgn4V9czpS6oSL58yPs"

print("📡 Connecting to Google Gemini...")

# We use the list_models endpoint first to see what is allowed
url = f"https://generativelanguage.googleapis.com/v1beta/models?key={API_KEY}"

try:
    response = requests.get(url, timeout=10)
    
    if response.status_code == 200:
        data = response.json()
        print("\n✅ SUCCESS! Your API Key works.")
        print("Available Models:")
        for m in data.get('models', []):
            if 'vision' in m['name'] or 'flash' in m['name']:
                print(f" - {m['name']}")
    else:
        print(f"\n❌ FAILED. Status: {response.status_code}")
        print("Reason:", response.text)

except Exception as e:
    print(f"\n❌ CONNECTION ERROR: {e}")