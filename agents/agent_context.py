"""
AgentContext: Shared blackboard memory for multi-agent collaboration.

This module provides the central state management for the DynamoTrip system,
allowing agents to communicate and share information through a structured context.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any
from datetime import datetime
from enum import Enum


class ConstraintType(Enum):
    """Types of constraints in travel planning."""
    HARD = "hard"  # Must be satisfied (e.g., budget limit, dates)
    SOFT = "soft"  # Preferred but can be relaxed (e.g., hotel rating)


class ConflictType(Enum):
    """Types of conflicts that can occur during planning."""
    ENVIRONMENTAL = "environmental"  # Weather vs outdoor activities
    TEMPORAL = "temporal"  # Travel time vs schedule
    MONETARY = "monetary"  # Cost vs budget
    PREFERENCE = "preference"  # Suggestions vs user preferences


@dataclass
class Constraint:
    """Represents a user constraint."""
    name: str
    value: Any
    type: ConstraintType
    source_agent: str
    timestamp: datetime = field(default_factory=datetime.now)


@dataclass
class Conflict:
    """Represents a detected conflict in the plan."""
    type: ConflictType
    severity: float  # 0.0 to 1.0
    description: str
    affected_day: Optional[int] = None
    affected_entity: Optional[str] = None
    suggested_fix: str = ""
    detected_by: str = "conflict_detector"
    timestamp: datetime = field(default_factory=datetime.now)


@dataclass
class AgentMessage:
    """Message passed between agents."""
    from_agent: str
    to_agent: str  # "all" for broadcast
    content: Dict[str, Any]
    timestamp: datetime = field(default_factory=datetime.now)
    message_type: str = "info"  # info, warning, error, correction


class AgentContext:
    """
    Shared blackboard memory for all agents.
    
    This class maintains the complete state of the travel planning session,
    including user preferences, generated content, conflicts, and metrics.
    """
    
    def __init__(self, user_preferences: Dict[str, Any]):
        """
        Initialize the agent context.
        
        Args:
            user_preferences: Dictionary containing user's travel preferences
                Expected keys: interests, budget_level, duration, origin, etc.
        """
        # User data
        self.user_profile = user_preferences
        self.hard_constraints: List[Constraint] = []
        self.soft_constraints: List[Constraint] = []
        
        # Execution state
        self.destinations: List[Dict] = []
        self.selected_destination: Optional[str] = None
        self.itinerary: Optional[Dict] = None
        self.budget_estimate: Optional[Dict] = None
        self.weather_forecast: Optional[Dict] = None
        self.place_details: List[Dict] = []
        self.flights: List[Dict] = []
        self.hotels: List[Dict] = []
        
        # Collaboration state
        self.messages: List[AgentMessage] = []
        self.conflicts: List[Conflict] = []
        self.iteration_count: int = 0
        self.is_valid: bool = False
        self.is_complete: bool = False
        
        # Metrics for research evaluation
        self.agent_timings: Dict[str, float] = {}
        self.token_usage: int = 0
        self.api_calls: Dict[str, int] = {}
        
        # Verification results
        self.verified_entities: List[str] = []
        self.hallucinated_entities: List[str] = []
    
    def add_constraint(self, name: str, value: Any, constraint_type: ConstraintType, source: str):
        """Add a constraint to the context."""
        constraint = Constraint(name, value, constraint_type, source)
        if constraint_type == ConstraintType.HARD:
            self.hard_constraints.append(constraint)
        else:
            self.soft_constraints.append(constraint)
    
    def broadcast(self, from_agent: str, content: Dict[str, Any], message_type: str = "info"):
        """Broadcast a message to all agents."""
        message = AgentMessage(from_agent, "all", content, message_type=message_type)
        self.messages.append(message)
    
    def send_message(self, from_agent: str, to_agent: str, content: Dict[str, Any], message_type: str = "info"):
        """Send a message to a specific agent."""
        message = AgentMessage(from_agent, to_agent, content, message_type=message_type)
        self.messages.append(message)
    
    def add_conflict(self, conflict: Conflict):
        """Add a detected conflict."""
        self.conflicts.append(conflict)
    
    def clear_conflicts(self):
        """Clear all conflicts (typically after resolution)."""
        self.conflicts = []
    
    def get_active_conflicts(self) -> List[Conflict]:
        """Get conflicts with severity > 0.5."""
        return [c for c in self.conflicts if c.severity > 0.5]
    
    def get_messages_for_agent(self, agent_name: str) -> List[AgentMessage]:
        """Get all messages addressed to a specific agent."""
        return [m for m in self.messages if m.to_agent == agent_name or m.to_agent == "all"]
    
    def increment_iteration(self):
        """Increment the iteration counter."""
        self.iteration_count += 1
    
    def record_agent_timing(self, agent_name: str, duration: float):
        """Record execution time for an agent."""
        self.agent_timings[agent_name] = duration
    
    def record_api_call(self, api_name: str):
        """Record an API call for metrics."""
        self.api_calls[api_name] = self.api_calls.get(api_name, 0) + 1
    
    def get_constraint_satisfaction_rate(self) -> float:
        """
        Calculate the percentage of hard constraints satisfied.
        
        Returns:
            Float between 0.0 and 1.0
        """
        if not self.hard_constraints:
            return 1.0
        
        # This is a simplified version - actual implementation would check each constraint
        satisfied = len([c for c in self.hard_constraints if self._is_constraint_satisfied(c)])
        return satisfied / len(self.hard_constraints)
    
    def _is_constraint_satisfied(self, constraint: Constraint) -> bool:
        """Check if a specific constraint is satisfied (placeholder)."""
        # TODO: Implement actual constraint checking logic
        return True
    
    def get_hallucination_rate(self) -> float:
        """
        Calculate the hallucination rate.
        
        Returns:
            Float between 0.0 and 1.0
        """
        total_entities = len(self.verified_entities) + len(self.hallucinated_entities)
        if total_entities == 0:
            return 0.0
        return len(self.hallucinated_entities) / total_entities
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert context to dictionary for serialization."""
        return {
            "user_profile": self.user_profile,
            "selected_destination": self.selected_destination,
            "itinerary": self.itinerary,
            "budget_estimate": self.budget_estimate,
            "weather_forecast": self.weather_forecast,
            "iteration_count": self.iteration_count,
            "is_valid": self.is_valid,
            "is_complete": self.is_complete,
            "conflicts": [
                {
                    "type": c.type.value,
                    "severity": c.severity,
                    "description": c.description
                } for c in self.conflicts
            ],
            "metrics": {
                "agent_timings": self.agent_timings,
                "token_usage": self.token_usage,
                "api_calls": self.api_calls,
                "csr": self.get_constraint_satisfaction_rate(),
                "hallucination_rate": self.get_hallucination_rate()
            }
        }
    
    def __repr__(self) -> str:
        return f"AgentContext(destination={self.selected_destination}, iteration={self.iteration_count}, conflicts={len(self.conflicts)})"
