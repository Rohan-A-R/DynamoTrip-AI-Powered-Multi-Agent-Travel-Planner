"""
PlacesAgent: Fetches place details from Google Places API.

Enhanced version with discover_places() for pre-itinerary attraction search.
Provides real place information including ratings, photos, opening hours.
"""

import requests
import os
from typing import Dict, Any, List


class PlacesAgent:
    """
    Agent that fetches place details from Google Places API.
    
    Enhanced with discover_places() to search attractions BEFORE 
    itinerary generation, reducing hallucination.
    """
    
    def __init__(self, api_key: str = None):
        self.api_key = api_key or os.getenv("GOOGLE_PLACES_API_KEY")
        self.base_url = "https://maps.googleapis.com/maps/api/place"
    
    def discover_places(self, destination: str, interests: str = "", limit: int = 20) -> Dict[str, Any]:
        """
        Discover attractions in a destination BEFORE itinerary generation.
        
        This provides verified places for the ItineraryAgent to use,
        reducing hallucination by ensuring all suggested places actually exist.
        
        Args:
            destination: The city/location to search
            interests: User interests to filter (beach, culture, food, etc.)
            limit: Maximum places to return
        
        Returns:
            Dict with categorized places (attractions, restaurants, landmarks)
        """
        if not self.api_key:
            return {"error": "Google Places API key not configured", "attractions": [], "restaurants": [], "landmarks": []}
        
        print(f"📍 Discovering places in {destination}...")
        
        # Categories to search
        categories = {
            "attractions": ["tourist_attraction", "point_of_interest", "museum", "amusement_park"],
            "restaurants": ["restaurant", "cafe", "bakery"],
            "landmarks": ["church", "landmark", "natural_feature", "park"]
        }
        
        discovered = {
            "attractions": [],
            "restaurants": [],
            "landmarks": [],
            "all_places": []
        }
        
        # Parse user interests to prioritize certain searches
        interest_keywords = interests.lower() if interests else ""
        
        # Search for each category
        for category, types in categories.items():
            places = self._search_nearby(destination, types, limit=7)
            
            for place in places:
                place_info = {
                    "name": place.get("name"),
                    "address": place.get("formatted_address", place.get("vicinity", "")),
                    "rating": place.get("rating", 0),
                    "user_ratings_total": place.get("user_ratings_total", 0),
                    "types": place.get("types", [])[:3],
                    "place_id": place.get("place_id"),
                    "category": category,
                    "price_level": place.get("price_level", 2),
                    "photo_url": self._get_photo_url(place)
                }
                
                # Calculate relevance score based on user interests
                relevance = self._calculate_relevance(place_info, interest_keywords)
                place_info["relevance_score"] = relevance
                
                discovered[category].append(place_info)
                discovered["all_places"].append(place_info)
        
        # Sort all places by rating * relevance
        discovered["all_places"].sort(
            key=lambda x: (x.get("rating", 0) * x.get("relevance_score", 1)), 
            reverse=True
        )
        
        print(f"✅ Discovered {len(discovered['all_places'])} verified places in {destination}")
        
        return {
            "destination": destination,
            "attractions": discovered["attractions"][:limit//2],
            "restaurants": discovered["restaurants"][:limit//3],
            "landmarks": discovered["landmarks"][:limit//4],
            "all_places": discovered["all_places"][:limit],
            "total_found": len(discovered["all_places"]),
            "agent": "places_discovery"
        }
    
    def _search_nearby(self, location: str, place_types: List[str], limit: int = 10) -> List[Dict]:
        """Search for places by type near a location."""
        try:
            search_url = f"{self.base_url}/textsearch/json"
            
            all_results = []
            for place_type in place_types[:2]:  # Limit API calls
                params = {
                    "query": f"{place_type} in {location}",
                    "key": self.api_key,
                    "language": "en"
                }
                
                response = requests.get(search_url, params=params, timeout=10)
                data = response.json()
                
                if data.get("status") == "OK":
                    all_results.extend(data.get("results", [])[:limit//2])
            
            # Deduplicate by place_id
            seen = set()
            unique_results = []
            for place in all_results:
                pid = place.get("place_id")
                if pid and pid not in seen:
                    seen.add(pid)
                    unique_results.append(place)
            
            return unique_results[:limit]
            
        except Exception as e:
            print(f"❌ Places search error: {e}")
            return []
    
    def _get_photo_url(self, place: Dict) -> str:
        """Get photo URL for a place."""
        if place.get("photos"):
            photo_ref = place["photos"][0].get("photo_reference")
            if photo_ref:
                return f"{self.base_url}/photo?maxwidth=400&photo_reference={photo_ref}&key={self.api_key}"
        return None
    
    def _calculate_relevance(self, place: Dict, interests: str) -> float:
        """Calculate how relevant a place is to user interests."""
        relevance = 1.0
        
        if not interests:
            return relevance
        
        place_types = " ".join(place.get("types", []))
        place_name = place.get("name", "").lower()
        
        # Boost for matching interests
        interest_mapping = {
            "beach": ["beach", "coast", "sea", "water"],
            "culture": ["museum", "gallery", "historical", "heritage", "church"],
            "food": ["restaurant", "cafe", "bakery", "food", "cuisine"],
            "nature": ["park", "garden", "nature", "mountain", "forest"],
            "adventure": ["adventure", "sport", "hiking", "extreme"],
            "relaxation": ["spa", "wellness", "resort", "relax"],
            "shopping": ["shop", "mall", "market", "store"],
            "nightlife": ["bar", "club", "night", "party"]
        }
        
        for interest, keywords in interest_mapping.items():
            if interest in interests:
                for keyword in keywords:
                    if keyword in place_types or keyword in place_name:
                        relevance += 0.5
        
        return min(relevance, 3.0)  # Cap at 3x boost
    
    def run(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """
        Fetch place details for itinerary activities (verification mode).
        """
        if not self.api_key:
            return {"error": "Google Places API key not configured", "places": []}
        
        destination = state.get("selected_destination") or state.get("destination")
        itinerary = state.get("itinerary", {})
        
        places = []
        
        # Extract activity names from itinerary
        for day_key, day_data in itinerary.items():
            if not day_key.startswith("day_"):
                continue
            
            activities = day_data.get("activities", [])
            for activity in activities[:2]:  # Limit to 2 per day
                place_name = activity.get("name", "")
                if place_name:
                    place_info = self.search_place(place_name, destination)
                    if place_info:
                        places.append({
                            "activity": place_name,
                            **place_info
                        })
        
        return {
            "places": places,
            "destination": destination,
            "agent": "places"
        }
    
    def search_place(self, query: str, location: str) -> Dict[str, Any]:
        """Search for a place and get details."""
        try:
            search_url = f"{self.base_url}/textsearch/json"
            params = {
                "query": f"{query} in {location}",
                "key": self.api_key
            }
            
            response = requests.get(search_url, params=params, timeout=10)
            data = response.json()
            
            if data.get("status") != "OK" or not data.get("results"):
                return None
            
            place = data["results"][0]
            
            return {
                "name": place.get("name"),
                "address": place.get("formatted_address"),
                "rating": place.get("rating"),
                "user_ratings_total": place.get("user_ratings_total"),
                "photo_url": self._get_photo_url(place),
                "place_id": place.get("place_id"),
                "types": place.get("types", [])[:3]
            }
        
        except Exception as e:
            print(f"❌ Places API error: {e}")
            return None
    
    def get_place_details(self, place_id: str) -> Dict[str, Any]:
        """Get detailed info for a specific place."""
        try:
            url = f"{self.base_url}/details/json"
            params = {
                "place_id": place_id,
                "fields": "name,rating,formatted_address,formatted_phone_number,opening_hours,website,reviews,photos",
                "key": self.api_key
            }
            
            response = requests.get(url, params=params, timeout=10)
            data = response.json()
            
            if data.get("status") != "OK":
                return None
            
            result = data.get("result", {})
            
            return {
                "name": result.get("name"),
                "address": result.get("formatted_address"),
                "phone": result.get("formatted_phone_number"),
                "website": result.get("website"),
                "rating": result.get("rating"),
                "opening_hours": result.get("opening_hours", {}).get("weekday_text", []),
                "reviews": [
                    {
                        "author": r.get("author_name"),
                        "rating": r.get("rating"),
                        "text": r.get("text")[:200]
                    }
                    for r in result.get("reviews", [])[:3]
                ]
            }
        
        except Exception as e:
            print(f"❌ Places Details API error: {e}")
            return None
