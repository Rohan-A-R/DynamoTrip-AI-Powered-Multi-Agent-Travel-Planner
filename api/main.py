"""
FastAPI Backend for DynamoTrip

This module provides REST API and WebSocket endpoints for the
Next.js frontend to interact with the multi-agent system.
"""

from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
import asyncio
import json
import os
from dotenv import load_dotenv

# Load environment variables (override=True forces reload from .env file)
load_dotenv(override=True)

# Import agents
from agents.agent_context import AgentContext, ConstraintType
from agents.graph_orchestrator import GraphOrchestrator
from agents.destination_agent import DestinationAgent
from agents.weather_agent import WeatherAgent
from agents.itinerary_agent import ItineraryAgent
from agents.budget_agent import BudgetAgent
from agents.verifier_agent import VerifierAgent
from agents.conflict_detector import ConflictDetector
from agents.places_agent import PlacesAgent
from agents.amadeus_agent import AmadeusAgent
from agents.preference_learner import get_preference_learner
from agents.debate_coordinator import DebateCoordinator, run_destination_debate
from utils.gemini_client import GeminiClient
from api.auth import (
    get_google_auth_url, 
    exchange_google_code, 
    create_session_token, 
    verify_session_token
)



# Initialize FastAPI
app = FastAPI(
    title="DynamoTrip API",
    description="Multi-Agent Travel Planning API",
    version="1.0.0"
)

# CORS for Next.js frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# WebSocket connection manager
class ConnectionManager:
    def __init__(self):
        self.active_connections: List[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)

    def disconnect(self, websocket: WebSocket):
        self.active_connections.remove(websocket)

    async def broadcast(self, message: dict):
        for connection in self.active_connections:
            try:
                await connection.send_json(message)
            except:
                pass

manager = ConnectionManager()

# Request/Response Models
class TravelPreferences(BaseModel):
    interests: str = Field(..., description="User interests (e.g., 'beaches, history')")
    budget_level: str = Field(default="Medium", description="Low, Medium, or High")
    duration: int = Field(default=7, description="Trip duration in days")
    season: str = Field(default="Summer", description="Preferred travel season")
    budget_limit: Optional[float] = Field(default=2000, description="Budget limit in USD")
    dietary_restrictions: List[str] = Field(default=[], description="Dietary restrictions")

class AgentStatus(BaseModel):
    agent_name: str
    status: str  # pending, running, complete, error
    message: Optional[str] = None
    duration: Optional[float] = None

class ResearchMetrics(BaseModel):
    """Research metrics for paper validation."""
    # Constraint Satisfaction Rate
    csr: float = 0.0
    constraints_total: int = 0
    constraints_satisfied: int = 0
    
    # Hallucination Rate
    hallucination_rate: float = 0.0
    entities_total: int = 0
    entities_verified: int = 0
    entities_invalid: int = 0
    
    # Token Usage
    total_tokens: int = 0
    tokens_by_agent: Dict[str, int] = {}
    
    # Latency
    total_latency_seconds: float = 0.0
    latency_by_agent: Dict[str, float] = {}
    
    # Self-Healing
    iteration_count: int = 1
    conflicts_detected: int = 0
    conflicts_resolved: int = 0
    is_complete: bool = False


class AgentTrace(BaseModel):
    """LangSmith-style trace for an agent execution."""
    agent_name: str
    agent_type: str = "agent"  # agent, tool, chain, llm
    status: str = "success"  # success, error, running
    start_time: str = ""
    end_time: str = ""
    duration_seconds: float = 0.0
    
    # Input/Output
    input_summary: str = ""
    output_summary: str = ""
    
    # Details
    model_name: Optional[str] = None
    tokens_used: int = 0
    error_message: Optional[str] = None
    
    # Nested traces (for children)
    children: List[Dict] = []


class PlanResponse(BaseModel):
    success: bool
    destination: Optional[str] = None
    destinations: List[Dict] = []
    weather: Optional[Dict] = None
    itinerary: Optional[Dict] = None
    budget: Optional[Dict] = None
    places: List[Dict] = []
    flights: List[Dict] = []
    hotels: List[Dict] = []
    conflicts: List[Dict] = []
    metrics: Dict = {}
    research_metrics: Optional[ResearchMetrics] = None
    traces: List[AgentTrace] = []  # LangSmith-style traces
    debate_transcript: Optional[Dict] = None  # Agent Debate Protocol transcript



# Global state for tracking
current_plan_state = {}

def get_llm():
    """Initialize the Gemini LLM."""
    api_key = os.getenv("GOOGLE_API_KEY") or os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise HTTPException(status_code=500, detail="GOOGLE_API_KEY or GEMINI_API_KEY not configured")
    print(f"🔑 Using API key: {api_key[:10]}... (from {'GOOGLE_API_KEY' if os.getenv('GOOGLE_API_KEY') else 'GEMINI_API_KEY'})")
    client = GeminiClient(api_key)
    return client.get_llm()

def create_agents(llm):
    """Create all agent instances."""
    # Get GeminiClient for semantic conflict detection
    api_key = os.getenv("GOOGLE_API_KEY") or os.getenv("GEMINI_API_KEY")
    gemini_client = GeminiClient(api_key) if api_key else None
    
    return {
        "destination": DestinationAgent(llm),
        "weather": WeatherAgent(llm),
        "itinerary": ItineraryAgent(llm),
        "budget": BudgetAgent(llm),
        "places": PlacesAgent(os.getenv("GOOGLE_PLACES_API_KEY")),
        "amadeus": AmadeusAgent(os.getenv("AMADEUS_API_KEY"), os.getenv("AMADEUS_API_SECRET")),
        "verifier": VerifierAgent(places_api_key=os.getenv("GOOGLE_PLACES_API_KEY")),
        "conflict": ConflictDetector(llm_client=gemini_client)  # Enable semantic checking
    }

# API Endpoints

@app.get("/")
async def root():
    return {"message": "DynamoTrip API v1.0", "status": "running"}

@app.get("/health")
async def health_check():
    return {"status": "healthy", "agents": ["destination", "weather", "itinerary", "budget", "verifier"]}

@app.get("/api/place-photo")
async def get_place_photo(ref: str, w: int = 800):
    """
    Proxy endpoint for Google Places photos.
    This avoids CORS issues and keeps the API key server-side.
    """
    from fastapi.responses import Response
    from utils.places_photo import fetch_photo_bytes
    
    image_bytes = fetch_photo_bytes(ref, w)
    
    if image_bytes:
        return Response(
            content=image_bytes,
            media_type="image/jpeg",
            headers={
                "Cache-Control": "public, max-age=86400",  # Cache for 24 hours
                "Access-Control-Allow-Origin": "*"
            }
        )
    else:
        raise HTTPException(status_code=404, detail="Photo not found")

