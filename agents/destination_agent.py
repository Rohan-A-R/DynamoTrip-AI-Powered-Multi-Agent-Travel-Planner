"""
DestinationAgent: Suggests travel destinations using LCEL and Pydantic.

This agent uses LangChain Expression Language (LCEL) for composable chains
and Pydantic models for type-safe structured output.
"""

from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import JsonOutputParser
from langchain_core.runnables import RunnablePassthrough
from pydantic import BaseModel, Field
from typing import List, Dict, Any
import time


class Destination(BaseModel):
    """Pydantic model for a single destination with detailed info for debate."""
    destination: str = Field(description="City, Country format (e.g., 'Paris, France')")
    description: str = Field(description="Why this destination matches user interests")
    best_time: str = Field(description="Best time to visit (e.g., 'Spring', 'Summer')")
    city_code: str = Field(description="IATA city code (e.g., 'PAR' for Paris)")
    
    # Enhanced fields for debate
    estimated_daily_cost: int = Field(description="Estimated daily cost in USD (accommodation + food + activities)")
    destination_type: List[str] = Field(description="Types: beach, culture, adventure, nature, urban, relaxation, romantic, family")
    typical_weather: str = Field(description="Typical weather for the travel season (e.g., 'Sunny, 25-30°C')")
    highlights: List[str] = Field(description="Top 3 attractions/activities at this destination")
    pros: List[str] = Field(description="2-3 advantages of this destination")
    cons: List[str] = Field(description="1-2 potential drawbacks to consider")


class DestinationList(BaseModel):
    """Pydantic model for the list of destinations."""
    destinations: List[Destination] = Field(description="List of 3 recommended destinations")


class DestinationAgent:
    """
    Destination recommendation agent using proper LCEL chains.
    
    This agent suggests travel destinations based on user preferences,
    using Pydantic models for type-safe output and LCEL for chain composition.
    """
    
    def __init__(self, llm):
        """
        Initialize the destination agent.
        
        Args:
            llm: Language model instance (e.g., ChatGoogleGenerativeAI)
        """
        self.llm = llm
        self.parser = JsonOutputParser(pydantic_object=DestinationList)
        
        # Define the prompt template with enhanced requirements
        self.prompt = ChatPromptTemplate.from_messages([
            ("system", """You are a travel destination expert with deep knowledge of global destinations.
Your task is to suggest 3 travel destinations that perfectly match the user's preferences.

For EACH destination, provide DETAILED information that helps evaluate:
1. BUDGET: Realistic estimated daily cost in USD (include accommodation, food, basic activities)
   - Budget-friendly destinations: $50-100/day
   - Mid-range destinations: $100-200/day  
   - Expensive cities (Paris, Tokyo, NYC): $200-350/day
   
2. WEATHER: Specific weather conditions for the travel season mentioned
   - Include temperature range and conditions (sunny, rainy, etc.)
   
3. INTERESTS: Match destination type to user interests
   - Types: beach, culture, adventure, nature, urban, relaxation, romantic, family
   
4. PROS & CONS: Be honest about each destination's trade-offs

{format_instructions}

IMPORTANT: 
- Always include valid IATA city codes (3-letter codes like PAR, NYC, TYO)
- Be realistic about costs - don't underestimate expensive destinations
- Match the weather to the SPECIFIC season the user is traveling"""),
            ("human", """User preferences:
- Interests: {interests}
- Budget Level: {budget_level} (Low = $50-100/day, Medium = $100-200/day, High = $200+/day)
- Travel Season: {season}

Suggest 3 destinations with detailed information for each. Be specific about costs, weather, and trade-offs.""")
        ])
        
        # Create LCEL chain with proper composition
        self.chain = (
            RunnablePassthrough.assign(
                format_instructions=lambda _: self.parser.get_format_instructions()
            )
            | self.prompt
            | self.llm
            | self.parser
        )
    
    def run(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """
        Execute the destination agent.
        
        Args:
            state: Current travel plan state (from LangGraph)
                Expected keys: user_preferences
        
        Returns:
            Dictionary with 'destination' (selected) and 'destinations' (all 3)
        """
        start_time = time.time()
        
        try:
            # Extract user preferences
            prefs = state.get("user_preferences", {})
            
            # Invoke the LCEL chain
            result = self.chain.invoke({
                "interests": prefs.get("interests", "sightseeing, culture"),
                "budget_level": prefs.get("budget_level", "Medium"),
                "season": prefs.get("season", "Summer")
            })
            
            # Extract destinations - handle both dict and Pydantic model
            if hasattr(result, 'destinations'):
                destinations = [dest.dict() if hasattr(dest, 'dict') else dest for dest in result.destinations]
            elif isinstance(result, dict) and 'destinations' in result:
                destinations = result['destinations']
            else:
                destinations = []
            
            # Select the first destination as the primary choice
            selected = destinations[0].get("destination") if destinations else None
            
            # Record timing
            duration = time.time() - start_time
            
            return {
                "destination": selected,
                "destinations": destinations,
                "agent": "destination",
                "duration": duration
            }
        
        except Exception as e:
            print(f"❌ Error in DestinationAgent: {e}")
            # Fallback to safe default
            return {
                "destination": "Paris, France",
                "destinations": [
                    {
                        "destination": "Paris, France",
                        "description": "Fallback destination due to processing error.",
                        "best_time": "Spring",
                        "city_code": "PAR"
                    }
                ],
                "agent": "destination",
                "duration": time.time() - start_time,
                "error": str(e)
            }
    
    def suggest_destinations(self, interests: str, budget_level: str, season: str) -> List[Dict]:
        """
        Legacy function for backward compatibility.
        
        Args:
            interests: User's travel interests
            budget_level: Budget tier (Low/Medium/High)
            season: Travel season
        
        Returns:
            List of destination dictionaries
        """
        try:
            result = self.chain.invoke({
                "interests": interests,
                "budget_level": budget_level,
                "season": season
            })
            return [dest.dict() for dest in result.destinations]
        
        except Exception as e:
            print(f"❌ Error in suggest_destinations: {e}")
            return [
                {
                    "destination": "Paris, France",
                    "description": "Fallback destination due to processing error.",
                    "best_time": "Spring",
                    "city_code": "PAR"
                }
            ]


# Legacy function for backward compatibility with existing app.py
def suggest_destinations_lc(interests: str, budget_level: str, season: str, gemini_client):
    """
    Legacy wrapper function for backward compatibility.
    
    This function maintains the old API while using the new DestinationAgent internally.
    """
    llm = gemini_client.get_llm()
    agent = DestinationAgent(llm)
    return agent.suggest_destinations(interests, budget_level, season)