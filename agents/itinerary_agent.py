"""
ItineraryAgent: Generates day-by-day travel itineraries using Few-Shot + CoT.

This agent uses Chain-of-Thought prompting with few-shot examples to create
detailed, logistically sound itineraries that account for travel time and weather.
"""

from langchain_core.prompts import ChatPromptTemplate, FewShotChatMessagePromptTemplate
from langchain_core.output_parsers import JsonOutputParser
from pydantic import BaseModel, Field
from typing import List, Dict, Any
import time


class Activity(BaseModel):
    """Pydantic model for a single activity."""
    time: str = Field(description="Time of activity (e.g., '09:00 AM')")
    name: str = Field(description="Name of the activity or place")
    description: str = Field(description="Brief description of the activity")
    duration: str = Field(description="Estimated duration (e.g., '2 hours')")
    category: str = Field(description="Category: sightseeing, dining, activity, travel")


class DayPlan(BaseModel):
    """Pydantic model for a single day's itinerary."""
    day: int = Field(description="Day number (1-indexed)")
    title: str = Field(description="Theme or focus of the day")
    activities: List[Activity] = Field(description="List of activities for the day")
    notes: str = Field(description="Additional notes or tips for the day")


class Itinerary(BaseModel):
    """Pydantic model for the complete itinerary."""
    destination: str = Field(description="Destination city")
    duration: int = Field(description="Total trip duration in days")
    days: List[DayPlan] = Field(description="Day-by-day plans")


