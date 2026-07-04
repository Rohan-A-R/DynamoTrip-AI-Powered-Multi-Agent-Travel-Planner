"""
ConflictDetector: Identifies conflicts using Semantic Reasoning (LLM) + Rules.

This module implements a hybrid conflict detection approach:
1. Environmental: LLM-based Semantic Reasoning (real-world understanding)
2. Temporal/Monetary: Rule-based Heuristics (fast calculation)
"""

from typing import List, Dict, Any, Union, Optional
import json
from agents.agent_context import AgentContext, Conflict, ConflictType


class ConflictDetector:
    """
    Detects conflicts using a Hybrid approach:
    1. Environmental: LLM-based Semantic Reasoning (Realtime understanding)
    2. Temporal/Monetary: Rule-based Heuristics (Fast calculation)
    3. Preference: Rule-based matching
    """
    
    # WMO Weather Codes for bad weather conditions
    BAD_WEATHER_CODES = {
        # Drizzle (51-57)
        51: "Light drizzle", 53: "Moderate drizzle", 55: "Dense drizzle",
        56: "Freezing drizzle", 57: "Dense freezing drizzle",
        # Rain (61-67)  
        61: "Slight rain", 63: "Moderate rain", 65: "Heavy rain",
        66: "Freezing rain", 67: "Heavy freezing rain",
        # Snow (71-77)
        71: "Slight snow", 73: "Moderate snow", 75: "Heavy snow",
        77: "Snow grains",
        # Showers (80-82)
        80: "Slight rain showers", 81: "Moderate rain showers", 82: "Violent rain showers",
        # Thunderstorm (95-99)
        95: "Thunderstorm", 96: "Thunderstorm with slight hail", 99: "Thunderstorm with heavy hail"
    }
    
    def __init__(self, llm_client=None):
        """
        Initialize with optional LLM client for semantic checking.
        
        Args:
            llm_client: GeminiClient instance for LLM-based checking.
                       If None, falls back to keyword-based detection.
        """
        self.llm_client = llm_client
        self.outdoor_keywords = [
            "hiking", "beach", "park", "outdoor", "walk", "tour",
            "safari", "camping", "cycling", "kayaking", "surfing",
            "sightseeing", "picnic", "trekking"
        ]
    
    def detect(self, context) -> List[Conflict]:
        """
        Detect all conflicts in the current plan.
        
        Args:
            context: The shared agent context OR a dict state from LangGraph
            
        Returns:
            List of detected conflicts
        """
        conflicts = []
        
        # Handle both AgentContext and dict state
        if hasattr(context, 'itinerary'):
            itinerary = context.itinerary
            weather = context.weather_forecast
            budget = context.budget_estimate
            user_profile = context.user_profile
        else:
            itinerary = context.get("itinerary")
            weather = context.get("weather")
            budget = context.get("budget")
            user_profile = context.get("user_preferences", {})
        
        # 1. Semantic Environmental Check (LLM-powered if available)
        if itinerary and weather:
            if self.llm_client:
                conflicts.extend(self._check_environmental_semantic(itinerary, weather))
            else:
                conflicts.extend(self._check_environmental_dict(itinerary, weather))
        
        # 2. Temporal conflicts (rule-based - fast)
        if itinerary:
            conflicts.extend(self._check_temporal_dict(itinerary))
        
        # 3. Monetary conflicts (rule-based - math)
        if budget:
            conflicts.extend(self._check_monetary_dict(budget, user_profile))
        
        # 4. Preference conflicts (rule-based)
        if itinerary:
            conflicts.extend(self._check_preference_dict(itinerary, user_profile))
        
        return conflicts
    
    def _check_environmental_semantic(self, itinerary: Dict, weather: Dict) -> List[Conflict]:
        """
        Uses LLM to semantically judge if activities fit the weather.
        This is smarter than keyword matching - it understands context.
        """
        from utils.prompts import ENVIRONMENTAL_CHECK_PROMPT
        
        conflicts = []
        
        # Handle different weather data formats
        if isinstance(weather.get("daily"), dict):
            # Format: {"daily": {"weathercode": [...]}}
            weather_codes = weather.get("daily", {}).get("weathercode", [])
        elif isinstance(weather.get("daily"), list):
            # Format: {"daily": [...]} where each item has weathercode
            daily_list = weather.get("daily", [])
            weather_codes = [day.get("weathercode", 0) for day in daily_list if isinstance(day, dict)]
        else:
            # Fallback: no weather data
            weather_codes = []
        
        # Handle different itinerary formats
        days = self._extract_days(itinerary)
        
        for i, day_plan in enumerate(days):
            if i >= len(weather_codes):
                break
            
            code = weather_codes[i]
            
            # Only run expensive LLM check if weather is actually bad
            if code in self.BAD_WEATHER_CODES:
                activities = self._extract_activities(day_plan)
                if not activities:
                    continue
                
                activities_str = ", ".join(activities)
                weather_desc = self.BAD_WEATHER_CODES.get(code, "Bad weather")
                
                try:
                    print(f"🔍 Semantic checking Day {i+1}: {weather_desc} vs [{activities_str[:50]}...]")
                    
                    # Call LLM for judgment
                    chain = ENVIRONMENTAL_CHECK_PROMPT | self.llm_client.get_llm()
                    response = chain.invoke({
                        "weather_description": weather_desc,
                        "weather_code": code,
                        "activities": activities_str
                    })
                    
                    # Parse LLM JSON response
                    content = response.content if hasattr(response, 'content') else str(response)
                    content = content.replace("```json", "").replace("```", "").strip()
                    data = json.loads(content)
                    
                    for item in data.get("conflicts", []):
                        conflicts.append(Conflict(
                            type=ConflictType.ENVIRONMENTAL,
                            severity=0.9,
                            description=f"Day {i+1}: {item['reason']}",
                            affected_day=i + 1,
                            affected_entity=item.get('activity', ''),
                            suggested_fix=item.get('suggested_alternative', 'Consider indoor alternatives'),
                            detected_by="SemanticConflictDetector"
                        ))
                        print(f"⚠️ Semantic conflict found: {item['activity']} - {item['reason']}")
                        
                except json.JSONDecodeError as e:
                    print(f"❌ Failed to parse LLM response: {e}")
                    # Fallback to keyword-based
                    conflicts.extend(self._check_environmental_fallback(day_plan, i, weather_desc))
                except Exception as e:
                    print(f"❌ Semantic check failed: {e}")
                    # Fallback to keyword-based
                    conflicts.extend(self._check_environmental_fallback(day_plan, i, weather_desc))
        
        return conflicts
    
    def _check_environmental_fallback(self, day_plan: Dict, day_idx: int, weather_desc: str) -> List[Conflict]:
        """Fallback to keyword-based detection if LLM fails."""
        conflicts = []
        activities = self._extract_activities(day_plan)
        
        for activity in activities:
            activity_lower = activity.lower()
            if any(keyword in activity_lower for keyword in self.outdoor_keywords):
                conflicts.append(Conflict(
                    type=ConflictType.ENVIRONMENTAL,
                    severity=0.8,
                    description=f"Day {day_idx + 1}: {weather_desc} - '{activity}' may be affected",
                    affected_day=day_idx + 1,
                    affected_entity=activity,
                    suggested_fix="Consider indoor alternatives",
                    detected_by="KeywordConflictDetector"
                ))
        
        return conflicts
    
    def _extract_days(self, itinerary: Dict) -> List[Dict]:
        """Extract days from various itinerary formats."""
        if "days" in itinerary:
            return itinerary["days"]
        
        # Handle day_1, day_2, etc format
        days = []
        for i in range(1, 30):  # Max 30 days
            day_key = f"day_{i}"
            if day_key in itinerary:
                days.append(itinerary[day_key])
            else:
                break
        
        return days
    
    def _extract_activities(self, day_plan: Dict) -> List[str]:
        """Extract activity names from various day plan formats."""
        activities = []
        
        # Format 1: { "activities": [...] }
        if "activities" in day_plan:
            for act in day_plan["activities"]:
                if isinstance(act, dict):
                    activities.append(act.get("name", act.get("activity", str(act))))
                else:
                    activities.append(str(act))
        
        # Format 2: { "morning": [...], "afternoon": [...], ... }
        for period in ["morning", "afternoon", "evening"]:
            if period in day_plan:
                period_acts = day_plan[period]
                if isinstance(period_acts, list):
                    for act in period_acts:
                        if isinstance(act, dict):
                            activities.append(act.get("name", act.get("activity", str(act))))
                        else:
                            activities.append(str(act))
                elif isinstance(period_acts, str):
                    activities.append(period_acts)
        
        return activities
    
    def _check_environmental_dict(self, itinerary: dict, weather: dict) -> List[Conflict]:
        """Keyword-based check when LLM is not available."""
        conflicts = []
        
        if not weather or not itinerary:
            return conflicts
        
        # Handle different weather data formats
        if isinstance(weather.get("daily"), dict):
            weather_codes = weather.get("daily", {}).get("weathercode", [])
        elif isinstance(weather.get("daily"), list):
            daily_list = weather.get("daily", [])
            weather_codes = [day.get("weathercode", 0) for day in daily_list if isinstance(day, dict)]
        else:
            weather_codes = []
        
        days = self._extract_days(itinerary)
        
        for day_idx, day_plan in enumerate(days):
            if day_idx >= len(weather_codes):
                break
            
            code = weather_codes[day_idx]
            
            if code in self.BAD_WEATHER_CODES:
                weather_desc = self.BAD_WEATHER_CODES[code]
                activities = self._extract_activities(day_plan)
                
                for activity in activities:
                    if any(keyword in activity.lower() for keyword in self.outdoor_keywords):
                        conflicts.append(Conflict(
                            type=ConflictType.ENVIRONMENTAL,
                            severity=0.9,
                            description=f"Day {day_idx + 1}: {weather_desc} - '{activity}' is outdoor activity",
                            affected_day=day_idx + 1,
                            suggested_fix="Replace with indoor alternatives",
                            detected_by="conflict_detector"
                        ))
        
        return conflicts
    
    def _check_temporal_dict(self, itinerary: dict) -> List[Conflict]:
        """Check travel times using dict state."""
        conflicts = []
        
        if not itinerary:
            return conflicts
        
        days = self._extract_days(itinerary)
        
        for day_idx, day_plan in enumerate(days):
            activities = self._extract_activities(day_plan)
            
            if len(activities) > 6:
                conflicts.append(Conflict(
                    type=ConflictType.TEMPORAL,
                    severity=0.7,
                    description=f"Day {day_idx + 1}: {len(activities)} activities - too rushed",
                    affected_day=day_idx + 1,
                    suggested_fix="Reduce to 4-5 activities with travel buffers",
                    detected_by="conflict_detector"
                ))
        
        return conflicts
    
    def _check_monetary_dict(self, budget: dict, user_profile: dict) -> List[Conflict]:
        """Check budget constraints."""
        conflicts = []
        
        user_budget = user_profile.get("budget_limit")
        if not budget or not user_budget:
            return conflicts
        
        total_cost = budget.get("total", budget.get("total_cost", 0))
        
        if total_cost > user_budget * 1.1:
            diff = total_cost - user_budget
            conflicts.append(Conflict(
                type=ConflictType.MONETARY,
                severity=0.9,
                description=f"Budget exceeded by ${diff:.2f} (${total_cost:.2f} > ${user_budget:.2f})",
                suggested_fix="Find cheaper accommodation or activities",
                detected_by="conflict_detector"
            ))
        elif total_cost > user_budget * 1.05:
            conflicts.append(Conflict(
                type=ConflictType.MONETARY,
                severity=0.6,
                description=f"Budget slightly exceeded: ${total_cost:.2f} > ${user_budget:.2f}",
                suggested_fix="Consider minor cost reductions",
                detected_by="conflict_detector"
            ))
        
        return conflicts
    
    def _check_preference_dict(self, itinerary: dict, user_profile: dict) -> List[Conflict]:
        """Check preferences using dict state."""
        conflicts = []
        
        dietary = user_profile.get("dietary_restrictions", [])
        if not dietary or not itinerary:
            return conflicts
        
        days = self._extract_days(itinerary)
        
        for day_idx, day_plan in enumerate(days):
            activities = self._extract_activities(day_plan)
            
            for activity in activities:
                activity_lower = activity.lower()
                
                if "vegetarian" in dietary and any(word in activity_lower for word in ["steakhouse", "bbq", "meat"]):
                    conflicts.append(Conflict(
                        type=ConflictType.PREFERENCE,
                        severity=0.7,
                        description=f"Day {day_idx + 1}: '{activity}' conflicts with vegetarian preference",
                        affected_day=day_idx + 1,
                        suggested_fix="Replace with vegetarian-friendly restaurant",
                        detected_by="conflict_detector"
                    ))
        
        return conflicts
    
    def get_conflict_summary(self, conflicts: List[Conflict]) -> dict:
        """Generate a summary of conflicts by type and severity."""
        summary = {
            "total": len(conflicts),
            "by_type": {},
            "by_severity": {
                "critical": 0,
                "high": 0,
                "medium": 0,
                "low": 0
            },
            "hard_conflicts": 0,
            "soft_conflicts": 0,
            "semantic_detected": 0
        }
        
        for conflict in conflicts:
            # Count by type
            conflict_type = conflict.type.value
            summary["by_type"][conflict_type] = summary["by_type"].get(conflict_type, 0) + 1
            
            # Count by severity
            if conflict.severity > 0.8:
                summary["by_severity"]["critical"] += 1
            elif conflict.severity > 0.6:
                summary["by_severity"]["high"] += 1
            elif conflict.severity > 0.4:
                summary["by_severity"]["medium"] += 1
            else:
                summary["by_severity"]["low"] += 1
            
            # Count hard vs soft
            if conflict.type in [ConflictType.ENVIRONMENTAL, ConflictType.TEMPORAL]:
                summary["hard_conflicts"] += 1
            else:
                summary["soft_conflicts"] += 1
            
            # Count semantic detections
            if hasattr(conflict, 'detected_by') and conflict.detected_by == "SemanticConflictDetector":
                summary["semantic_detected"] += 1
        
        return summary
