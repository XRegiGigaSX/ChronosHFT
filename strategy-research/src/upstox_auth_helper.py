import os
import requests
import argparse
from dotenv import load_dotenv

def get_login_url(api_key, redirect_uri):
    url = f"https://api.upstox.com/v2/login/authorization/dialog?response_type=code&client_id={api_key}&redirect_uri={redirect_uri}"
    return url

def exchange_code(api_key, api_secret, redirect_uri, code):
    url = "https://api.upstox.com/v2/login/authorization/token"
    headers = {
        'accept': 'application/json',
        'Content-Type': 'application/x-www-form-urlencoded'
    }
    data = {
        'code': code,
        'client_id': api_key,
        'client_secret': api_secret,
        'redirect_uri': redirect_uri,
        'grant_type': 'authorization_code'
    }
    response = requests.post(url, headers=headers, data=data)
    return response.json()

def main():
    load_dotenv()
    
    api_key = os.getenv("UPSTOX_API_KEY")
    api_secret = os.getenv("UPSTOX_API_SECRET")
    redirect_uri = os.getenv("UPSTOX_REDIRECT_URI", "http://localhost:8000/auth/callback")

    if not api_key or not api_secret:
        print("Error: UPSTOX_API_KEY and UPSTOX_API_SECRET must be set in environment.")
        return

    print("--- Upstox Auth Helper ---")
    login_url = get_login_url(api_key, redirect_uri)
    print(f"\n1. Open this URL in your browser and log in:\n{login_url}")
    
    print("\n2. After login, you will be redirected to your redirect URI.")
    print("   Copy the 'code' parameter from the URL.")
    
    code = input("\n3. Paste the 'code' here: ").strip()
    
    if code:
        print("\nExchanging code for access token...")
        token_data = exchange_code(api_key, api_secret, redirect_uri, code)
        
        if 'access_token' in token_data:
            print("\nSUCCESS!")
            print(f"Access Token: {token_data['access_token']}")
            print("\nAdd this to your .env file as UPSTOX_ACCESS_TOKEN.")
        else:
            print("\nFAILED!")
            print(token_data)

if __name__ == "__main__":
    main()