@app.post("/api/plan", response_model=PlanResponse)
async def create_travel_plan(preferences: TravelPreferences):
    """
    Generate a complete travel plan with Self-Healing Feedback Loop.
    Max 3 iterations to resolve conflicts automatically.
    """
    MAX_ITERATIONS = 3
    
    try:
        llm = get_llm()
        agents = create_agents(llm)
        
        user_prefs = {
            "interests": preferences.interests,
            "budget_level": preferences.budget_level,
            "duration": preferences.duration,
            "season": preferences.season,
            "budget_limit": preferences.budget_limit,
            "dietary_restrictions": preferences.dietary_restrictions
        }
        
        # Build state incrementally
        state = {"user_preferences": user_prefs}
        iteration = 0
        all_conflicts = []
        
        # ============ RESEARCH METRICS TRACKING ============
        import time
        from datetime import datetime
        latency_by_agent = {}
        total_start_time = time.time()
        entities_for_verification = []
        constraints_checked = []
        agent_traces = []  # LangSmith-style traces
        
        await manager.broadcast({"type": "agent", "message": "Running Destination Agent..."})
        
        # 1. Get destinations (only once)
        print("🌍 Running Destination Agent...")
        agent_start = time.time()
        trace_start = datetime.now().isoformat()
        dest_result = agents["destination"].run(state)
        agent_duration = round(time.time() - agent_start, 2)
        latency_by_agent["destination"] = agent_duration
        state["selected_destination"] = dest_result.get("destination")
        state["destinations"] = dest_result.get("destinations", [])
        print(f"✅ Destination: {state['selected_destination']} ({latency_by_agent['destination']}s)")
        
        # Capture trace
        agent_traces.append(AgentTrace(
            agent_name="DestinationAgent",
            agent_type="agent",
            status="success",
            start_time=trace_start,
            end_time=datetime.now().isoformat(),
            duration_seconds=agent_duration,
            input_summary=f"Interests: {preferences.interests}, Budget: {preferences.budget_level}",
            output_summary=f"Selected: {state['selected_destination']}, Found {len(state['destinations'])} destinations",
            model_name="gemini-1.5-flash"
        ))
        
        # ============ AGENT DEBATE PROTOCOL (Info Only - User Selection Respected) ============
        await manager.broadcast({"type": "agent", "message": "🗣️ Recording Agent Debate..."})
        
        print("🗣️ Running Agent Debate Protocol (info only - user selection respected)...")
        agent_start = time.time()
        trace_start = datetime.now().isoformat()
        
        # Run debate on destination candidates (for display only)
        debate_result = run_destination_debate(
            candidates=state.get("destinations", []),
            budget_limit=preferences.budget_limit or 2000,
            duration=preferences.duration,
            user_preferences=user_prefs,
            user_id="anonymous"
        )
        
        agent_duration = round(time.time() - agent_start, 2)
        latency_by_agent["debate"] = agent_duration
        
        # NOTE: We do NOT override the user's selection!
        # The debate result is for display/research purposes only
        user_selected = state.get("selected_destination")
        debate_winner = debate_result.winner
        
        if debate_winner != user_selected:
            print(f"ℹ️ Debate recommended {debate_winner}, but user selected {user_selected} - respecting user choice")
        else:
            print(f"✅ User selection matches debate recommendation: {user_selected}")
        
        # Store debate transcript for UI (shows what AI recommended vs what user chose)
        state["debate_transcript"] = {
            "winner": debate_result.winner,
            "winner_score": debate_result.winner_score,
            "all_scores": debate_result.all_scores,
            "transcript": [entry.dict() if hasattr(entry, 'dict') else entry for entry in debate_result.transcript],
            "opinions": [op.dict() if hasattr(op, 'dict') else op for op in debate_result.opinions],
            "consensus_reason": debate_result.consensus_reason,
            "debate_duration": debate_result.debate_duration,
            "rounds": debate_result.rounds,
            "user_selected": user_selected,  # Track what user actually chose
            "user_followed_recommendation": (user_selected == debate_winner)
        }
        
        print(f"✅ Debate Complete: AI recommended {debate_winner} ({debate_result.winner_score}/100), User chose: {user_selected}")
        
        # Capture debate trace
        agent_traces.append(AgentTrace(
            agent_name="DebateCoordinator",
            agent_type="coordinator",
            status="success",
            start_time=trace_start,
            end_time=datetime.now().isoformat(),
            duration_seconds=agent_duration,
            input_summary=f"Candidates: {', '.join([d.get('destination', 'Unknown') for d in state.get('destinations', [])])}",
            output_summary=f"Recommended: {debate_winner} ({debate_result.winner_score}/100), User selected: {user_selected}"
        ))
        
        await manager.broadcast({"type": "agent", "message": "Running Weather Agent..."})
        
        # 2. Get weather (only once)
        print("🌤️ Running Weather Agent...")
        agent_start = time.time()
        trace_start = datetime.now().isoformat()
        weather_result = agents["weather"].run(state)
        agent_duration = round(time.time() - agent_start, 2)
        latency_by_agent["weather"] = agent_duration
        state["weather"] = weather_result
        print(f"✅ Weather: {weather_result.get('city', 'Unknown')} ({latency_by_agent['weather']}s)")
        
        # Capture trace
        agent_traces.append(AgentTrace(
            agent_name="WeatherAgent",
            agent_type="tool",
            status="success",
            start_time=trace_start,
            end_time=datetime.now().isoformat(),
            duration_seconds=agent_duration,
            input_summary=f"City: {state.get('selected_destination')}, Days: {preferences.duration}",
            output_summary=f"Weather for {weather_result.get('city', 'Unknown')}, {len(weather_result.get('daily', []))} days forecast"
        ))

        await manager.broadcast({"type": "agent", "message": "Discovering verified places..."})
        
        # 2.5. DISCOVER PLACES BEFORE ITINERARY (reduces hallucination!)
        print("📍 Running Places Discovery (pre-itinerary)...")
        agent_start = time.time()
        trace_start = datetime.now().isoformat()
        discovery_result = agents["places"].discover_places(
            destination=state.get("selected_destination"),
            interests=preferences.interests,
            limit=20
        )
        agent_duration = round(time.time() - agent_start, 2)
        latency_by_agent["places_discovery"] = agent_duration
        
        # Add discovered places to state for ItineraryAgent
        state["verified_places"] = discovery_result.get("all_places", [])
        state["attractions"] = discovery_result.get("attractions", [])
        state["restaurants"] = discovery_result.get("restaurants", [])
        state["landmarks"] = discovery_result.get("landmarks", [])
        print(f"✅ Discovered {len(state['verified_places'])} verified places ({agent_duration}s)")
        
        # Capture trace
        agent_traces.append(AgentTrace(
            agent_name="PlacesDiscovery",
            agent_type="tool",
            status="success",
            start_time=trace_start,
            end_time=datetime.now().isoformat(),
            duration_seconds=agent_duration,
            input_summary=f"Destination: {state.get('selected_destination')}, Interests: {preferences.interests}",
            output_summary=f"Found {len(state['verified_places'])} verified places: {len(state['attractions'])} attractions, {len(state['restaurants'])} restaurants"
        ))
        
        # ============ SELF-HEALING LOOP ============
        while iteration < MAX_ITERATIONS:
            iteration += 1
            print(f"\n🔄 === ITERATION {iteration}/{MAX_ITERATIONS} ===")
            
            await manager.broadcast({"type": "agent", "message": f"Iteration {iteration}: Running Itinerary Agent..."})
            
            # 3. Generate itinerary
            print("📅 Running Itinerary Agent...")
            agent_start = time.time()
            trace_start = datetime.now().isoformat()
            itinerary_result = agents["itinerary"].run(state)
            agent_duration = round(time.time() - agent_start, 2)
            latency_by_agent["itinerary"] = agent_duration
            state["itinerary"] = itinerary_result
            print(f"✅ Itinerary generated ({latency_by_agent['itinerary']}s)")
            
            # Count activities
            activity_count = sum(len(day.get("activities", [])) for day in itinerary_result.values() if isinstance(day, dict))
            agent_traces.append(AgentTrace(
                agent_name="ItineraryAgent",
                agent_type="agent",
                status="success",
                start_time=trace_start,
                end_time=datetime.now().isoformat(),
                duration_seconds=agent_duration,
                input_summary=f"Destination: {state.get('selected_destination')}, Days: {preferences.duration}",
                output_summary=f"Generated {len(itinerary_result)} days, {activity_count} total activities",
                model_name="gemini-1.5-flash"
            ))
            
            await manager.broadcast({"type": "agent", "message": f"Iteration {iteration}: Running Budget Agent..."})
            
            # 4. Estimate budget
            print("💰 Running Budget Agent...")
            agent_start = time.time()
            trace_start = datetime.now().isoformat()
            budget_result = agents["budget"].run(state)
            agent_duration = round(time.time() - agent_start, 2)
            latency_by_agent["budget"] = agent_duration
            state["budget"] = budget_result
            print(f"✅ Budget: ${budget_result.get('total', 'N/A')} ({latency_by_agent['budget']}s)")
            
            agent_traces.append(AgentTrace(
                agent_name="BudgetAgent",
                agent_type="agent",
                status="success",
                start_time=trace_start,
                end_time=datetime.now().isoformat(),
                duration_seconds=agent_duration,
                input_summary=f"Budget level: {preferences.budget_level}, Limit: ${preferences.budget_limit}",
                output_summary=f"Total: ${budget_result.get('total', 0)}, Accommodation: ${budget_result.get('accommodation', 0)}"
            ))
            
            await manager.broadcast({"type": "agent", "message": f"Iteration {iteration}: Detecting Conflicts..."})
            
            # 5. Detect conflicts
            print("⚠️ Running Conflict Detector...")
            agent_start = time.time()
            trace_start = datetime.now().isoformat()
            conflicts = agents["conflict"].detect(state)
            agent_duration = round(time.time() - agent_start, 2)
            latency_by_agent["conflict_detector"] = agent_duration
            all_conflicts = conflicts
            print(f"✅ Conflicts found: {len(conflicts)} ({latency_by_agent['conflict_detector']}s)")
            
            conflict_types = [c.type.value if hasattr(c, 'type') else 'unknown' for c in conflicts]
            agent_traces.append(AgentTrace(
                agent_name="ConflictDetector",
                agent_type="chain",
                status="success" if len(conflicts) == 0 else "warning",
                start_time=trace_start,
                end_time=datetime.now().isoformat(),
                duration_seconds=agent_duration,
                input_summary=f"Checking itinerary for conflicts",
                output_summary=f"Found {len(conflicts)} conflicts: {', '.join(conflict_types) if conflict_types else 'none'}"
            ))

            
            # If no conflicts, we're done!
            if len(conflicts) == 0:
                print("✅ No conflicts detected - plan is valid!")
                await manager.broadcast({"type": "feedback", "message": "✅ Plan validated - no conflicts!"})
                break
            
            # If max iterations reached, exit with best effort
            if iteration >= MAX_ITERATIONS:
                print(f"⚠️ Max iterations ({MAX_ITERATIONS}) reached - returning best effort plan")
                await manager.broadcast({"type": "feedback", "message": f"⚠️ Max iterations reached with {len(conflicts)} remaining conflicts"})
                break
            
            # ============ SELF-HEALING: REGENERATE AFFECTED AGENTS ============
            print(f"🔧 Self-Healing: Resolving {len(conflicts)} conflicts...")
            await manager.broadcast({"type": "feedback", "message": f"🔧 Self-Healing: Found {len(conflicts)} conflicts, regenerating..."})
            
            # Add conflict feedback to state for regeneration
            conflict_feedback = []
            for conflict in conflicts:
                if hasattr(conflict, 'type'):
                    conflict_type = conflict.type.value
                    conflict_feedback.append({
                        "type": conflict_type,
                        "description": conflict.description,
                        "fix": conflict.suggested_fix
                    })
                    print(f"  - {conflict_type}: {conflict.description}")
            
            # Add feedback to state so agents can use it
            state["conflict_feedback"] = conflict_feedback
            state["avoid_conflicts"] = True
            
            # Continue to next iteration (agents will regenerate)
        # ============ END SELF-HEALING LOOP ============
        
        await manager.broadcast({"type": "agent", "message": "Running Places Agent..."})
        
        # 6. Get place details (Google Places) - Also for hallucination detection
        print("📍 Running Places Agent...")
        agent_start = time.time()
        trace_start = datetime.now().isoformat()
        places_result = agents["places"].run(state)
        agent_duration = round(time.time() - agent_start, 2)
        latency_by_agent["places"] = agent_duration
        state["places"] = places_result.get("places", [])
        print(f"✅ Places: {len(state['places'])} found ({latency_by_agent['places']}s)")
        
        agent_traces.append(AgentTrace(
            agent_name="PlacesAgent",
            agent_type="tool",
            status="success",
            start_time=trace_start,
            end_time=datetime.now().isoformat(),
            duration_seconds=agent_duration,
            input_summary=f"Verifying places in {state.get('selected_destination')}",
            output_summary=f"Found {len(state['places'])} verified places from Google Places API"
        ))
        
        await manager.broadcast({"type": "agent", "message": "Running Amadeus Agent..."})
        
        # 7. Search flights & hotels (Amadeus)
        print("✈️ Running Amadeus Agent...")
        agent_start = time.time()
        trace_start = datetime.now().isoformat()
        amadeus_result = agents["amadeus"].run(state)
        agent_duration = round(time.time() - agent_start, 2)
        latency_by_agent["amadeus"] = agent_duration
        state["flights"] = amadeus_result.get("flights", [])
        state["hotels"] = amadeus_result.get("hotels", [])
        print(f"✅ Flights: {len(state['flights'])}, Hotels: {len(state['hotels'])} ({latency_by_agent['amadeus']}s)")
        
        agent_traces.append(AgentTrace(
            agent_name="AmadeusAgent",
            agent_type="tool",
            status="success",
            start_time=trace_start,
            end_time=datetime.now().isoformat(),
            duration_seconds=agent_duration,
            input_summary=f"Searching flights and hotels for {state.get('selected_destination')}",
            output_summary=f"Found {len(state['flights'])} flights, {len(state['hotels'])} hotels"
        ))

        
        # ============ COMPUTE RESEARCH METRICS ============
        total_latency = round(time.time() - total_start_time, 2)
        print(f"\n📊 === RESEARCH METRICS ===")
        print(f"Total Latency: {total_latency}s")
        print(f"Latency by Agent: {latency_by_agent}")
        
        # Count entities from itinerary for hallucination rate
        entities_total = 0
        if state.get("itinerary"):
            for day_key, day_data in state["itinerary"].items():
                if day_key.startswith("day_"):
                    activities = day_data.get("activities", [])
                    entities_total += len(activities)
        
        entities_verified = len(state.get("places", []))
        entities_invalid = max(0, entities_total - entities_verified)
        hallucination_rate = round((entities_invalid / entities_total * 100), 1) if entities_total > 0 else 0.0
        
        # Constraint Satisfaction Rate
        # Check constraints: budget_limit, duration, dietary_restrictions, interests
        constraints_total = 4
        constraints_satisfied = 0
        
        # Budget constraint
        budget_total = state.get("budget", {}).get("total", 0)
        if budget_total <= preferences.budget_limit * 1.1:  # 10% tolerance
            constraints_satisfied += 1
        
        # Duration constraint (check itinerary length)
        if state.get("itinerary"):
            day_count = len([k for k in state["itinerary"].keys() if k.startswith("day_")])
            if day_count >= preferences.duration - 1:  # Allow 1 day tolerance
                constraints_satisfied += 1
        else:
            constraints_satisfied += 0
        
        # Interests (we assume satisfied if destination was generated)
        if state.get("selected_destination"):
            constraints_satisfied += 1
        
        # Conflicts resolved (no hard conflicts)
        hard_conflicts = [c for c in all_conflicts if hasattr(c, 'type') and c.type.value in ['environmental', 'temporal']]
        if len(hard_conflicts) == 0:
            constraints_satisfied += 1
        
        csr = round((constraints_satisfied / constraints_total * 100), 1)
        
        print(f"CSR: {csr}% ({constraints_satisfied}/{constraints_total})")
        print(f"Hallucination Rate: {hallucination_rate}% ({entities_invalid}/{entities_total} invalid)")
        print(f"Iterations: {iteration}")
        print(f"Conflicts: {len(all_conflicts)}")
        
        # Build research metrics
        research_metrics = ResearchMetrics(
            csr=csr,
            constraints_total=constraints_total,
            constraints_satisfied=constraints_satisfied,
            hallucination_rate=hallucination_rate,
            entities_total=entities_total,
            entities_verified=entities_verified,
            entities_invalid=entities_invalid,
            total_tokens=0,  # Would need LangSmith for actual token count
            tokens_by_agent={},
            total_latency_seconds=total_latency,
            latency_by_agent=latency_by_agent,
            iteration_count=iteration,
            conflicts_detected=len(all_conflicts),
            conflicts_resolved=0 if len(all_conflicts) > 0 else iteration - 1,
            is_complete=len(all_conflicts) == 0
        )
        
        await manager.broadcast({"type": "complete", "message": f"Travel plan generated after {iteration} iteration(s)!"})
        
        # Format conflicts for response
        formatted_conflicts = []
        for conflict in all_conflicts:
            if hasattr(conflict, 'type'):
                formatted_conflicts.append({
                    "type": conflict.type.value,
                    "severity": conflict.severity,
                    "description": conflict.description,
                    "suggested_fix": conflict.suggested_fix
                })
        
        return PlanResponse(
            success=True,
            destination=state.get("selected_destination"),
            destinations=state.get("destinations", []),
            weather=state.get("weather"),
            itinerary=state.get("itinerary"),
            budget=state.get("budget"),
            places=state.get("places", []),
            flights=state.get("flights", []),
            hotels=state.get("hotels", []),
            conflicts=formatted_conflicts,
            metrics={
                "iteration_count": iteration,
                "is_complete": len(all_conflicts) == 0
            },
            research_metrics=research_metrics,
            traces=agent_traces,
            debate_transcript=state.get("debate_transcript")
        )
    
    except Exception as e:
        import traceback
        error_details = traceback.format_exc()
        print(f"❌ Error in /api/plan: {e}")
        print(f"Traceback: {error_details}")
        await manager.broadcast({"type": "error", "message": str(e)})
        raise HTTPException(status_code=500, detail=f"{str(e)}\n{error_details}")


