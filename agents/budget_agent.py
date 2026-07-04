"""
BudgetAgent: Estimates travel costs using ReAct (Reasoning + Acting) pattern.

This agent uses the ReAct framework to reason about costs, use calculation tools,
and provide detailed budget breakdowns with justifications.
"""

from langchain_core.tools import tool
from langchain_core.prompts import PromptTemplate
from langchain_core.output_parsers import JsonOutputParser
from pydantic import BaseModel, Field
from typing import Dict, Any, List
import time


# Define calculation tools
@tool
def calculate_accommodation_cost(city: str, budget_level: str, nights: int) -> dict:
    """Calculate accommodation costs based on city and budget level.
    
    Args:
        city: Destination city name
        budget_level: Low, Medium, or High
        nights: Number of nights
    
    Returns:
        Dictionary with cost breakdown
    """
    # Average daily rates by budget level (simplified model)
    base_rates = {
        "Low": 50,
        "Medium": 120,
        "High": 300
    }
    
    # City multipliers (major cities are more expensive)
    expensive_cities = ["Paris", "London", "New York", "Tokyo", "Singapore", "Dubai"]
    moderate_cities = ["Barcelona", "Rome", "Prague", "Bangkok", "Istanbul"]
    
    multiplier = 1.0
    if any(exp_city in city for exp_city in expensive_cities):
        multiplier = 1.5
    elif any(mod_city in city for mod_city in moderate_cities):
        multiplier = 1.2
    
    daily_rate = base_rates.get(budget_level, 120) * multiplier
    total = daily_rate * nights
    
    return {
        "category": "Accommodation",
        "daily_rate": round(daily_rate, 2),
        "nights": nights,
        "total": round(total, 2),
        "reasoning": f"Based on {budget_level} budget in {city}"
    }


@tool
def calculate_food_cost(budget_level: str, days: int) -> dict:
    """Calculate food and dining costs.
    
    Args:
        budget_level: Low, Medium, or High
        days: Number of days
    
    Returns:
        Dictionary with cost breakdown
    """
    daily_food_budget = {
        "Low": 30,      # Street food, local eateries
        "Medium": 60,   # Mix of casual and mid-range
        "High": 150     # Fine dining experiences
    }
    
    daily = daily_food_budget.get(budget_level, 60)
    total = daily * days
    
    return {
        "category": "Food & Dining",
        "daily_budget": daily,
        "days": days,
        "total": round(total, 2),
        "reasoning": f"{budget_level} dining: ${daily}/day"
    }


@tool
def calculate_activity_cost(budget_level: str, days: int) -> dict:
    """Calculate activities and entertainment costs.
    
    Args:
        budget_level: Low, Medium, or High
        days: Number of days
    
    Returns:
        Dictionary with cost breakdown
    """
    daily_activity_budget = {
        "Low": 20,      # Free attractions, walking tours
        "Medium": 50,   # Museum tickets, guided tours
        "High": 150     # Premium experiences, shows
    }
    
    daily = daily_activity_budget.get(budget_level, 50)
    total = daily * days
    
    return {
        "category": "Activities & Entertainment",
        "daily_budget": daily,
        "days": days,
        "total": round(total, 2),
        "reasoning": f"{budget_level} activities: ${daily}/day"
    }


@tool
def calculate_transport_cost(city: str, days: int) -> dict:
    """Calculate local transportation costs.
    
    Args:
        city: Destination city
        days: Number of days
    
    Returns:
        Dictionary with cost breakdown
    """
    # Daily transport budget (metro, bus, occasional taxi)
    daily_transport = 15
    total = daily_transport * days
    
    return {
        "category": "Local Transportation",
        "daily_budget": daily_transport,
        "days": days,
        "total": round(total, 2),
        "reasoning": f"Public transport + occasional taxis"
    }


class BudgetBreakdown(BaseModel):
    """Pydantic model for budget breakdown."""
    accommodation: float = Field(description="Total accommodation cost")
    food: float = Field(description="Total food and dining cost")
    activities: float = Field(description="Total activities cost")
    transport: float = Field(description="Total local transport cost")
    miscellaneous: float = Field(description="Miscellaneous expenses (10% buffer)")
    total: float = Field(description="Grand total")
    currency: str = Field(default="USD", description="Currency code")


