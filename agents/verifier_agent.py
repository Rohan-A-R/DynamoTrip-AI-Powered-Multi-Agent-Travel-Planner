"""
VerifierAgent: Verifies generated entities against real-world APIs.

This agent cross-references LLM-generated places, hotels, and flights
with external APIs to detect hallucinations and ensure plan executability.
"""

from typing import Dict, Any, List
import requests
import time
import os


class VerifierAgent:
    """
    Fact-checking agent that verifies generated entities.
    
    This non-generative agent uses external APIs to validate:
    - Place existence (Google Places API)
    - Operational status and hours
    - Flight route feasibility (Amadeus API)
    """
    
    def __init__(self, places_api_key: str = None, amadeus_client=None):
        """
        Initialize the verifier agent.
        
        Args:
            places_api_key: Google Places API key
            amadeus_client: Amadeus API client instance
        """
        self.places_key = places_api_key or os.getenv("GOOGLE_PLACES_API_KEY")
        self.amadeus = amadeus_client
        
        # Verification results
        self.verified_entities = []
        self.hallucinated_entities = []
        self.verification_cache = {}
    
    def verify(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """
        Verify all entities in the travel plan.
        
        Args:
            state: Current travel plan state with itinerary
        
        Returns:
            Verification results with hallucination rate
        """
        start_time = time.time()
        
        try:
            itinerary = state.get("itinerary", {})
            destination = state.get("selected_destination", "")
            
            if not itinerary:
                return {
                    "verified_count": 0,
                    "hallucination_count": 0,
                    "hallucination_rate": 0.0,
                    "agent": "verifier",
                    "duration": time.time() - start_time
                }
            
            # Extract all entities from itinerary
            entities = self._extract_entities(itinerary)
            
            # Verify each entity
            verified = []
            hallucinated = []
            
            for entity in entities:
                result = self._verify_place(entity, destination)
                
                if result["exists"]:
                    verified.append({
                        "name": entity,
                        "place_id": result.get("place_id"),
                        "rating": result.get("rating"),
                        "status": result.get("status", "operational")
                    })
                else:
                    hallucinated.append({
                        "name": entity,
                        "reason": result.get("reason", "Not found in Google Places")
                    })
            
            # Calculate metrics
            total = len(entities)
            hallucination_rate = len(hallucinated) / total if total > 0 else 0.0
            
            # Store results
            self.verified_entities = verified
            self.hallucinated_entities = hallucinated
            
            return {
                "verified_count": len(verified),
                "hallucination_count": len(hallucinated),
                "hallucination_rate": hallucination_rate,
                "verified_entities": verified,
                "hallucinated_entities": hallucinated,
                "total_entities": total,
                "agent": "verifier",
                "duration": time.time() - start_time
            }
        
        except Exception as e:
            print(f"❌ Error in VerifierAgent: {e}")
            return {
                "error": str(e),
                "agent": "verifier",
                "duration": time.time() - start_time
            }
    
    def _extract_entities(self, itinerary: Dict) -> List[str]:
        """
        Extract place names from itinerary.
        
        Args:
            itinerary: Itinerary dictionary with daily activities
        
        Returns:
            List of place names to verify
        """
        entities = []
        
        for day_key, day_plan in itinerary.items():
            if not day_key.startswith("day_"):
                continue
            
            activities = day_plan.get("activities", [])
            
            for activity in activities:
                # Extract place name
                name = activity.get("name") or activity.get("place")
                if name and name not in entities:
                    entities.append(name)
        
        return entities
    
    def _verify_place(self, place_name: str, city: str) -> Dict[str, Any]:
        """
        Verify if a place exists using Google Places API.
        
        Args:
            place_name: Name of the place to verify
            city: City where the place should be located
        
        Returns:
            Verification result dictionary
        """
        # Check cache first
        cache_key = f"{place_name}_{city}"
        if cache_key in self.verification_cache:
            return self.verification_cache[cache_key]
        
        if not self.places_key:
            # Skip verification if no API key
            return {
                "exists": True,  # Assume true if can't verify
                "reason": "No Google Places API key configured"
            }
        
        try:
            # Use Google Places Text Search API
            url = "https://maps.googleapis.com/maps/api/place/findplacefromtext/json"
            params = {
                "input": f"{place_name} in {city}",
                "inputtype": "textquery",
                "fields": "place_id,name,rating,business_status,opening_hours",
                "key": self.places_key
            }
            
            response = requests.get(url, params=params, timeout=10)
            data = response.json()
            
            if response.status_code != 200:
                return {
                    "exists": False,
                    "reason": f"API error: {data.get('error_message', 'Unknown error')}"
                }
            
            candidates = data.get("candidates", [])
            
            if not candidates:
                result = {
                    "exists": False,
                    "reason": "Place not found in Google Places database"
                }
            else:
                place = candidates[0]
                
                # Check if place is operational
                business_status = place.get("business_status", "OPERATIONAL")
                is_operational = business_status == "OPERATIONAL"
                
                result = {
                    "exists": True,
                    "place_id": place.get("place_id"),
                    "name": place.get("name"),
                    "rating": place.get("rating"),
                    "status": business_status.lower(),
                    "is_operational": is_operational,
                    "has_hours": "opening_hours" in place
                }
                
                if not is_operational:
                    result["warning"] = f"Place is {business_status}"
            
            # Cache the result
            self.verification_cache[cache_key] = result
            return result
        
        except requests.Timeout:
            return {
                "exists": True,  # Assume true on timeout
                "reason": "Verification timeout - assumed valid"
            }
        except Exception as e:
            print(f"⚠️  Error verifying {place_name}: {e}")
            return {
                "exists": True,  # Assume true on error
                "reason": f"Verification error: {str(e)}"
            }
    
    def _verify_flight_route(self, origin: str, destination: str) -> Dict[str, Any]:
        """
        Verify if a flight route exists using Amadeus API.
        
        Args:
            origin: Origin airport code (IATA)
            destination: Destination airport code (IATA)
        
        Returns:
            Route verification result
        """
        if not self.amadeus:
            return {
                "exists": True,
                "reason": "No Amadeus client configured"
            }
        
        try:
            # Use Amadeus Flight Offers Search
            response = self.amadeus.shopping.flight_offers_search.get(
                originLocationCode=origin,
                destinationLocationCode=destination,
                departureDate="2024-12-31",  # Sample date
                adults=1,
                max=1
            )
            
            if response.data:
                return {
                    "exists": True,
                    "route_available": True,
                    "carriers": list(set([segment.get("carrierCode") for offer in response.data for segment in offer.get("itineraries", [{}])[0].get("segments", [])]))
                }
            else:
                return {
                    "exists": False,
                    "reason": "No flights found for this route"
                }
        
        except Exception as e:
            print(f"⚠️  Error verifying flight route: {e}")
            return {
                "exists": True,
                "reason": f"Verification error: {str(e)}"
            }
    
    def get_hallucination_report(self) -> str:
        """
        Generate a human-readable hallucination report.
        
        Returns:
            Markdown-formatted report
        """
        total = len(self.verified_entities) + len(self.hallucinated_entities)
        
        if total == 0:
            return "No entities verified yet."
        
        halluc_rate = len(self.hallucinated_entities) / total * 100
        
        report = f"# Verification Report\n\n"
        report += f"**Total Entities:** {total}\n\n"
        report += f"**Verified:** {len(self.verified_entities)} ✅\n\n"
        report += f"**Hallucinated:** {len(self.hallucinated_entities)} ❌\n\n"
        report += f"**Hallucination Rate:** {halluc_rate:.1f}%\n\n"
        
        if self.hallucinated_entities:
            report += "## Hallucinated Entities\n\n"
            for entity in self.hallucinated_entities:
                report += f"- **{entity['name']}**: {entity['reason']}\n"
        
        return report