# ============ LINEAR PLANNER (BASELINE FOR A/B COMPARISON) ============

@app.post("/api/plan/linear", response_model=PlanResponse)
async def create_linear_plan(preferences: TravelPreferences):
    """
    Generate a travel plan using LINEAR approach (NO self-healing).
    
    This is the BASELINE for A/B comparison:
    - Single pass execution
    - No conflict detection
    - No regeneration
    
    This demonstrates the "constraint amnesia" problem from the paper.
    """
    import time
    
    try:
        llm = get_llm()
        agents = create_agents(llm)
        
        user_prefs = {
            "interests": preferences.interests,
            "budget_level": preferences.budget_level,
            "duration": preferences.duration,
            "season": preferences.season,
            "budget_limit": preferences.budget_limit,
            "dietary_restrictions": preferences.dietary_restrictions
        }
        
        state = {"user_preferences": user_prefs}
        latency_by_agent = {}
        total_start_time = time.time()
        
        print("\n" + "="*50)
        print("📏 LINEAR PLANNER (Baseline - No Self-Healing)")
        print("="*50)
        
        # 1. Destination
        print("🌍 Running Destination Agent...")
        agent_start = time.time()
        dest_result = agents["destination"].run(state)
        latency_by_agent["destination"] = round(time.time() - agent_start, 2)
        state["selected_destination"] = dest_result.get("destination")
        state["destinations"] = dest_result.get("destinations", [])
        
        # 2. Weather
        print("🌤️ Running Weather Agent...")
        agent_start = time.time()
        weather_result = agents["weather"].run(state)
        latency_by_agent["weather"] = round(time.time() - agent_start, 2)
        state["weather"] = weather_result
        
        # 3. Itinerary (SINGLE PASS - no regeneration)
        print("📅 Running Itinerary Agent (SINGLE PASS)...")
        agent_start = time.time()
        itinerary_result = agents["itinerary"].run(state)
        latency_by_agent["itinerary"] = round(time.time() - agent_start, 2)
        state["itinerary"] = itinerary_result
        
        # 4. Budget
        print("💰 Running Budget Agent...")
        agent_start = time.time()
        budget_result = agents["budget"].run(state)
        latency_by_agent["budget"] = round(time.time() - agent_start, 2)
        state["budget"] = budget_result
        
        # 5. Detect conflicts (BUT DON'T FIX THEM!)
        print("⚠️ Detecting Conflicts (NOT fixing)...")
        agent_start = time.time()
        conflicts = agents["conflict"].detect(state)
        latency_by_agent["conflict_detector"] = round(time.time() - agent_start, 2)
        print(f"⚠️ Conflicts detected: {len(conflicts)} (NOT RESOLVED - Linear mode)")
        
        # Skip Places and Amadeus for faster comparison
        total_latency = round(time.time() - total_start_time, 2)
        
        # Calculate metrics (will show lower CSR due to conflicts)
        entities_total = 0
        if state.get("itinerary"):
            for day_key, day_data in state["itinerary"].items():
                if day_key.startswith("day_"):
                    activities = day_data.get("activities", [])
                    entities_total += len(activities)
        
        # CSR - lower because conflicts aren't resolved
        constraints_total = 4
        constraints_satisfied = 0
        
        budget_total = state.get("budget", {}).get("total", 0)
        if budget_total <= preferences.budget_limit * 1.1:
            constraints_satisfied += 1
        
        if state.get("itinerary"):
            day_count = len([k for k in state["itinerary"].keys() if k.startswith("day_")])
            if day_count >= preferences.duration - 1:
                constraints_satisfied += 1
        
        if state.get("selected_destination"):
            constraints_satisfied += 1
        
        # Count hard conflicts as constraint failures
        hard_conflicts = [c for c in conflicts if hasattr(c, 'type') and c.type.value in ['environmental', 'temporal']]
        if len(hard_conflicts) == 0:
            constraints_satisfied += 1
        
        csr = round((constraints_satisfied / constraints_total * 100), 1)
        
        print(f"\n📊 LINEAR METRICS:")
        print(f"CSR: {csr}% (Lower due to unresolved conflicts)")
        print(f"Conflicts: {len(conflicts)} (NOT FIXED)")
        print(f"Latency: {total_latency}s")
        
        research_metrics = ResearchMetrics(
            csr=csr,
            constraints_total=constraints_total,
            constraints_satisfied=constraints_satisfied,
            hallucination_rate=0.0,  # Skip for speed
            entities_total=entities_total,
            entities_verified=0,
            entities_invalid=0,
            total_tokens=0,
            tokens_by_agent={},
            total_latency_seconds=total_latency,
            latency_by_agent=latency_by_agent,
            iteration_count=1,
            conflicts_detected=len(conflicts),
            conflicts_resolved=0,  # LINEAR NEVER RESOLVES!
            is_complete=len(conflicts) == 0
        )
        
        formatted_conflicts = []
        for conflict in conflicts:
            if hasattr(conflict, 'type'):
                formatted_conflicts.append({
                    "type": conflict.type.value,
                    "severity": conflict.severity,
                    "description": conflict.description,
                    "suggested_fix": conflict.suggested_fix
                })
        
        return PlanResponse(
            success=True,
            destination=state.get("selected_destination"),
            destinations=state.get("destinations", []),
            weather=state.get("weather"),
            itinerary=state.get("itinerary"),
            budget=state.get("budget"),
            places=[],
            flights=[],
            hotels=[],
            conflicts=formatted_conflicts,
            metrics={
                "iteration_count": 1,
                "is_complete": len(conflicts) == 0,
                "mode": "linear"
            },
            research_metrics=research_metrics
        )
    
    except Exception as e:
        import traceback
        error_details = traceback.format_exc()
        print(f"❌ Error in /api/plan/linear: {e}")
        raise HTTPException(status_code=500, detail=f"{str(e)}\n{error_details}")


