import os
from dotenv import load_dotenv
from langchain_core.output_parsers import JsonOutputParser
from amadeus import Client, ResponseError

# Load environment variables from .env file
load_dotenv()

# Amadeus API client
# utils/api_clients.py
import os
from dotenv import load_dotenv
from amadeus import Client, ResponseError

load_dotenv()

class AmadeusClient:
    def __init__(self):
        self.client = Client(
            client_id=os.getenv("AMADEUS_API_KEY"),
            client_secret=os.getenv("AMADEUS_API_SECRET"),
        )

    def get_iata_code(self, city_name: str) -> str:
        """Get IATA city code from city name."""
        try:
            response = self.client.reference_data.locations.get(
                keyword=city_name.strip(),
                subType="CITY"
            )
            if response.data:
                return response.data[0]["iataCode"]
            return None
        except ResponseError as e:
            print(f"Amadeus API Error (get_iata_code): {e}")
            return None

    def get_flight_offers(self, origin: str, destination: str, departure_date: str, adults: int = 1) -> list:
        """Get flight offers."""
        try:
            response = self.client.shopping.flight_offers_search.get(
                originLocationCode=origin.upper().strip(),
                destinationLocationCode=destination.upper().strip(),
                departureDate=departure_date,
                adults=adults,
                max=3
            )
            return response.data
        except ResponseError as e:
            print(f"Amadeus API Error (get_flight_offers): {e}")
            return None


# Weather API client
from langchain.tools import tool

@tool
def get_weather(location: str, days: int = 7) -> dict:
    """
    Get weather forecast for a location using Open-Meteo API.
    
    Args:
        location: City name or location
        days: Number of days for forecast (default: 7)
        
    Returns:
        Dictionary with weather forecast data
    """
    import requests
    
    # First, get coordinates for the location using Open-Meteo Geocoding API
    geocoding_url = f"https://geocoding-api.open-meteo.com/v1/search?name={location}&count=1&language=en&format=json"
    
    try:
        geo_response = requests.get(geocoding_url)
        geo_data = geo_response.json()
        
        if not geo_data.get("results"):
            return {"error": f"Location not found: {location}"}
            
        # Extract coordinates
        latitude = geo_data["results"][0]["latitude"]
        longitude = geo_data["results"][0]["longitude"]
        
        # Get weather forecast using coordinates
        weather_url = "https://api.open-meteo.com/v1/forecast"
        params = {
            "latitude": latitude,
            "longitude": longitude,
            "daily": ["temperature_2m_max", "temperature_2m_min", "precipitation_probability_max", "weathercode"],
            "timezone": "auto",
            "forecast_days": min(days, 16)  # API limit is 16 days
        }
        
        weather_response = requests.get(weather_url, params=params)
        weather_data = weather_response.json()
        
        return weather_data
        
    except Exception as e:
        return {"error": f"Error fetching weather data: {str(e)}"}
    
    
AIRLINE_CODES = {
    "TP": "TAP Air Portugal",
    "B6": "JetBlue Airways",
    "LH": "Lufthansa",
    "AF": "Air France",
    "BA": "British Airways",
    "DL": "Delta Air Lines",
    "AA": "American Airlines",
    "UA": "United Airlines",
    "EK": "Emirates",
    "QR": "Qatar Airways",
    "TK": "Turkish Airlines",
    "SU": "Aeroflot",
    "AZ": "Alitalia",
    "IB": "Iberia",
    "KL": "KLM",
    "LX": "Swiss",
    "OS": "Austrian Airlines",
    "SK": "SAS",
    "AY": "Finnair",
    "LO": "LOT Polish Airlines",
    # Add more as needed
}