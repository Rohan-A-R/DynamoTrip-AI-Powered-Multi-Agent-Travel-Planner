"""
Authentication module for Google OAuth integration.
"""

import os
import hashlib
import json
from datetime import datetime, timedelta
from typing import Optional, Dict
import requests
from dotenv import load_dotenv

load_dotenv()

# Google OAuth configuration
GOOGLE_CLIENT_ID = os.getenv("GOOGLE_CLIENT_ID")
GOOGLE_CLIENT_SECRET = os.getenv("GOOGLE_CLIENT_SECRET")
JWT_SECRET = os.getenv("JWT_SECRET", "dynamotrip_secret_2024")

# Token storage (in-memory for simplicity, use Redis/DB in production)
active_sessions: Dict[str, Dict] = {}


def create_session_token(user_info: Dict) -> str:
    """Create a simple session token for the user."""
    token_data = f"{user_info['email']}:{datetime.now().isoformat()}:{JWT_SECRET}"
    token = hashlib.sha256(token_data.encode()).hexdigest()[:32]
    
    # Store session
    active_sessions[token] = {
        "user": user_info,
        "created_at": datetime.now().isoformat(),
        "expires_at": (datetime.now() + timedelta(days=7)).isoformat()
    }
    
    return token


def verify_session_token(token: str) -> Optional[Dict]:
    """Verify a session token and return user info."""
    if token not in active_sessions:
        return None
    
    session = active_sessions[token]
    expires_at = datetime.fromisoformat(session["expires_at"])
    
    if datetime.now() > expires_at:
        del active_sessions[token]
        return None
    
    return session["user"]


def exchange_google_code(code: str, redirect_uri: str) -> Optional[Dict]:
    """Exchange Google authorization code for user info."""
    try:
        # Exchange code for tokens
        token_response = requests.post(
            "https://oauth2.googleapis.com/token",
            data={
                "client_id": GOOGLE_CLIENT_ID,
                "client_secret": GOOGLE_CLIENT_SECRET,
                "code": code,
                "grant_type": "authorization_code",
                "redirect_uri": redirect_uri
            }
        )
        
        if token_response.status_code != 200:
            print(f"Token exchange failed: {token_response.text}")
            return None
        
        tokens = token_response.json()
        access_token = tokens.get("access_token")
        
        # Get user info
        user_response = requests.get(
            "https://www.googleapis.com/oauth2/v2/userinfo",
            headers={"Authorization": f"Bearer {access_token}"}
        )
        
        if user_response.status_code != 200:
            print(f"User info fetch failed: {user_response.text}")
            return None
        
        user_info = user_response.json()
        
        return {
            "id": user_info.get("id"),
            "email": user_info.get("email"),
            "name": user_info.get("name"),
            "picture": user_info.get("picture"),
            "verified_email": user_info.get("verified_email", False)
        }
    
    except Exception as e:
        print(f"OAuth error: {e}")
        return None


def get_google_auth_url(redirect_uri: str) -> str:
    """Generate Google OAuth authorization URL."""
    params = {
        "client_id": GOOGLE_CLIENT_ID,
        "redirect_uri": redirect_uri,
        "response_type": "code",
        "scope": "openid email profile",
        "access_type": "offline",
        "prompt": "consent"
    }
    
    query_string = "&".join(f"{k}={v}" for k, v in params.items())
    return f"https://accounts.google.com/o/oauth2/v2/auth?{query_string}"
