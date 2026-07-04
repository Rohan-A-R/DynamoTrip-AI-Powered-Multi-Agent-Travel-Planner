"""
WeatherAgent: Fetches weather forecasts using @tool decorator.

This agent uses LangChain's @tool decorator to create a tool-calling agent
that can fetch and analyze weather data from the Open-Meteo API.
"""

from langchain_core.tools import tool
from langchain_core.prompts import ChatPromptTemplate
from typing import Dict, Any
import requests
import time


@tool
def fetch_weather(city: str, days: int = 7) -> dict:
    """Fetch weather forecast for a city using Open-Meteo API.
    
    This tool retrieves weather forecast data including temperature,
    precipitation probability, and weather conditions.
    
    Args:
        city: Name of the destination city
        days: Number of forecast days (max 16)
    
    Returns:
        Weather forecast data with daily predictions
    """
    try:
        # Step 1: Get coordinates for the city
        geo_url = f"https://geocoding-api.open-meteo.com/v1/search?name={city}&count=1&language=en&format=json"
        geo_response = requests.get(geo_url, timeout=10)
        geo_data = geo_response.json()
        
        if not geo_data.get("results"):
            return {"error": f"City '{city}' not found"}
        
        lat = geo_data["results"][0]["latitude"]
        lon = geo_data["results"][0]["longitude"]
        city_name = geo_data["results"][0]["name"]
        
        # Step 2: Get weather forecast
        weather_url = (
            f"https://api.open-meteo.com/v1/forecast?"
            f"latitude={lat}&longitude={lon}"
            f"&daily=temperature_2m_max,temperature_2m_min,precipitation_probability_max,weathercode"
            f"&forecast_days={min(days, 16)}"
            f"&timezone=auto"
        )
        weather_response = requests.get(weather_url, timeout=10)
        weather_data = weather_response.json()
        
        # Step 3: Format the response
        daily = weather_data.get("daily", {})
        
        return {
            "city": city_name,
            "latitude": lat,
            "longitude": lon,
            "daily": [
                {
                    "date": daily["time"][i],
                    "temp_max": daily["temperature_2m_max"][i],
                    "temp_min": daily["temperature_2m_min"][i],
                    "precipitation_prob": daily["precipitation_probability_max"][i],
                    "weather_code": daily["weathercode"][i]
                }
                for i in range(len(daily["time"]))
            ]
        }
    
    except requests.Timeout:
        return {"error": "Weather API request timed out"}
    except requests.RequestException as e:
        return {"error": f"Network error: {str(e)}"}
    except (KeyError, IndexError) as e:
        return {"error": f"Invalid weather data format: {str(e)}"}
    except Exception as e:
        return {"error": f"Unexpected error: {str(e)}"}


class WeatherAgent:
    """
    Weather forecast agent using direct tool calls.
    
    Simplified version that uses the fetch_weather tool directly
    without AgentExecutor to avoid compatibility issues.
    """
    
    # Weather code descriptions
    WEATHER_CODES = {
        0: "Clear sky", 1: "Mainly clear", 2: "Partly cloudy", 3: "Overcast",
        45: "Fog", 48: "Depositing rime fog",
        51: "Light drizzle", 53: "Moderate drizzle", 55: "Dense drizzle",
        61: "Slight rain", 63: "Moderate rain", 65: "Heavy rain",
        71: "Slight snow", 73: "Moderate snow", 75: "Heavy snow",
        80: "Rain showers", 81: "Moderate rain showers", 82: "Violent rain showers",
        95: "Thunderstorm", 96: "Thunderstorm with hail", 99: "Thunderstorm with heavy hail"
    }
    
    def __init__(self, llm=None):
        """
        Initialize the weather agent.
        
        Args:
            llm: Language model instance (not used in simplified version)
        """
        self.llm = llm
        self.tools = [fetch_weather]
    
    def run(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """
        Execute the weather agent.
        
        Args:
            state: Current travel plan state
                Expected keys: selected_destination, user_preferences
        
        Returns:
            Weather forecast data
        """
        start_time = time.time()
        
        try:
            destination = state.get("selected_destination") or state.get("destination")
            if not destination:
                return {"error": "No destination specified"}
            
            duration = state.get("user_preferences", {}).get("duration", 7)
            
            # Use the tool directly for structured data
            weather_data = fetch_weather.invoke({"city": destination, "days": duration})
            
            if "error" in weather_data:
                return weather_data
            
            # Analyze the weather
            analysis = self._analyze_weather(weather_data)
            
            return {
                **weather_data,
                "analysis": analysis,
                "agent": "weather",
                "duration": time.time() - start_time
            }
        
        except Exception as e:
            print(f"❌ Error in WeatherAgent: {e}")
            return {
                "error": str(e),
                "agent": "weather",
                "duration": time.time() - start_time
            }
    
    def _analyze_weather(self, weather_data: Dict) -> Dict[str, Any]:
        """Analyze weather data and provide recommendations."""
        daily = weather_data.get("daily", [])
        
        good_days = []
        bad_days = []
        
        for i, day in enumerate(daily):
            precip = day.get("precipitation_prob", 0)
            temp_max = day.get("temp_max", 20)
            
            if precip < 30 and 15 <= temp_max <= 30:
                good_days.append(i + 1)
            elif precip > 70 or temp_max < 5 or temp_max > 35:
                bad_days.append(i + 1)
        
        return {
            "good_weather_days": good_days,
            "poor_weather_days": bad_days,
            "outdoor_recommended": len(good_days) > len(bad_days),
            "summary": f"{len(good_days)} days with good weather, {len(bad_days)} days with poor weather"
        }
    
    def get_weather_forecast(self, destination: str, duration: int) -> str:
        """
        Legacy function for backward compatibility.
        
        Returns Markdown-formatted weather forecast.
        """
        weather_data = fetch_weather.invoke({"city": destination, "days": duration})
        
        if "error" in weather_data:
            return f"# Weather Forecast for {destination}\n\nError: {weather_data['error']}"
        
        # Format as Markdown
        result = f"# Weather Forecast for {weather_data['city']}\n\n"
        
        for day in weather_data.get("daily", []):
            weather_desc = self.WEATHER_CODES.get(day["weather_code"], "Unknown")
            result += f"## {day['date']}\n\n"
            result += f"**Conditions:** {weather_desc}\n\n"
            result += f"**Temperature:** {day['temp_min']}°C to {day['temp_max']}°C\n\n"
            result += f"**Precipitation Probability:** {day['precipitation_prob']}%\n\n"
        
        return result


# Legacy function for backward compatibility
def get_weather_forecast(destination: str, duration: int) -> str:
    """Legacy wrapper for backward compatibility with existing app.py."""
    from utils.gemini_client import GeminiClient
    import os
    
    # Create a simple agent without LLM for legacy use
    weather_data = fetch_weather.invoke({"city": destination, "days": duration})
    
    if "error" in weather_data:
        return f"# Weather Forecast for {destination}\n\nError: {weather_data['error']}"
    
    # Format as Markdown
    result = f"# Weather Forecast for {weather_data['city']}\n\n"
    
    for day in weather_data.get("daily", []):
        weather_desc = WeatherAgent.WEATHER_CODES.get(day["weather_code"], "Unknown")
        result += f"## {day['date']}\n\n"
        result += f"**Conditions:** {weather_desc}\n\n"
        result += f"**Temperature:** {day['temp_min']}°C to {day['temp_max']}°C\n\n"
        result += f"**Precipitation Probability:** {day['precipitation_prob']}%\n\n"
    
    return result