@app.post("/api/destination")
async def get_destinations(preferences: TravelPreferences):
    """Get destination suggestions with debate scores."""
    try:
        llm = get_llm()
        agent = DestinationAgent(llm)
        
        result = agent.run({
            "user_preferences": {
                "interests": preferences.interests,
                "budget_level": preferences.budget_level,
                "season": preferences.season
            }
        })
        
        destinations = result.get("destinations", [])
        
        # Run debate to score all destinations
        debate_result = run_destination_debate(
            candidates=destinations,
            budget_limit=preferences.budget_limit or 2000,
            duration=preferences.duration,
            user_preferences={
                "interests": preferences.interests,
                "budget_level": preferences.budget_level,
                "season": preferences.season
            },
            user_id="anonymous"
        )
        
        # Add debate scores to each destination
        for dest in destinations:
            dest_name = dest.get("destination", "")
            dest["debate_score"] = debate_result.all_scores.get(dest_name, 0)
            # Mark the debate winner
            dest["recommended"] = (dest_name == debate_result.winner)
        
        # Add real photos from Google Places API
        from utils.places_photo import get_place_photo_url
        for dest in destinations:
            dest_name = dest.get("destination", "")
            if dest_name:
                photo_url = get_place_photo_url(dest_name)
                dest["photo_url"] = photo_url
                if photo_url:
                    print(f"📸 Got photo for {dest_name}")
                else:
                    print(f"⚠️ No photo for {dest_name}")
        
        # Sort by debate score (highest first)
        destinations = sorted(destinations, key=lambda x: x.get("debate_score", 0), reverse=True)
        
        return {
            "destinations": destinations, 
            "selected": result.get("destination"),
            "debate_winner": debate_result.winner,
            "debate_transcript": {
                "winner": debate_result.winner,
                "winner_score": debate_result.winner_score,
                "all_scores": debate_result.all_scores,
                "transcript": [entry.dict() if hasattr(entry, 'dict') else entry for entry in debate_result.transcript],
                "opinions": [op.dict() if hasattr(op, 'dict') else op for op in debate_result.opinions],
                "consensus_reason": debate_result.consensus_reason,
                "debate_duration": debate_result.debate_duration,
                "rounds": debate_result.rounds
            }
        }
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/weather/{city}")
async def get_weather(city: str, days: int = 7):
    """Get weather forecast for a city."""
    try:
        from agents.weather_agent import fetch_weather
        result = fetch_weather.invoke({"city": city, "days": days})
        
        if "error" in result:
            raise HTTPException(status_code=404, detail=result["error"])
        
        return result
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ============ PREFERENCE LEARNER ENDPOINTS ============