class BudgetAgent:
    """
    Budget estimation agent using calculation tools.
    
    Simplified version that uses calculation tools directly
    without AgentExecutor to avoid compatibility issues.
    """
    
    def __init__(self, llm=None):
        """
        Initialize the budget agent.
        
        Args:
            llm: Language model instance (not used in simplified version)
        """
        self.llm = llm
        self.tools = [
            calculate_accommodation_cost,
            calculate_food_cost,
            calculate_activity_cost,
            calculate_transport_cost
        ]
    
    def run(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """
        Execute the budget agent.
        
        Args:
            state: Current travel plan state
                Expected keys: selected_destination, user_preferences, itinerary
        
        Returns:
            Budget breakdown dictionary
        """
        start_time = time.time()
        
        try:
            destination = state.get("selected_destination") or state.get("destination")
            prefs = state.get("user_preferences", {})
            
            if not destination:
                return {"error": "No destination specified"}
            
            duration = prefs.get("duration", 7)
            budget_level = prefs.get("budget_level", "Medium")
            
            # Use tools directly for structured output
            accommodation = calculate_accommodation_cost.invoke({
                "city": destination,
                "budget_level": budget_level,
                "nights": duration - 1  # nights = days - 1
            })
            
            food = calculate_food_cost.invoke({
                "budget_level": budget_level,
                "days": duration
            })
            
            activities = calculate_activity_cost.invoke({
                "budget_level": budget_level,
                "days": duration
            })
            
            transport = calculate_transport_cost.invoke({
                "city": destination,
                "days": duration
            })
            
            # Calculate totals
            subtotal = (
                accommodation["total"] +
                food["total"] +
                activities["total"] +
                transport["total"]
            )
            
            # Add 10% buffer for miscellaneous
            miscellaneous = round(subtotal * 0.1, 2)
            total = round(subtotal + miscellaneous, 2)
            
            return {
                "breakdown": {
                    "accommodation": accommodation,
                    "food": food,
                    "activities": activities,
                    "transport": transport
                },
                "subtotal": round(subtotal, 2),
                "miscellaneous": miscellaneous,
                "total": total,
                "currency": "USD",
                "budget_level": budget_level,
                "agent": "budget",
                "duration": time.time() - start_time
            }
        
        except Exception as e:
            print(f"❌ Error in BudgetAgent: {e}")
            return {
                "error": str(e),
                "agent": "budget",
                "duration": time.time() - start_time
            }
    
    def estimate_budget(self, destination: str, budget_level: str, duration: int) -> str:
        """
        Legacy function for backward compatibility.
        
        Returns Markdown-formatted budget estimate.
        """
        try:
            # Calculate using tools
            accommodation = calculate_accommodation_cost.invoke({
                "city": destination,
                "budget_level": budget_level,
                "nights": duration - 1
            })
            
            food = calculate_food_cost.invoke({
                "budget_level": budget_level,
                "days": duration
            })
            
            activities = calculate_activity_cost.invoke({
                "budget_level": budget_level,
                "days": duration
            })
            
            transport = calculate_transport_cost.invoke({
                "city": destination,
                "days": duration
            })
            
            subtotal = (
                accommodation["total"] +
                food["total"] +
                activities["total"] +
                transport["total"]
            )
            
            miscellaneous = round(subtotal * 0.1, 2)
            total = round(subtotal + miscellaneous, 2)
            
            # Format as Markdown
            md = f"# Budget Estimate for {destination} ({budget_level} Budget)\n\n"
            md += f"**Duration:** {duration} days\n\n"
            md += "## Breakdown\n\n"
            
            md += f"### 🏨 Accommodation\n"
            md += f"- ${accommodation['daily_rate']}/night × {accommodation['nights']} nights\n"
            md += f"- **Total:** ${accommodation['total']}\n\n"
            
            md += f"### 🍽️ Food & Dining\n"
            md += f"- ${food['daily_budget']}/day × {food['days']} days\n"
            md += f"- **Total:** ${food['total']}\n\n"
            
            md += f"### 🎭 Activities & Entertainment\n"
            md += f"- ${activities['daily_budget']}/day × {activities['days']} days\n"
            md += f"- **Total:** ${activities['total']}\n\n"
            
            md += f"### 🚇 Local Transportation\n"
            md += f"- ${transport['daily_budget']}/day × {transport['days']} days\n"
            md += f"- **Total:** ${transport['total']}\n\n"
            
            md += f"### 💰 Miscellaneous (10% buffer)\n"
            md += f"- **Total:** ${miscellaneous}\n\n"
            
            md += "---\n\n"
            md += f"## 💵 Grand Total: ${total} USD\n"
            
            return md
        
        except Exception as e:
            print(f"❌ Error estimating budget: {e}")
            return f"# Budget Estimate for {destination}\n\nError calculating budget. Please try again."


# Legacy function for backward compatibility
def estimate_budget_lc(destination: str, budget_level: str, duration: int, gemini_client):
    """Legacy wrapper for backward compatibility."""
    llm = gemini_client.get_llm()
    agent = BudgetAgent(llm)
    return agent.estimate_budget(destination, budget_level, duration)
