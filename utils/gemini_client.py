import google.generativeai as genai
from langchain_google_genai import ChatGoogleGenerativeAI
from typing import Dict, Any, Optional
from langchain_core.output_parsers import JsonOutputParser

class GeminiClient:
    """Centralized client for Gemini API interactions."""
    
    def __init__(self, api_key: str, model_name: str = "gemini-2.0-flash"):
        """Initialize the Gemini client.
        
        Args:
            api_key: Google API key for Gemini
            model_name: Model to use (default: gemini-2.0-flash)
        """
        self.api_key = api_key
        self.model_name = model_name
        self._setup_client()
        
    def _setup_client(self):
        """Configure the Gemini API client."""
        genai.configure(api_key=self.api_key)
        # Use the model name with 'models/' prefix for newer versions
        model_to_use = self.model_name
        if not model_to_use.startswith('models/'):
            model_to_use = f"models/{model_to_use}"
        
        self.llm = ChatGoogleGenerativeAI(
            model=self.model_name,
            google_api_key=self.api_key,
            temperature=0.7,
        )
    
    def get_llm(self) -> ChatGoogleGenerativeAI:
        """Get the configured LangChain LLM instance.
        
        Returns:
            Configured ChatGoogleGenerativeAI instance
        """
        return self.llm
    
    def generate_text(self, prompt: str) -> str:
        """Generate text using the Gemini model directly.
        
        Args:
            prompt: Text prompt to send to the model
            
        Returns:
            Generated text response
        """
        try:
            response = self.llm.invoke(prompt)
            return response.content
        except Exception as e:
            print(f"Error generating text: {e}")
            return ""  # Return empty string instead of error message