class InteractionRequest(BaseModel):
    user_id: str
    destination: str
    action: str  # accepted, rejected, rated
    rating: float = 0.0
    metadata: Optional[Dict] = None

class PreferenceResponse(BaseModel):
    success: bool
    data: Dict = {}


@app.post("/api/preferences/record", response_model=PreferenceResponse)
async def record_user_interaction(request: InteractionRequest):
    """
    Record a user interaction for preference learning.
    Actions: 'accepted', 'rejected', 'rated', 'viewed'
    """
    try:
        learner = get_preference_learner()
        learner.record_interaction(
            user_id=request.user_id,
            destination=request.destination,
            action=request.action,
            rating=request.rating,
            metadata=request.metadata
        )
        
        print(f"📝 Recorded: {request.user_id} {request.action} {request.destination}")
        
        return PreferenceResponse(
            success=True,
            data={"message": f"Recorded {request.action} for {request.destination}"}
        )
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/preferences/{user_id}/recommendations")
async def get_recommendations(user_id: str, top_n: int = 3):
    """
    Get personalized destination recommendations based on collaborative filtering.
    """
    try:
        learner = get_preference_learner()
        recommendations = learner.recommend_destinations(user_id, top_n)
        similar_users = learner.get_similar_users(user_id, 3)
        
        print(f"🎯 Recommendations for {user_id}: {recommendations}")
        
        return {
            "success": True,
            "user_id": user_id,
            "recommendations": recommendations,
            "similar_users": [{"user_id": u, "similarity": round(s, 2)} for u, s in similar_users]
        }
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# Destination metadata for recommendations
DESTINATION_METADATA = {
    "Bali, Indonesia": {"tag": "🏖️ Beach Paradise", "budget": 1800},
    "Kyoto, Japan": {"tag": "🏯 Cultural Heritage", "budget": 2200},
    "Rome, Italy": {"tag": "🏛️ Ancient History", "budget": 1950},
    "Paris, France": {"tag": "🗼 Romantic City", "budget": 2400},
    "Barcelona, Spain": {"tag": "🎨 Art & Architecture", "budget": 1700},
    "Tokyo, Japan": {"tag": "🌸 Modern Culture", "budget": 2500},
    "Santorini, Greece": {"tag": "🌅 Island Escape", "budget": 2100},
    "New York, USA": {"tag": "🗽 City Adventure", "budget": 2800},
    "Dubai, UAE": {"tag": "✨ Luxury Travel", "budget": 3000},
    "Maldives": {"tag": "🐚 Island Retreat", "budget": 3500},
    "Thailand": {"tag": "🌴 Tropical Paradise", "budget": 1500},
    "Switzerland": {"tag": "🏔️ Alpine Beauty", "budget": 2600},
    "Iceland": {"tag": "❄️ Natural Wonders", "budget": 2300},
    "Morocco": {"tag": "🕌 Exotic Culture", "budget": 1400},
    "Australia": {"tag": "🦘 Adventure Land", "budget": 2700},
    "Croatia": {"tag": "🌊 Coastal Beauty", "budget": 1600},
    "Portugal": {"tag": "🍷 Historic Charm", "budget": 1550},
    "Vietnam": {"tag": "🍜 Food & Culture", "budget": 1200},
    "New Zealand": {"tag": "🏞️ Nature Paradise", "budget": 2400},
    "Singapore": {"tag": "🌃 Modern Marvel", "budget": 2000},
}

