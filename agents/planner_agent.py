from utils.prompts import PLANNER_PROMPT_TEMPLATE
from utils.gemini_client import GeminiClient
from langchain_core.output_parsers import StrOutputParser


def generate_itinerary_lc(destination: str, duration: int, gemini_client: GeminiClient):
    """
    Generate a day-by-day itinerary for a destination using LangChain.
    
    Args:
        destination: Name of the destination
        duration: Trip duration in days
        gemini_client: Initialized GeminiClient instance
        
    Returns:
        Markdown-formatted itinerary
    """
    try:
        # Get the LLM from the client
        llm = gemini_client.get_llm()
        
        # Create the chain
        chain = PLANNER_PROMPT_TEMPLATE | llm | StrOutputParser()
        
        # Execute the chain
        result = chain.invoke({
            "destination": destination,
            "duration": duration
        })
        
        return result
    except Exception as e:
        print(f"Error generating itinerary: {e}")
        # Return a fallback response
        return f"# {duration}-Day Itinerary for {destination}\n\n" + \
               "Sorry, we couldn't generate a detailed itinerary at this time. " + \
               "Please try again later."
