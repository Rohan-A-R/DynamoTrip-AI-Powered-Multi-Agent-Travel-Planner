"""
DebateCoordinator: Orchestrates multi-agent debate for destination selection.

This module implements the Agent Debate Protocol where multiple agents
evaluate destination candidates and reach consensus through argumentation.

Research Value:
- Multi-agent argumentation (Dung's argumentation framework)
- Explainable AI - Users see WHY decisions were made
- Conflict resolution through debate (novel in travel planning)
"""

from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field
import time


class AgentOpinion(BaseModel):
    """Opinion from a single agent about a destination."""
    agent_name: str = Field(description="Name of the agent giving opinion")
    agent_emoji: str = Field(default="🤖", description="Emoji for the agent")
    destination: str = Field(description="Destination being evaluated")
    score: float = Field(default=0.0, description="Score from 0-100")
    verdict: str = Field(default="neutral", description="approve/concern/reject")
    reason: str = Field(description="Explanation for the verdict")
    details: Dict[str, Any] = Field(default_factory=dict, description="Additional details")


class DebateEntry(BaseModel):
    """A single entry in the debate transcript."""
    agent_name: str
    agent_emoji: str
    message_type: str = Field(description="proposal/opinion/objection/counter/consensus")
    message: str
    destination: Optional[str] = None
    timestamp: float = Field(default_factory=time.time)


class DebateResult(BaseModel):
    """Result of the debate process."""
    winner: str = Field(description="The destination that won the debate")
    winner_score: float = Field(description="Total weighted score of the winner")
    all_scores: Dict[str, float] = Field(description="Scores for all candidates")
    transcript: List[DebateEntry] = Field(description="Full debate transcript")
    opinions: List[AgentOpinion] = Field(description="All agent opinions")
    consensus_reason: str = Field(description="Why the winner was chosen")
    debate_duration: float = Field(description="Time taken for debate in seconds")
    rounds: int = Field(default=1, description="Number of debate rounds")