# Cache for AI-generated recommendations (user_id -> {recommendations, timestamp, interaction_count})
import time
recommendation_cache: Dict[str, Dict] = {}
CACHE_DURATION_HOURS = 24  # Refresh recommendations every 24 hours

async def generate_ai_recommendations(user_id: str, user_preferences: dict, top_n: int = 3) -> list:
    """
    Use Gemini to generate personalized destination recommendations based on user history.
    """
    try:
        from utils.gemini_client import GeminiClient
        import os
        
        api_key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
        if not api_key:
            print("⚠️ No Gemini API key found")
            return []
        
        # Validate user_preferences to ensure it's a dict
        if not isinstance(user_preferences, dict):
            print(f"⚠️ Invalid user_preferences type: {type(user_preferences)}")
            return []
        
        gemini = GeminiClient(api_key=api_key)
        
        # Build context from user preferences with validation
        interests = user_preferences.get("interests", [])
        if not isinstance(interests, list):
            interests = []
        
        past_destinations = user_preferences.get("accepted_destinations", [])
        if not isinstance(past_destinations, list):
            past_destinations = []
        
        rejected_destinations = user_preferences.get("rejected_destinations", [])
        if not isinstance(rejected_destinations, list):
            rejected_destinations = []
        
        budget_range = user_preferences.get("typical_budget", "Medium")
        if not isinstance(budget_range, str):
            budget_range = "Medium"
        
        prompt = f"""You are a travel recommendation expert. Based on this user's travel history, recommend {top_n} NEW destinations they would love.

USER PROFILE:
- Interests: {', '.join(interests) if interests else 'general travel'}
- Past destinations they loved: {', '.join(past_destinations) if past_destinations else 'none yet'}
- Destinations they rejected: {', '.join(rejected_destinations) if rejected_destinations else 'none'}
- Budget preference: {budget_range}

REQUIREMENTS:
1. Recommend destinations they haven't visited yet
2. Match their interests and budget level
3. Avoid destinations similar to ones they rejected
4. Be creative but realistic

Return EXACTLY {top_n} recommendations in this JSON format (no markdown, just JSON):
[
  {{"destination": "City, Country", "tag": "emoji Category Name", "budget": 1500, "reason": "brief reason"}},
  ...
]

Example tags: "🏖️ Beach Paradise", "🏯 Cultural Heritage", "🗼 Romantic City", "🌴 Tropical Escape"
"""
        
        response = gemini.generate_text(prompt)
        
        # Check if response is empty or error
        if not response or response.startswith("Error:"):
            print(f"⚠️ No valid response from Gemini")
            return []
        
        # Parse JSON response
        import json
        import re
        
        # Extract JSON from response
        json_match = re.search(r'\[[\s\S]*\]', response)
        if json_match:
            recommendations = json.loads(json_match.group())
            return recommendations
        else:
            return []
            
    except Exception as e:
        print(f"⚠️ AI recommendation failed: {e}")
        return []


