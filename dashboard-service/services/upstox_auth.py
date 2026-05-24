import os
import upstox_client
from upstox_client.rest import ApiException
import requests
import logging

logger = logging.getLogger("UpstoxAuth")

class UpstoxAuthService:
    def __init__(self):
        self.reload_config()

    def reload_config(self):
        self.api_key = os.getenv("UPSTOX_API_KEY")
        self.api_secret = os.getenv("UPSTOX_API_SECRET")
        self.redirect_uri = os.getenv("UPSTOX_REDIRECT_URI", "http://localhost:8000/auth/callback")
        
        logger.info(f"UpstoxAuthService initialized with:")
        logger.info(f"  API_KEY: {self.api_key[:4]}...{self.api_key[-4:] if self.api_key else 'None'}")
        logger.info(f"  REDIRECT_URI: {self.redirect_uri}")

    def get_login_url(self):
        if not self.api_key:
            logger.error("UPSTOX_API_KEY is not set.")
            return None
            
        url = f"https://api.upstox.com/v2/login/authorization/dialog?response_type=code&client_id={self.api_key}&redirect_uri={self.redirect_uri}"
        return url

    def exchange_code(self, code: str):
        url = "https://api.upstox.com/v2/login/authorization/token"
        
        headers = {
            'accept': 'application/json',
            'Content-Type': 'application/x-www-form-urlencoded'
        }
        
        data = {
            'code': code,
            'client_id': self.api_key,
            'client_secret': self.api_secret,
            'redirect_uri': self.redirect_uri,
            'grant_type': 'authorization_code'
        }

        try:
            response = requests.post(url, headers=headers, data=data)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.HTTPError as err:
            logger.error(f"Error exchanging code: {err.response.text}")
            return None
        except Exception as e:
            logger.error(f"Error exchanging code: {e}")
            return None