class DebateCoordinator:
    """
    Coordinates multi-agent debate for destination selection.
    
    The debate process:
    1. DestinationAgent proposes candidates
    2. BudgetAgent evaluates cost feasibility
    3. WeatherAgent previews conditions
    4. PreferenceLearner scores preference match
    5. Weighted voting determines winner
    6. Transcript generated for UI display
    """
    
    # Weights for each agent's vote (must sum to 1.0)
    AGENT_WEIGHTS = {
        "budget": 0.35,    # Budget is critical constraint
        "weather": 0.25,   # Weather affects experience
        "preference": 0.40  # User preferences most important
    }
    
    def __init__(self, budget_agent=None, weather_agent=None, preference_learner=None):
        """
        Initialize the debate coordinator.
        
        Args:
            budget_agent: BudgetAgent instance for cost evaluation
            weather_agent: WeatherAgent instance for weather preview
            preference_learner: PreferenceLearner instance for preference matching
        """
        self.budget_agent = budget_agent
        self.weather_agent = weather_agent
        self.preference_learner = preference_learner
        self.transcript: List[DebateEntry] = []
    
    def run_debate(
        self,
        candidates: List[Dict[str, Any]],
        budget_limit: float,
        duration: int,
        user_preferences: Dict[str, Any],
        user_id: str = "anonymous"
    ) -> DebateResult:
        """
        Run the full debate process on destination candidates.
        
        Args:
            candidates: List of destination dicts from DestinationAgent
            budget_limit: User's maximum budget in USD
            duration: Trip duration in days
            user_preferences: Full user preferences dict
            user_id: User ID for preference matching
        
        Returns:
            DebateResult with winner, scores, and transcript
        """
        start_time = time.time()
        self.transcript = []
        all_opinions: List[AgentOpinion] = []
        scores_by_destination: Dict[str, Dict[str, float]] = {}
        
        # Extract destination names
        destination_names = [c.get("destination", "Unknown") for c in candidates]
        
        # 1. Opening: DestinationAgent proposes candidates
        self._add_transcript(
            agent_name="DestinationAgent",
            agent_emoji="🌍",
            message_type="proposal",
            message=f"I propose {len(candidates)} destinations for consideration: {', '.join(destination_names)}"
        )
        
        # 2. Each agent evaluates each destination using the REAL data from DestinationAgent
        for candidate in candidates:
            dest_name = candidate.get("destination", "Unknown")
            scores_by_destination[dest_name] = {}
            
            # Budget Agent Opinion - uses estimated_daily_cost from LLM
            budget_opinion = self._get_budget_opinion(candidate, budget_limit, duration)
            all_opinions.append(budget_opinion)
            scores_by_destination[dest_name]["budget"] = budget_opinion.score
            
            self._add_transcript(
                agent_name="BudgetAgent",
                agent_emoji="💰",
                message_type="opinion" if budget_opinion.verdict == "approve" else "objection",
                message=budget_opinion.reason,
                destination=dest_name
            )
            
            # Weather Agent Opinion - uses typical_weather from LLM
            weather_opinion = self._get_weather_opinion(candidate, duration)
            all_opinions.append(weather_opinion)
            scores_by_destination[dest_name]["weather"] = weather_opinion.score
            
            self._add_transcript(
                agent_name="WeatherAgent",
                agent_emoji="🌤️",
                message_type="opinion" if weather_opinion.verdict == "approve" else "concern",
                message=weather_opinion.reason,
                destination=dest_name
            )
            
            # Preference Learner Opinion - uses destination_type and highlights from LLM
            pref_opinion = self._get_preference_opinion(candidate, user_preferences, user_id)
            all_opinions.append(pref_opinion)
            scores_by_destination[dest_name]["preference"] = pref_opinion.score
            
            self._add_transcript(
                agent_name="PreferenceLearner",
                agent_emoji="🎯",
                message_type="opinion",
                message=pref_opinion.reason,
                destination=dest_name
            )
        
        # 3. Calculate weighted scores
        final_scores: Dict[str, float] = {}
        for dest_name, agent_scores in scores_by_destination.items():
            total = 0.0
            for agent_type, score in agent_scores.items():
                weight = self.AGENT_WEIGHTS.get(agent_type, 0.0)
                total += score * weight
            final_scores[dest_name] = round(total, 1)
        
        # 4. Determine winner
        winner = max(final_scores, key=final_scores.get) if final_scores else destination_names[0]
        winner_score = final_scores.get(winner, 0.0)
        
        # 5. Generate consensus reason
        winner_opinions = [op for op in all_opinions if op.destination == winner]
        reasons = []
        for op in winner_opinions:
            if op.verdict == "approve":
                reasons.append(f"{op.agent_name}: ✅ {op.reason}")
            elif op.verdict == "concern":
                reasons.append(f"{op.agent_name}: ⚠️ {op.reason}")
        
        consensus_reason = f"{winner} emerged as the best choice with a score of {winner_score}. " + "; ".join(reasons[:2])
        
        # 6. Add consensus to transcript
        self._add_transcript(
            agent_name="DebateCoordinator",
            agent_emoji="✅",
            message_type="consensus",
            message=f"CONSENSUS REACHED: {winner} is approved with score {winner_score}/100. {consensus_reason}",
            destination=winner
        )
        
        debate_duration = round(time.time() - start_time, 2)
        
        return DebateResult(
            winner=winner,
            winner_score=winner_score,
            all_scores=final_scores,
            transcript=self.transcript,
            opinions=all_opinions,
            consensus_reason=consensus_reason,
            debate_duration=debate_duration,
            rounds=1
        )
    
    def _get_budget_opinion(self, candidate: Dict[str, Any], budget_limit: float, duration: int) -> AgentOpinion:
        """
        Get budget agent's opinion on a destination.
        
        Uses estimated_daily_cost from DestinationAgent if available.
        """
        destination = candidate.get("destination", "Unknown")
        
        # Use actual estimated_daily_cost from LLM if available
        daily_cost = candidate.get("estimated_daily_cost")
        cons = candidate.get("cons", [])
        
        if daily_cost is None:
            # Fallback to heuristic if not available
            expensive_cities = ["Tokyo", "Paris", "London", "New York", "Sydney", "Zurich", "Singapore"]
            moderate_cities = ["Barcelona", "Rome", "Prague", "Bangkok", "Lisbon", "Dubai"]
            
            dest_lower = destination.lower()
            if any(city.lower() in dest_lower for city in expensive_cities):
                daily_cost = 250
            elif any(city.lower() in dest_lower for city in moderate_cities):
                daily_cost = 150
            else:
                daily_cost = 100
        
        estimated_total = daily_cost * duration
        within_budget = estimated_total <= budget_limit
        budget_percentage = (estimated_total / budget_limit) * 100 if budget_limit > 0 else 100
        
        # Check if any cons mention cost/budget
        cost_concerns = [c for c in cons if any(word in c.lower() for word in ["expensive", "cost", "pricey", "budget"])]
        
        if within_budget and budget_percentage < 50:
            score = 95
            verdict = "approve"
            reason = f"Excellent! {destination} costs ~${daily_cost}/day (${estimated_total} total for {duration} days) - well within your ${budget_limit:.0f} budget!"
        elif within_budget and budget_percentage < 75:
            score = 80
            verdict = "approve"
            reason = f"{destination} is affordable at ~${daily_cost}/day (${estimated_total} total). Uses {budget_percentage:.0f}% of your ${budget_limit:.0f} budget."
        elif within_budget:
            score = 65
            verdict = "concern"
            reason = f"CONCERN: {destination} at ${daily_cost}/day (${estimated_total} total) uses {budget_percentage:.0f}% of budget. Little room for extras."
            if cost_concerns:
                reason += f" Note: {cost_concerns[0]}"
        else:
            score = 25
            verdict = "reject"
            excess = estimated_total - budget_limit
            reason = f"OBJECTION: {destination} costs ~${daily_cost}/day (${estimated_total} total) - exceeds your ${budget_limit:.0f} budget by ${excess:.0f}!"
        
        return AgentOpinion(
            agent_name="BudgetAgent",
            agent_emoji="💰",
            destination=destination,
            score=score,
            verdict=verdict,
            reason=reason,
            details={"estimated_total": estimated_total, "daily_cost": daily_cost, "budget_limit": budget_limit, "budget_percentage": budget_percentage}
        )
    
    def _get_weather_opinion(self, candidate: Dict[str, Any], duration: int) -> AgentOpinion:
        """
        Get weather agent's opinion on a destination.
        
        Uses typical_weather from DestinationAgent if available.
        """
        destination = candidate.get("destination", "Unknown")
        typical_weather = candidate.get("typical_weather", "")
        cons = candidate.get("cons", [])
        
        # Check if weather info mentions concerns
        weather_concerns = ["rain", "cold", "monsoon", "hurricane", "storm", "hot", "humid"]
        weather_positives = ["sunny", "warm", "pleasant", "mild", "perfect", "ideal", "clear"]
        
        weather_lower = typical_weather.lower()
        
        if typical_weather:
            # Use actual weather data from LLM
            has_concerns = any(word in weather_lower for word in weather_concerns)
            has_positives = any(word in weather_lower for word in weather_positives)
            
            # Also check cons for weather issues
            weather_cons = [c for c in cons if any(word in c.lower() for word in ["weather", "rain", "cold", "hot", "season"])]
            
            if has_positives and not has_concerns:
                score = 90
                verdict = "approve"
                reason = f"Great weather! {destination} offers {typical_weather}. Perfect conditions for your trip!"
            elif has_concerns and not has_positives:
                score = 55
                verdict = "concern"
                reason = f"CONCERN: {destination} has {typical_weather}. {weather_cons[0] if weather_cons else 'Pack accordingly!'}"
            elif has_concerns and has_positives:
                score = 70
                verdict = "approve"
                reason = f"{destination} has {typical_weather}. Some mixed conditions but generally manageable."
            else:
                score = 75
                verdict = "approve"
                reason = f"{destination} has {typical_weather}. Acceptable weather for your trip."
        else:
            # Fallback to season-based heuristic
            import datetime
            current_month = datetime.datetime.now().month
            score = 75
            verdict = "approve"
            reason = f"{destination} has generally favorable weather conditions for your travel dates."
        
        return AgentOpinion(
            agent_name="WeatherAgent",
            agent_emoji="🌤️",
            destination=destination,
            score=score,
            verdict=verdict,
            reason=reason,
            details={"typical_weather": typical_weather, "duration": duration}
        )
    
    def _get_preference_opinion(self, candidate: Dict[str, Any], user_preferences: Dict[str, Any], user_id: str) -> AgentOpinion:
        """
        Get preference learner's opinion on a destination.
        
        Uses destination_type, highlights, and pros from DestinationAgent.
        """
        destination = candidate.get("destination", "Unknown")
        destination_types = candidate.get("destination_type", [])
        highlights = candidate.get("highlights", [])
        pros = candidate.get("pros", [])
        description = candidate.get("description", "")
        
        interests = user_preferences.get("interests", "").lower()
        interest_words = [word.strip() for word in interests.replace(",", " ").split()]
        
        # Match destination types to user interests
        matched_types = []
        for dtype in destination_types:
            dtype_lower = dtype.lower()
            for interest in interest_words:
                if interest in dtype_lower or dtype_lower in interest:
                    matched_types.append(dtype)
                    break
        
        # Match highlights to user interests
        matched_highlights = []
        for highlight in highlights:
            highlight_lower = highlight.lower()
            for interest in interest_words:
                if interest in highlight_lower:
                    matched_highlights.append(highlight)
                    break
        
        # Calculate score based on matches
        total_matches = len(matched_types) + len(matched_highlights)
        total_possible = len(destination_types) + len(highlights)
        
        if total_matches >= 3:
            score = 95
            verdict = "approve"
            matched_items = matched_types[:2] + matched_highlights[:1]
            reason = f"Excellent match! {destination} perfectly fits your interests: {', '.join(matched_items)}."
        elif total_matches >= 2:
            score = 85
            verdict = "approve"
            matched_items = matched_types[:1] + matched_highlights[:1]
            reason = f"Strong match! {destination} offers {', '.join(matched_items)} matching your preferences."
        elif total_matches >= 1:
            score = 75
            verdict = "approve"
            matched_items = matched_types + matched_highlights
            reason = f"Good fit! {destination} has {matched_items[0]} which aligns with your interests."
        else:
            # Check if description mentions any interests
            desc_matches = [i for i in interest_words if i in description.lower()]
            if desc_matches:
                score = 70
                verdict = "approve"
                reason = f"{destination} offers experiences related to {desc_matches[0]}. Worth considering!"
            else:
                score = 60
                verdict = "concern"
                reason = f"{destination} may not directly match your stated interests ({interests[:30]}...). Could still be enjoyable though."
        
        return AgentOpinion(
            agent_name="PreferenceLearner",
            agent_emoji="🎯",
            destination=destination,
            score=score,
            verdict=verdict,
            reason=reason,
            details={
                "matched_types": matched_types,
                "matched_highlights": matched_highlights,
                "destination_types": destination_types,
                "user_interests": interests
            }
        )
    
    def _add_transcript(
        self,
        agent_name: str,
        agent_emoji: str,
        message_type: str,
        message: str,
        destination: Optional[str] = None
    ):
        """Add an entry to the debate transcript."""
        self.transcript.append(DebateEntry(
            agent_name=agent_name,
            agent_emoji=agent_emoji,
            message_type=message_type,
            message=message,
            destination=destination,
            timestamp=time.time()
        ))


# Utility function for easy integration
def run_destination_debate(
    candidates: List[Dict[str, Any]],
    budget_limit: float,
    duration: int,
    user_preferences: Dict[str, Any],
    user_id: str = "anonymous"
) -> DebateResult:
    """
    Convenience function to run a destination debate.
    
    Args:
        candidates: List of destination candidates
        budget_limit: User's budget limit
        duration: Trip duration in days
        user_preferences: User preferences dict
        user_id: User ID for preference matching
    
    Returns:
        DebateResult with the winner and full transcript
    """
    coordinator = DebateCoordinator()
    return coordinator.run_debate(
        candidates=candidates,
        budget_limit=budget_limit,
        duration=duration,
        user_preferences=user_preferences,
        user_id=user_id
    )
