"""
Google Places Photo Utility

Fetches real photos for destinations using Google Places API.
This provides actual images of the places rather than generic stock photos.
"""

import os
import requests
from typing import Optional, Dict, Any
from functools import lru_cache

# Google Places API endpoints
PLACES_TEXT_SEARCH = "https://maps.googleapis.com/maps/api/place/textsearch/json"
PLACES_PHOTO = "https://maps.googleapis.com/maps/api/place/photo"


def get_api_key() -> str:
    """Get Google Places API key from environment."""
    return os.getenv("GOOGLE_PLACES_API_KEY", "")


@lru_cache(maxsize=100)
def get_place_photo_reference(place_name: str) -> Optional[str]:
    """
    Search for a place and get its photo reference.
    Uses caching to avoid repeated API calls for the same place.
    
    Args:
        place_name: Name of the place (e.g., "Bali, Indonesia")
    
    Returns:
        Photo reference string, or None if not found
    """
    api_key = get_api_key()
    if not api_key:
        print("⚠️ No GOOGLE_PLACES_API_KEY found")
        return None
    
    try:
        # Search for the place
        params = {
            "query": f"{place_name} landmark tourism",
            "key": api_key,
            "type": "tourist_attraction"
        }
        
        response = requests.get(PLACES_TEXT_SEARCH, params=params, timeout=5)
        data = response.json()
        
        if data.get("status") != "OK":
            print(f"⚠️ Places API error for {place_name}: {data.get('status')}")
            return None
        
        # Get the first result with photos
        results = data.get("results", [])
        for result in results:
            photos = result.get("photos", [])
            if photos:
                return photos[0].get("photo_reference")
        
        return None
        
    except Exception as e:
        print(f"❌ Error fetching place photo for {place_name}: {e}")
        return None


def get_place_photo_url(place_name: str, max_width: int = 800) -> Optional[str]:
    """
    Get a photo URL for a place that goes through our proxy.
    
    Args:
        place_name: Name of the place (e.g., "Bali, Indonesia")
        max_width: Maximum width of the photo (default: 800)
    
    Returns:
        Proxy URL that the frontend can use
    """
    photo_reference = get_place_photo_reference(place_name)
    
    if not photo_reference:
        return None
    
    # Return a proxy URL that goes through our backend
    # This avoids CORS issues and hides the API key
    from urllib.parse import quote
    proxy_url = f"/api/place-photo?ref={quote(photo_reference)}&w={max_width}"
    return proxy_url


def fetch_photo_bytes(photo_reference: str, max_width: int = 800) -> Optional[bytes]:
    """
    Fetch the actual photo bytes from Google Places API.
    Used by the proxy endpoint.
    
    Args:
        photo_reference: The photo reference from Google Places
        max_width: Maximum width of the photo
    
    Returns:
        Image bytes or None
    """
    api_key = get_api_key()
    if not api_key or not photo_reference:
        return None
    
    try:
        photo_url = f"{PLACES_PHOTO}?maxwidth={max_width}&photo_reference={photo_reference}&key={api_key}"
        response = requests.get(photo_url, timeout=10)
        
        if response.status_code == 200:
            return response.content
        else:
            print(f"❌ Failed to fetch photo: {response.status_code}")
            return None
    except Exception as e:
        print(f"❌ Error fetching photo bytes: {e}")
        return None


def get_destination_with_photo(destination: Dict[str, Any]) -> Dict[str, Any]:
    """
    Enhance a destination dict with a photo URL.
    
    Args:
        destination: Destination dict from DestinationAgent
    
    Returns:
        Destination dict with 'photo_url' field added
    """
    dest_name = destination.get("destination", "")
    
    if dest_name:
        photo_url = get_place_photo_url(dest_name)
        destination["photo_url"] = photo_url
        
        if photo_url:
            print(f"📸 Got photo for {dest_name}")
        else:
            print(f"⚠️ No photo found for {dest_name}, will use fallback")
    
    return destination


def enhance_destinations_with_photos(destinations: list) -> list:
    """
    Add photo URLs to a list of destinations.
    
    Args:
        destinations: List of destination dicts
    
    Returns:
        List with photo_url added to each destination
    """
    enhanced = []
    for dest in destinations:
        enhanced.append(get_destination_with_photo(dest.copy()))
    return enhanced


# For testing
if __name__ == "__main__":
    from dotenv import load_dotenv
    load_dotenv()
    
    test_places = ["Bali, Indonesia", "Paris, France", "Tokyo, Japan"]
    
    for place in test_places:
        url = get_place_photo_url(place)
        print(f"\n{place}: {url[:80]}..." if url else f"\n{place}: No photo found")