class ItineraryAgent:
    """
    Itinerary generation agent using Few-Shot + Chain-of-Thought prompting.
    
    This agent creates detailed day-by-day itineraries with proper time buffers,
    logical activity grouping, and weather-aware planning.
    """
    
    def __init__(self, llm):
        """
        Initialize the itinerary agent.
        
        Args:
            llm: Language model instance
        """
        self.llm = llm
        self.parser = JsonOutputParser(pydantic_object=Itinerary)
        
        # Few-shot examples for better output quality
        self.examples = [
            {
                "input": "Create a 1-day itinerary for Paris focusing on art and culture",
                "output": """{
  "destination": "Paris",
  "duration": 1,
  "days": [
    {
      "day": 1,
      "title": "Art and Culture in Paris",
      "activities": [
        {
          "time": "09:00 AM",
          "name": "Louvre Museum",
          "description": "Explore world-famous art including Mona Lisa",
          "duration": "3 hours",
          "category": "sightseeing"
        },
        {
          "time": "12:30 PM",
          "name": "Café de Flore",
          "description": "Lunch at historic Parisian café",
          "duration": "1.5 hours",
          "category": "dining"
        },
        {
          "time": "02:30 PM",
          "name": "Musée d'Orsay",
          "description": "Impressionist art collection",
          "duration": "2 hours",
          "category": "sightseeing"
        },
        {
          "time": "05:00 PM",
          "name": "Seine River Walk",
          "description": "Stroll along the Seine",
          "duration": "1 hour",
          "category": "activity"
        }
      ],
      "notes": "Book Louvre tickets in advance. Wear comfortable shoes."
    }
  ]
}"""
            }
        ]
        
        # Create few-shot prompt template
        example_prompt = ChatPromptTemplate.from_messages([
            ("human", "{input}"),
            ("ai", "{output}")
        ])
        
        few_shot_prompt = FewShotChatMessagePromptTemplate(
            example_prompt=example_prompt,
            examples=self.examples
        )
        
        # Main prompt with Chain-of-Thought
        self.prompt = ChatPromptTemplate.from_messages([
            ("system", """You are an expert travel itinerary planner. Create detailed, realistic day-by-day itineraries.

IMPORTANT GUIDELINES:
1. **Time Management**: Include 30-60 min travel time between locations
2. **Realistic Pacing**: Max 4-5 activities per day to avoid rushing
3. **Logical Grouping**: Group nearby attractions together
4. **Meal Times**: Include breakfast, lunch, and dinner
5. **Rest Periods**: Allow downtime between intense activities
6. **Weather Awareness**: Consider indoor alternatives for bad weather days

CHAIN OF THOUGHT PROCESS:
1. Analyze the destination and user interests
2. Identify must-see attractions and experiences
3. Group activities by geographic proximity
4. Allocate realistic time for each activity
5. Add travel buffers between locations
6. Balance activity types (sightseeing, dining, relaxation)

{format_instructions}"""),
            few_shot_prompt,
            ("human", """Create a {duration}-day itinerary for {destination}.

User Interests: {interests}
Weather Forecast: {weather_summary}
Budget Level: {budget_level}

**VERIFIED PLACES (USE THESE - confirmed to exist via Google Places API):**
{verified_places_list}

**IMPORTANT**: Prioritize using the verified places listed above in your itinerary.
These places are confirmed to exist. Only add other places if necessary to fill the schedule.

{conflict_instructions}

Think step-by-step and create a balanced, enjoyable itinerary.""")
        ])
        
        # Create the chain
        self.chain = self.prompt | self.llm | self.parser
    
    def run(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """
        Execute the itinerary agent.
        
        Args:
            state: Current travel plan state
                Expected keys: selected_destination, user_preferences, weather
        
        Returns:
            Itinerary dictionary
        """
        start_time = time.time()
        
        try:
            destination = state.get("selected_destination") or state.get("destination")
            prefs = state.get("user_preferences", {})
            weather = state.get("weather", {})
            
            if not destination:
                return {"error": "No destination specified"}
            
            # Extract weather summary
            weather_summary = self._summarize_weather(weather)
            
            # Format verified places for the prompt
            verified_places = state.get("verified_places", [])
            verified_places_list = self._format_verified_places(verified_places)
            
            # Generate conflict instructions if there are conflicts
            conflicts = state.get("conflicts", [])
            conflict_instructions = self._format_conflict_instructions(conflicts)
            
            # Generate itinerary
            result = self.chain.invoke({
                "destination": destination,
                "duration": prefs.get("duration", 7),
                "interests": prefs.get("interests", "sightseeing"),
                "weather_summary": weather_summary,
                "budget_level": prefs.get("budget_level", "Medium"),
                "verified_places_list": verified_places_list,
                "conflict_instructions": conflict_instructions,
                "format_instructions": self.parser.get_format_instructions()
            })
            
            # Handle both dict and Pydantic model responses
            if hasattr(result, 'days'):
                # Pydantic model
                days_list = result.days
                result_destination = result.destination
                result_duration = result.duration
            elif isinstance(result, dict) and 'days' in result:
                # Dict response
                days_list = result['days']
                result_destination = result.get('destination', destination)
                result_duration = result.get('duration', prefs.get("duration", 7))
            else:
                # Fallback
                return {
                    "error": "Invalid itinerary format",
                    "agent": "itinerary",
                    "duration": time.time() - start_time
                }
            
            # Convert to dictionary format
            itinerary_dict = {}
            for day in days_list:
                if hasattr(day, 'day'):
                    # Pydantic DayPlan
                    day_num = day.day
                    itinerary_dict[f"day_{day_num}"] = {
                        "title": day.title,
                        "activities": [act.dict() if hasattr(act, 'dict') else act for act in day.activities],
                        "notes": day.notes
                    }
                elif isinstance(day, dict):
                    # Dict day
                    day_num = day.get('day', len(itinerary_dict) + 1)
                    itinerary_dict[f"day_{day_num}"] = {
                        "title": day.get('title', f"Day {day_num}"),
                        "activities": day.get('activities', []),
                        "notes": day.get('notes', '')
                    }
            
            return {
                **itinerary_dict,
                "destination": result_destination,
                "total_days": result_duration,
                "agent": "itinerary",
                "duration": time.time() - start_time
            }
        
        except Exception as e:
            print(f"❌ Error in ItineraryAgent: {e}")
            return {
                "error": str(e),
                "agent": "itinerary",
                "duration": time.time() - start_time
            }

    
    def _summarize_weather(self, weather: Dict) -> str:
        """Create a brief weather summary for the prompt."""
        if not weather or "daily" not in weather:
            return "Weather data not available"
        
        daily = weather.get("daily", [])
        good_days = sum(1 for day in daily if day.get("precipitation_prob", 0) < 30)
        rainy_days = sum(1 for day in daily if day.get("precipitation_prob", 0) > 70)
        
        summary = f"{good_days} days with good weather"
        if rainy_days > 0:
            summary += f", {rainy_days} days with rain expected"
        
        return summary
    
    def _format_verified_places(self, places: List[Dict]) -> str:
        """Format verified places list for the prompt."""
        if not places:
            return "No verified places available - use your knowledge of the destination."
        
        # Categorize places
        attractions = [p for p in places if p.get("category") == "attractions"]
        restaurants = [p for p in places if p.get("category") == "restaurants"]
        landmarks = [p for p in places if p.get("category") == "landmarks"]
        
        lines = []
        
        if attractions:
            lines.append("📍 ATTRACTIONS:")
            for p in attractions[:5]:
                rating = f"⭐{p.get('rating', 'N/A')}" if p.get('rating') else ""
                lines.append(f"  - {p.get('name')} {rating}")
        
        if restaurants:
            lines.append("🍽️ RESTAURANTS:")
            for p in restaurants[:4]:
                rating = f"⭐{p.get('rating', 'N/A')}" if p.get('rating') else ""
                lines.append(f"  - {p.get('name')} {rating}")
        
        if landmarks:
            lines.append("🏛️ LANDMARKS:")
            for p in landmarks[:3]:
                rating = f"⭐{p.get('rating', 'N/A')}" if p.get('rating') else ""
                lines.append(f"  - {p.get('name')} {rating}")
        
        return "\n".join(lines) if lines else "No verified places available."
    
    def _format_conflict_instructions(self, conflicts: List) -> str:
        """
        Format conflicts into clear instructions for the LLM to fix.
        
        Args:
            conflicts: List of Conflict objects
        
        Returns:
            Formatted conflict instructions string
        """
        if not conflicts:
            return ""
        
        instructions = ["\n**⚠️ CONFLICTS TO FIX:**"]
        
        for conflict in conflicts:
            # Extract conflict details
            if hasattr(conflict, 'description'):
                desc = conflict.description
            elif isinstance(conflict, dict):
                desc = conflict.get('description', str(conflict))
            else:
                desc = str(conflict)
            
            # Get suggested fix
            suggested_fix = ""
            if hasattr(conflict, 'suggested_fix'):
                suggested_fix = conflict.suggested_fix
            elif isinstance(conflict, dict):
                suggested_fix = conflict.get('suggested_fix', '')
            
            # Format the instruction
            instructions.append(f"  - {desc}")
            if suggested_fix:
                instructions.append(f"    → FIX: {suggested_fix}")
        
        instructions.append("\n**YOU MUST address these conflicts in your new itinerary.**")
        
        return "\n".join(instructions)
    
    def generate_itinerary(self, destination: str, duration: int, interests: str = "") -> str:
        """
        Legacy function for backward compatibility.
        
        Returns Markdown-formatted itinerary.
        """
        try:
            result = self.chain.invoke({
                "destination": destination,
                "duration": duration,
                "interests": interests or "sightseeing, culture",
                "weather_summary": "Weather data not available",
                "budget_level": "Medium",
                "format_instructions": self.parser.get_format_instructions()
            })
            
            # Format as Markdown
            md = f"# {duration}-Day Itinerary for {destination}\n\n"
            
            for day in result.days:
                md += f"## Day {day.day}: {day.title}\n\n"
                
                for activity in day.activities:
                    md += f"### {activity.time} - {activity.name}\n"
                    md += f"{activity.description}\n\n"
                    md += f"*Duration: {activity.duration}*\n\n"
                
                if day.notes:
                    md += f"**Notes:** {day.notes}\n\n"
                
                md += "---\n\n"
            
            return md
        
        except Exception as e:
            print(f"❌ Error generating itinerary: {e}")
            return f"# {duration}-Day Itinerary for {destination}\n\nError generating itinerary. Please try again."


# Legacy function for backward compatibility
def generate_itinerary_lc(destination: str, duration: int, gemini_client):
    """Legacy wrapper for backward compatibility."""
    llm = gemini_client.get_llm()
    agent = ItineraryAgent(llm)
    return agent.generate_itinerary(destination, duration)
