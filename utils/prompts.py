# utils/prompts.py
from langchain_core.prompts import ChatPromptTemplate

# Destination Agent Prompt Template
DESTINATION_PROMPT_TEMPLATE = ChatPromptTemplate.from_template("""
You are a travel destination expert. Based on the user's preferences, suggest 3 travel destinations.

User Preferences:
- Interests: {interests}
- Budget Level: {budget_level} (Low, Medium, or High)
- Travel Season: {season}

For each destination, provide:
1. The city and country name (e.g., "Paris, France")
2. A brief description of why it matches the user's interests
3. The best time to visit
4. The IATA city code (e.g., "PAR" for Paris, "ATH" for Athens, "NYC" for New York)

Return your response as a JSON list with the following structure:
[
  {{
    "destination": "City, Country",
    "description": "Brief description...",
    "best_time": "Best time to visit",
    "city_code": "IATA_CODE"
  }},
  ...
]

Only include these four fields. Use official IATA city codes (not airport codes like CDG/LAX).
If you are unsure of the code, use the most common city code (e.g., NYC for New York, TYO for Tokyo).
Do not include any other text outside the JSON.
""")

# Planner Agent Prompt Template
PLANNER_PROMPT_TEMPLATE = ChatPromptTemplate.from_template("""
You are a travel itinerary planner. Create a day-by-day itinerary for a trip to {destination} for {duration} days.

For each day, suggest:
1. Morning activities
2. Afternoon activities
3. Evening activities/dining options
4. Any must-see attractions or experiences

Format your response as a Markdown document with days as headers and activities as bullet points.
Keep the itinerary realistic, considering travel times between attractions.
Focus on the most important and unique experiences for this destination.
""")

BUDGET_PROMPT_TEMPLATE = ChatPromptTemplate.from_template("""
You are a travel budget expert. Provide a rough estimate of costs for a {duration}-day trip to {destination} for a traveler with a {budget_level} budget level.

Include estimates for:
1. Flights (round-trip from a typical major city)
2. Accommodation (per night)
3. Daily expenses (food, local transportation, attractions)

Format your response as a Markdown document with sections for each category.
IMPORTANT: Make it very clear these are rough estimates, not real-time prices.
Adjust your estimates based on the budget level ({budget_level}: Low, Medium, or High).
""")

# NEW: Semantic Conflict Check Prompt for Environmental Reasoning
ENVIRONMENTAL_CHECK_PROMPT = ChatPromptTemplate.from_template("""
You are a logic engine checking a travel itinerary for weather feasibility.

Context:
- Weather Condition: {weather_description} (Code: {weather_code})
- Day's Itinerary: {activities}

Task: Identify which activities in the list are logically BAD ideas given the weather.
- Rain/Storm/Snow should conflict with: hiking, beach, outdoor sightseeing, cycling, open-air markets, walking tours.
- Clear/Hot should NOT conflict with museums or shopping (unless extreme heat).
- "Walking tour" is a conflict during rain, but "Bus tour" might not be. Use common sense.
- Indoor activities (museums, galleries, restaurants, shopping) are generally safe.
- Consider partial outdoor activities (e.g., "visit market" could be covered).

Return a JSON object with a list of conflicts:
{{
  "conflicts": [
    {{
      "activity": "The specific activity text",
      "reason": "Why it conflicts with the weather",
      "suggested_alternative": "An indoor alternative suggestion"
    }}
  ]
}}
If no conflicts, return {{ "conflicts": [] }}.
Do not include markdown formatting in your response.
""")