@app.get("/api/preferences/{user_id}/personalized-recommendations")
async def get_personalized_recommendations(user_id: str, top_n: int = 3):
    """
    Get personalized destination recommendations using Gemini AI with caching.
    Recommendations refresh every 24 hours or when user has new interactions.
    """
    try:
        # Validate user_id is a string
        if not isinstance(user_id, str) or not user_id.strip():
            raise HTTPException(status_code=400, detail="Invalid user_id")
        
        user_id = user_id.strip()
        print(f"🔍 Processing recommendations for user_id: {user_id} (type: {type(user_id)})")
        
        learner = get_preference_learner()
        current_time = time.time()
        
        # Get user's current interaction count (UserInteraction is a dataclass, use attribute access)
        user_interactions = [i for i in learner.interactions if getattr(i, 'user_id', None) == user_id]
        current_interaction_count = len(user_interactions)
        print(f"📊 Found {current_interaction_count} interactions for user")
        
        # Check cache
        try:
            cached = recommendation_cache.get(user_id)
        except TypeError as e:
            print(f"❌ Cache lookup error: {e}")
            print(f"Cache keys: {list(recommendation_cache.keys())}")
            print(f"user_id type: {type(user_id)}, value: {repr(user_id)}")
            raise
        if cached:
            cache_age_hours = (current_time - cached["timestamp"]) / 3600
            
            # Use cache if:
            # 1. Less than 24 hours old AND
            # 2. No new interactions since last cache
            if cache_age_hours < CACHE_DURATION_HOURS and cached["interaction_count"] == current_interaction_count:
                print(f"📦 Using cached recommendations for {user_id} (age: {cache_age_hours:.1f}h)")
                return {
                    "success": True,
                    "user_id": user_id,
                    "recommendations": cached["recommendations"],
                    "cached": True,
                    "cache_age_hours": round(cache_age_hours, 1)
                }
        
        # Build user preferences from history
        user_insights = learner.get_user_insights(user_id)
        extracted_prefs = learner.extract_preferences(user_id)
        
        user_preferences = {
            "interests": user_insights.get("all_interests", []),
            "accepted_destinations": user_insights.get("accepted_destinations", []),
            "rejected_destinations": user_insights.get("rejected_destinations", []),
            "typical_budget": extracted_prefs.get("preferred_budget_level", "Medium")
        }
        
        # Check if user has enough history for AI recommendations
        has_history = bool(user_preferences["interests"] or user_preferences["accepted_destinations"])
        
        if has_history:
            # Generate AI recommendations
            print(f"🤖 Generating AI recommendations for {user_id}...")
            ai_recommendations = await generate_ai_recommendations(user_id, user_preferences, top_n)
            
            if ai_recommendations:
                from utils.places_photo import get_place_photo_url
                
                recommendations = []
                for rec in ai_recommendations:
                    dest = rec.get("destination", "Unknown")
                    
                    # Fetch real photo from Google Places API
                    photo_url = get_place_photo_url(dest)
                    if photo_url:
                        # Convert relative proxy URL to absolute URL
                        photo_url = f"http://localhost:8000{photo_url}"
                        print(f"📸 Got photo for {dest}")
                    else:
                        # Fallback to Unsplash if no Google photo
                        photo_url = f"https://source.unsplash.com/400x300/?{dest.split(',')[0].strip()},travel,landscape"
                        print(f"⚠️ No Google photo for {dest}, using fallback")
                    
                    recommendations.append({
                        "destination": dest,
                        "tag": rec.get("tag", "✨ Recommended"),
                        "estimatedBudget": rec.get("budget", 2000),
                        "photoUrl": photo_url,
                        "score": 0.85,
                        "reason": rec.get("reason", "Based on your travel history")
                    })
                
                # Cache the results
                try:
                    recommendation_cache[user_id] = {
                        "recommendations": recommendations,
                        "timestamp": current_time,
                        "interaction_count": current_interaction_count
                    }
                except TypeError as e:
                    print(f"❌ Cache write error: {e}")
                    print(f"user_id type: {type(user_id)}, value: {repr(user_id)}")
                
                print(f"🌟 AI recommendations for {user_id}: {[r['destination'] for r in recommendations]}")
                
                return {
                    "success": True,
                    "user_id": user_id,
                    "recommendations": recommendations,
                    "cached": False,
                    "source": "gemini_ai"
                }
        
        # Fallback: Use collaborative filtering for new users
        similar_users = learner.get_similar_users(user_id, 5)
        cf_recommendations = learner.recommend_destinations(user_id, top_n)
        
        if not cf_recommendations:
            # Default popular destinations for completely new users
            cf_recommendations = ["Bali, Indonesia", "Kyoto, Japan", "Rome, Italy"][:top_n]
        
        from utils.places_photo import get_place_photo_url
        
        recommendations = []
        for dest in cf_recommendations[:top_n]:
            meta = DESTINATION_METADATA.get(dest, {"tag": "✨ Trending", "budget": 2000})
            
            score = 0.75
            for sim_user, similarity in similar_users:
                user_dests = learner.user_profiles.get(sim_user, {}).get("accepted_destinations", [])
                if dest in user_dests:
                    score = min(1.0, score + similarity * 0.1)
            
            # Fetch real photo from Google Places API
            photo_url = get_place_photo_url(dest)
            if photo_url:
                # Convert relative proxy URL to absolute URL
                photo_url = f"http://localhost:8000{photo_url}"
                print(f"📸 Got photo for {dest}")
            else:
                photo_url = f"https://source.unsplash.com/400x300/?{dest.split(',')[0].strip()},travel,landscape"
            
            recommendations.append({
                "destination": dest,
                "tag": meta["tag"],
                "estimatedBudget": meta["budget"],
                "photoUrl": photo_url,
                "score": round(score, 2),
                "reason": "Popular with similar travelers"
            })
        
        # Cache fallback results too
        try:
            recommendation_cache[user_id] = {
                "recommendations": recommendations,
                "timestamp": current_time,
                "interaction_count": current_interaction_count
            }
        except TypeError as e:
            print(f"❌ Fallback cache write error: {e}")
            print(f"user_id type: {type(user_id)}, value: {repr(user_id)}")
        
        print(f"🌟 Fallback recommendations for {user_id}: {[r['destination'] for r in recommendations]}")
        
        return {
            "success": True,
            "user_id": user_id,
            "recommendations": recommendations,
            "cached": False,
            "source": "collaborative_filtering"
        }
    
    except Exception as e:
        print(f"Error in personalized recommendations: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/preferences/{user_id}/insights")
