from typing import Dict, Any, List, Optional
import requests
from langchain.tools import tool
from utils.gemini_client import GeminiClient
from langchain_core.output_parsers import JsonOutputParser
from langchain_core.output_parsers import StrOutputParser



class PlaceDetailsAgent:
    """Agent for retrieving and formatting place details using Google Places API."""
    
    def __init__(self, places_api_key: str, gemini_client: GeminiClient):
        """Initialize the Place Details agent.
        
        Args:
            places_api_key: Google Places API key
            gemini_client: Initialized GeminiClient instance
        """
        self.api_key = places_api_key
        self.gemini_client = gemini_client
        
    def get_place_details(self, place_name: str, place_type: Optional[str] = None) -> Dict[str, Any]:
        """Get detailed information about a place using Google Places API.
        
        Args:
            place_name: Name of the place to search for
            place_type: Optional type of place (e.g., 'restaurant', 'tourist_attraction')
            
        Returns:
            Dictionary containing place details
        """
        # First, search for the place to get its place_id
        search_url = "https://maps.googleapis.com/maps/api/place/findplacefromtext/json"
        search_params = {
            "input": place_name,
            "inputtype": "textquery",
            "fields": "place_id,name,formatted_address",
            "key": self.api_key
        }
        
        if place_type:
            search_params["type"] = place_type
            
        search_response = requests.get(search_url, params=search_params)
        search_data = search_response.json()
        
        if search_data.get("status") != "OK" or not search_data.get("candidates"):
            return {"error": f"Place not found: {place_name}"}
            
        place_id = search_data["candidates"][0]["place_id"]
        
        # Now get the details using the place_id
        details_url = "https://maps.googleapis.com/maps/api/place/details/json"
        details_params = {
            "place_id": place_id,
            "fields": "name,formatted_address,formatted_phone_number,website,rating,user_ratings_total,opening_hours,price_level,photos,reviews,url",
            "key": self.api_key
        }
        
        details_response = requests.get(details_url, params=details_params)
        details_data = details_response.json()
        
        if details_data.get("status") != "OK":
            return {"error": f"Could not retrieve details for: {place_name}"}
            
        return details_data["result"]
    
    def get_place_details_for_destination(self, destination: str, num_attractions: int = 5) -> str:
        """Get formatted place details for a destination's top attractions.
        
        Args:
            destination: Name of the destination city
            num_attractions: Number of attractions to include
            
        Returns:
            Markdown-formatted string with place details
        """
        # Get top attractions
        attractions = self._get_top_attractions(destination, num_attractions)
        
        # Format the results as Markdown
        result = f"# Place Details: {destination}\n\n"
        
        for attraction in attractions:
            details = self.get_place_details(f"{attraction} {destination}")
            
            if "error" in details:
                continue
                
            result += f"## {details.get('name', attraction)}\n\n"
            result += f"**Address:** {details.get('formatted_address', 'N/A')}\n\n"
            
            if details.get('rating'):
                result += f"**Rating:** {details.get('rating')}/5 ({details.get('user_ratings_total', 0)} reviews)\n\n"
                
            if details.get('formatted_phone_number'):
                result += f"**Phone:** {details.get('formatted_phone_number')}\n\n"
                
            if details.get('website'):
                result += f"**Website:** {details.get('website')}\n\n"
                
            if details.get('opening_hours', {}).get('weekday_text'):
                result += "**Opening Hours:**\n\n"
                for hours in details['opening_hours']['weekday_text']:
                    result += f"- {hours}\n"
                result += "\n"
                
            if details.get('url'):
                result += f"**Google Maps:** [View on Google Maps]({details.get('url')})\n\n"
                
            # Add a separator between attractions
            result += "---\n\n"
            
        return result
    
    def _get_top_attractions(self, destination: str, limit: int = 5) -> List[str]:
        """Use Gemini to suggest top attractions for a destination.
        
        Args:
            destination: Name of the destination
            limit: Maximum number of attractions to return
            
        Returns:
            List of attraction names
        """
        prompt = f"List exactly {limit} of the most popular tourist attractions in {destination}. Return only the names, one per line, with no numbering or additional text."
        
        try:
            llm = self.gemini_client.get_llm()
            response = llm.invoke(prompt)
            attractions = [line.strip() for line in response.content.strip().split('\n') if line.strip()]
            return attractions[:limit]  # Ensure we don't exceed the limit
        except Exception as e:
            # Fallback to a default list if the LLM call fails
            print(f"Error getting attractions from LLM: {e}")
            return [f"Popular Attraction {i+1} in {destination}" for i in range(limit)]
        
    