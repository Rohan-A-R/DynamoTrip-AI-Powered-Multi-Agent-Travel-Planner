"""
AmadeusAgent: Searches flights and hotels using Amadeus API.

Provides real flight and hotel pricing for travel planning.
"""

import requests
import os
from typing import Dict, Any, List
from datetime import datetime, timedelta


class AmadeusAgent:
    """
    Agent that searches for flights and hotels using Amadeus API.
    """
    
    def __init__(self, api_key: str = None, api_secret: str = None):
        self.api_key = api_key or os.getenv("AMADEUS_API_KEY")
        self.api_secret = api_secret or os.getenv("AMADEUS_API_SECRET")
        self.base_url = "https://test.api.amadeus.com"
        self.access_token = None
    
    def _get_access_token(self) -> str:
        """Get OAuth2 access token from Amadeus."""
        if self.access_token:
            return self.access_token
        
        try:
            url = f"{self.base_url}/v1/security/oauth2/token"
            data = {
                "grant_type": "client_credentials",
                "client_id": self.api_key,
                "client_secret": self.api_secret
            }
            
            response = requests.post(url, data=data, timeout=10)
            result = response.json()
            
            self.access_token = result.get("access_token")
            return self.access_token
        
        except Exception as e:
            print(f"❌ Amadeus auth error: {e}")
            return None
    
    def run(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """
        Search for flights and hotels for the trip.
        """
        if not self.api_key or not self.api_secret:
            return {"error": "Amadeus API credentials not configured"}
        
        destination = state.get("selected_destination") or state.get("destination")
        prefs = state.get("user_preferences", {})
        duration = prefs.get("duration", 7)
        
        # Get destination city code
        destinations = state.get("destinations", [])
        city_code = "PAR"  # Default
        for dest in destinations:
            if dest.get("destination") == destination:
                city_code = dest.get("city_code", "PAR")
                break
        
        # Calculate dates (starting next month)
        start_date = (datetime.now() + timedelta(days=30)).strftime("%Y-%m-%d")
        end_date = (datetime.now() + timedelta(days=30 + duration)).strftime("%Y-%m-%d")
        
        flights = self.search_flights("NYC", city_code, start_date)
        hotels = self.search_hotels(city_code, start_date, end_date)
        
        return {
            "flights": flights,
            "hotels": hotels,
            "destination": destination,
            "city_code": city_code,
            "agent": "amadeus"
        }
    
    def search_flights(self, origin: str, destination: str, date: str) -> List[Dict]:
        """Search for flight offers."""
        try:
            token = self._get_access_token()
            if not token:
                return []
            
            url = f"{self.base_url}/v2/shopping/flight-offers"
            headers = {"Authorization": f"Bearer {token}"}
            params = {
                "originLocationCode": origin,
                "destinationLocationCode": destination,
                "departureDate": date,
                "adults": 1,
                "max": 5,
                "currencyCode": "USD"
            }
            
            response = requests.get(url, headers=headers, params=params, timeout=15)
            data = response.json()
            
            flights = []
            for offer in data.get("data", [])[:5]:
                price = offer.get("price", {})
                itineraries = offer.get("itineraries", [])
                
                if itineraries:
                    first_leg = itineraries[0]
                    segments = first_leg.get("segments", [])
                    
                    if segments:
                        flights.append({
                            "price": float(price.get("total", 0)),
                            "currency": price.get("currency", "USD"),
                            "airline": segments[0].get("carrierCode"),
                            "departure": segments[0].get("departure", {}).get("at"),
                            "arrival": segments[-1].get("arrival", {}).get("at"),
                            "stops": len(segments) - 1,
                            "duration": first_leg.get("duration", "")
                        })
            
            return flights
        
        except Exception as e:
            print(f"❌ Amadeus flights error: {e}")
            return []
    
    def search_hotels(self, city_code: str, check_in: str, check_out: str) -> List[Dict]:
        """Search for hotel offers."""
        try:
            token = self._get_access_token()
            if not token:
                return []
            
            # First get hotels in city
            url = f"{self.base_url}/v1/reference-data/locations/hotels/by-city"
            headers = {"Authorization": f"Bearer {token}"}
            params = {"cityCode": city_code}
            
            response = requests.get(url, headers=headers, params=params, timeout=15)
            data = response.json()
            
            hotels = []
            for hotel in data.get("data", [])[:5]:
                hotels.append({
                    "name": hotel.get("name"),
                    "hotel_id": hotel.get("hotelId"),
                    "chain_code": hotel.get("chainCode"),
                    "distance": hotel.get("distance", {}).get("value"),
                    "distance_unit": hotel.get("distance", {}).get("unit")
                })
            
            return hotels
        
        except Exception as e:
            print(f"❌ Amadeus hotels error: {e}")
            return []