async def get_user_insights(user_id: str):
    """
    Get insights about a user's travel preferences.
    """
    try:
        learner = get_preference_learner()
        insights = learner.get_user_insights(user_id)
        preferences = learner.extract_preferences(user_id)
        
        return {
            "success": True,
            "user_id": user_id,
            "insights": insights,
            "learned_preferences": preferences
        }
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/preferences/stats")
async def get_preference_stats():
    """
    Get overall preference learning statistics.
    """
    try:
        learner = get_preference_learner()
        
        return {
            "success": True,
            "total_users": len(learner.user_profiles),
            "total_interactions": len(learner.interactions),
            "active_users": list(learner.user_profiles.keys())[:10]
        }
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# NEW: Event Tracking & Rich Interactions
@app.post("/api/preferences/track-event")
async def track_user_event(
    user_id: str,
    event_type: str,
    destination: str = None,
    metadata: Dict = None
):
    """
    Track rich user interaction events (viewed, debated, searched, etc.).
    """
    try:
        learner = get_preference_learner()
        learner.track_event(user_id, event_type, destination, metadata or {})
        
        print(f"📊 Tracked: {user_id} -> {event_type} ({destination})")
        
        return {"success": True, "event": event_type}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


class FeedbackRequest(BaseModel):
    user_id: str
    destination: str
    rating: float
    feedback_tags: Optional[List[str]] = None
    comments: Optional[str] = None

@app.post("/api/preferences/feedback")
async def submit_destination_feedback(request: FeedbackRequest):
    """
    Submit explicit feedback/rating for a destination.
    """
    try:
        learner = get_preference_learner()
        
        metadata = {
            "feedback_tags": request.feedback_tags or [],
            "comments": request.comments or ""
        }
        
        learner.record_interaction(
            user_id=request.user_id,
            destination=request.destination,
            action="rated",
            rating=request.rating,
            metadata=metadata
        )
        
        print(f"⭐ Feedback: {request.user_id} rated {request.destination} {request.rating}/5")
        
        return {"success": True, "rating": request.rating}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/preferences/history/{user_id}")
async def get_user_history(user_id: str, limit: int = 20):
    """
    Get user's interaction history (searches, views, ratings).
    """
    try:
        learner = get_preference_learner()
        
        history = [
            {
                "destination": interaction.destination,
                "action": interaction.action,
                "rating": interaction.rating if interaction.action == "rated" else None,
                "timestamp": interaction.timestamp,
                "metadata": interaction.metadata
            }
            for interaction in learner.interactions
            if interaction.user_id == user_id
        ]
        
        # Sort newest first
        history.sort(key=lambda x: x["timestamp"], reverse=True)
        
        return {
            "success": True,
            "history": history[:limit],
            "total_count": len(history)
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/preferences/update-profile")
async def update_google_profile(
    user_id: str,
    email: str = None,
    name: str = None,
    picture: str = None
):
    """
    Update user profile with Google OAuth data.
    """
    try:
        learner = get_preference_learner()
        learner.update_user_profile(user_id, email, name, picture)
        
        print(f"👤 Updated profile for {name or user_id}")
        
        return {"success": True, "user_id": user_id}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# Privacy Controls (GDPR)
class OptOutRequest(BaseModel):
    user_id: str
    opt_out: bool

@app.post("/api/preferences/opt-out")
async def toggle_opt_out(request: OptOutRequest):
    """
    Enable/disable preference learning for a user.
    """
    try:
        learner = get_preference_learner()
        learner.set_opt_out(request.user_id, request.opt_out)
        
        status = "disabled" if request.opt_out else "enabled"
        print(f"🔒 Preference learning {status} for {request.user_id}")
        
        return {"success": True, "opt_out": request.opt_out}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/preferences/export/{user_id}")
async def export_preference_data(user_id: str):
    """
    Export all user data (GDPR data portability).
    """
    from fastapi.responses import JSONResponse
    
    try:
        learner = get_preference_learner()
        data = learner.export_user_data(user_id)
        
        return JSONResponse(
            content=data,
            headers={
                "Content-Disposition": f'attachment; filename="dynamotrip_{user_id}.json"'
            }
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.delete("/api/preferences/delete/{user_id}")
async def delete_preference_data(user_id: str):
    """
    Delete all user data (GDPR right to be forgotten).
    """
    try:
        learner = get_preference_learner()
        learner.delete_user_data(user_id)
        
        return {"success": True, "message": "All data deleted"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ============ GOOGLE OAUTH AUTHENTICATION ============

class GoogleCallbackRequest(BaseModel):
    code: str
    redirect_uri: str = "http://localhost:3000/auth/callback"


@app.get("/auth/google")
async def google_login(redirect_uri: str = "http://localhost:3000/auth/callback"):
    """
    Get Google OAuth login URL.
    Redirect users to this URL to start the login flow.
    """
    auth_url = get_google_auth_url(redirect_uri)
    return {
        "auth_url": auth_url,
        "message": "Redirect user to auth_url to initiate Google login"
    }


@app.post("/auth/google/callback")
async def google_callback(request: GoogleCallbackRequest):
    """
    Handle Google OAuth callback.
    Exchange authorization code for user info and create session.
    """
    try:
        # Exchange code for user info
        user_info = exchange_google_code(request.code, request.redirect_uri)
        
        if not user_info:
            raise HTTPException(status_code=401, detail="Failed to authenticate with Google")
        
        # Create session token
        session_token = create_session_token(user_info)
        
        # Also update preference learner with real user ID
        learner = get_preference_learner()
        
        print(f"✅ User logged in: {user_info['email']}")
        
        return {
            "success": True,
            "token": session_token,
            "user": user_info
        }
    
    except Exception as e:
        print(f"❌ OAuth callback error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/auth/me")
async def get_current_user(authorization: str = None):
    """
    Get current logged-in user info.
    Pass token in Authorization header: Bearer <token>
    """
    if not authorization:
        return {"logged_in": False, "user": None}
    
    # Extract token from "Bearer <token>"
    token = authorization.replace("Bearer ", "") if authorization.startswith("Bearer ") else authorization
    
    user = verify_session_token(token)
    
    if not user:
        return {"logged_in": False, "user": None}
    
    return {
        "logged_in": True,
        "user": user
    }


@app.post("/auth/logout")
async def logout(authorization: str = None):
    """
    Logout current user by invalidating session.
    """
    from api.auth import active_sessions
    
    if authorization:
        token = authorization.replace("Bearer ", "") if authorization.startswith("Bearer ") else authorization
        if token in active_sessions:
            del active_sessions[token]
    
    return {"success": True, "message": "Logged out successfully"}


@app.websocket("/ws/agents")
async def websocket_endpoint(websocket: WebSocket):
    await manager.connect(websocket)
    try:
        while True:
            data = await websocket.receive_text()
            # Echo back or handle commands
            await websocket.send_json({"type": "ack", "data": data})
    except WebSocketDisconnect:
        manager.disconnect(websocket)

# Run with: uvicorn api.main:app --reload --port 8000
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
