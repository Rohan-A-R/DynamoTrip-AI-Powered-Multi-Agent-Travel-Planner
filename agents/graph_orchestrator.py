"""
GraphOrchestrator: LangGraph-based multi-agent orchestration.

This module implements the StateGraph for coordinating multiple agents
in the DynamoTrip travel planning system.
"""

from typing import TypedDict, Annotated, Literal
from typing_extensions import TypedDict
from langgraph.graph import StateGraph, END
import operator


class TravelPlanState(TypedDict):
    """
    State schema for the travel planning graph.
    
    This TypedDict defines the shared state that flows through
    all agents in the LangGraph workflow.
    """
    # User input
    user_preferences: dict
    
    # Agent outputs
    destinations: list
    selected_destination: str | None
    weather: dict | None
    itinerary: dict | None
    budget: dict | None
    
    # Collaboration
    messages: Annotated[list, operator.add]  # Append-only message list
    conflicts: list
    
    # Control flow
    iteration: int
    is_complete: bool
    next_agent: str | None


class GraphOrchestrator:
    """
    Orchestrates multi-agent travel planning using LangGraph.
    
    This class creates and manages a StateGraph that coordinates
    the execution of specialized agents with conditional routing
    and feedback loops for conflict resolution.
    """
    
    def __init__(self, agents: dict, llm):
        """
        Initialize the graph orchestrator.
        
        Args:
            agents: Dictionary of agent instances
                Expected keys: destination, weather, itinerary, budget, verifier, conflict
            llm: Language model instance for routing decisions
        """
        self.agents = agents
        self.llm = llm
        self.graph = self._create_graph()
    
    def _create_graph(self) -> StateGraph:
        """Create the LangGraph StateGraph."""
        # Initialize the graph with our state schema
        workflow = StateGraph(TravelPlanState)
        
        # Add agent nodes
        workflow.add_node("router", self._router_node)
        workflow.add_node("destination_agent", self._destination_node)
        workflow.add_node("weather_agent", self._weather_node)
        workflow.add_node("itinerary_agent", self._itinerary_node)
        workflow.add_node("budget_agent", self._budget_node)
        workflow.add_node("conflict_detector", self._conflict_node)
        workflow.add_node("verifier_agent", self._verifier_node)
        
        # Set entry point
        workflow.set_entry_point("router")
        
        # Add conditional routing from router
        workflow.add_conditional_edges(
            "router",
            self._route_decision,
            {
                "destination": "destination_agent",
                "weather": "weather_agent",
                "itinerary": "itinerary_agent",
                "budget": "budget_agent",
                "verify": "verifier_agent",
                "end": END
            }
        )
        
        # After each agent, go to conflict detector
        for agent_name in ["destination_agent", "weather_agent", "itinerary_agent", "budget_agent"]:
            workflow.add_edge(agent_name, "conflict_detector")
        
        # Conflict detector decides: continue or end
        workflow.add_conditional_edges(
            "conflict_detector",
            self._check_conflicts,
            {
                "continue": "router",
                "end": END
            }
        )
        
        # Verifier goes directly to end
        workflow.add_edge("verifier_agent", END)
        
        return workflow.compile()
    
    def _router_node(self, state: TravelPlanState) -> TravelPlanState:
        """
        Router node that decides which agent to call next.
        
        Uses simple rule-based logic for now. Can be enhanced with
        LLM-powered decision making.
        """
        # Determine next agent based on what's missing
        if not state.get("selected_destination"):
            state["next_agent"] = "destination"
        elif not state.get("weather"):
            state["next_agent"] = "weather"
        elif not state.get("itinerary"):
            state["next_agent"] = "itinerary"
        elif not state.get("budget"):
            state["next_agent"] = "budget"
        elif state.get("iteration", 0) >= 3:
            # Max iterations reached
            state["next_agent"] = "end"
            state["is_complete"] = True
        else:
            # All components generated, verify
            state["next_agent"] = "verify"
        
        return state
    
    def _route_decision(self, state: TravelPlanState) -> Literal["destination", "weather", "itinerary", "budget", "verify", "end"]:
        """Conditional edge function for routing."""
        return state.get("next_agent", "end")
    
    def _destination_node(self, state: TravelPlanState) -> TravelPlanState:
        """Execute destination agent."""
        if "destination" in self.agents:
            result = self.agents["destination"].run(state)
            state["selected_destination"] = result.get("destination")
            state["destinations"] = result.get("destinations", [])
            state["messages"].append({
                "agent": "destination",
                "content": f"Selected: {result.get('destination')}"
            })
        return state
    
    def _weather_node(self, state: TravelPlanState) -> TravelPlanState:
        """Execute weather agent."""
        if "weather" in self.agents and state.get("selected_destination"):
            result = self.agents["weather"].run(state)
            state["weather"] = result
            state["messages"].append({
                "agent": "weather",
                "content": f"Fetched forecast for {state['selected_destination']}"
            })
        return state
    
    def _itinerary_node(self, state: TravelPlanState) -> TravelPlanState:
        """Execute itinerary agent."""
        if "itinerary" in self.agents:
            # Include conflicts in state so agent can fix them
            result = self.agents["itinerary"].run(state)
            state["itinerary"] = result
            
            # Log iteration info
            iteration = state.get("iteration", 0)
            conflicts = state.get("conflicts", [])
            if iteration > 0 and conflicts:
                print(f"🔄 Iteration {iteration}: Regenerating itinerary to fix {len(conflicts)} conflicts")
            
            state["messages"].append({
                "agent": "itinerary",
                "content": f"Generated {len(result)} day itinerary"
            })
        return state
    
    def _budget_node(self, state: TravelPlanState) -> TravelPlanState:
        """Execute budget agent."""
        if "budget" in self.agents:
            result = self.agents["budget"].run(state)
            state["budget"] = result
            state["messages"].append({
                "agent": "budget",
                "content": f"Estimated total: ${result.get('total', 0)}"
            })
        return state
    
    def _conflict_node(self, state: TravelPlanState) -> TravelPlanState:
        """Execute conflict detector."""
        if "conflict" in self.agents:
            conflicts = self.agents["conflict"].detect(state)
            state["conflicts"] = conflicts
            
            if conflicts:
                state["messages"].append({
                    "agent": "conflict_detector",
                    "content": f"Detected {len(conflicts)} conflicts",
                    "type": "warning"
                })
        
        return state
    
    def _check_conflicts(self, state: TravelPlanState) -> Literal["continue", "end"]:
        """Decide whether to continue iterating or end."""
        has_conflicts = len(state.get("conflicts", [])) > 0
        iteration = state.get("iteration", 0)
        
        if has_conflicts and iteration < 3:
            # Increment iteration and continue
            state["iteration"] = iteration + 1
            return "continue"
        else:
            # No conflicts or max iterations reached
            state["is_complete"] = True
            return "end"
    
    def _verifier_node(self, state: TravelPlanState) -> TravelPlanState:
        """Execute verifier agent."""
        if "verifier" in self.agents:
            result = self.agents["verifier"].verify(state)
            state["messages"].append({
                "agent": "verifier",
                "content": f"Verified {result.get('verified_count', 0)} entities"
            })
        
        state["is_complete"] = True
        return state
    
    def run(self, user_preferences: dict) -> dict:
        """
        Execute the travel planning workflow.
        
        Args:
            user_preferences: User's travel preferences
            
        Returns:
            Final state dictionary with complete travel plan
        """
        # Initialize state
        initial_state = TravelPlanState(
            user_preferences=user_preferences,
            destinations=[],
            selected_destination=None,
            weather=None,
            itinerary=None,
            budget=None,
            messages=[],
            conflicts=[],
            iteration=0,
            is_complete=False,
            next_agent=None
        )
        
        # Execute the graph
        final_state = self.graph.invoke(initial_state)
        
        return final_state
    
    def visualize(self) -> str:
        """
        Generate a Mermaid diagram of the graph.
        
        Returns:
            Mermaid diagram string
        """
        return """
        graph TD
            START --> Router
            Router -->|destination| DestinationAgent
            Router -->|weather| WeatherAgent
            Router -->|itinerary| ItineraryAgent
            Router -->|budget| BudgetAgent
            Router -->|verify| VerifierAgent
            Router -->|end| END
            
            DestinationAgent --> ConflictDetector
            WeatherAgent --> ConflictDetector
            ItineraryAgent --> ConflictDetector
            BudgetAgent --> ConflictDetector
            
            ConflictDetector -->|conflicts| Router
            ConflictDetector -->|no conflicts| END
            
            VerifierAgent --> END
        """
