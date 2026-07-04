"""
PreferenceLearner: Learns user preferences using collaborative filtering.

This module implements a preference learning system that tracks user interactions
and uses collaborative filtering to personalize recommendations over time.
"""

from typing import Dict, List, Set, Any
import json
import os
from datetime import datetime
from dataclasses import dataclass, asdict


@dataclass
class UserInteraction:
    """Represents a single user interaction."""
    user_id: str
    destination: str
    action: str  # "accepted", "rejected", "rated", "viewed", "debated", "searched"
    rating: float = 0.0  # 0-5 scale
    timestamp: str = ""
    metadata: Dict[str, Any] = None
    
    def __post_init__(self):
        if not self.timestamp:
            self.timestamp = datetime.now().isoformat()
        if self.metadata is None:
            self.metadata = {}


@dataclass
class UserProfile:
    """Rich user profile with Google OAuth data."""
    user_id: str
    email: str = ""
    name: str = ""
    picture: str = ""
    accepted_destinations: List[str] = None
    rejected_destinations: List[str] = None
    interests: List[str] = None
    budget_preferences: List[str] = None
    interaction_count: int = 0
    opt_out: bool = False
    
    def __post_init__(self):
        if self.accepted_destinations is None:
            self.accepted_destinations = []
        if self.rejected_destinations is None:
            self.rejected_destinations = []
        if self.interests is None:
            self.interests = []
        if self.budget_preferences is None:
            self.budget_preferences = []


class PreferenceLearner:
    """
    Preference learning system using collaborative filtering.
    
    This class tracks user interactions and uses Jaccard similarity
    to find similar users and recommend destinations.
    """
    
    def __init__(self, storage_path: str = "user_preferences.json"):
        """
        Initialize the preference learner.
        
        Args:
            storage_path: Path to store user interaction data
        """
        self.storage_path = storage_path
        self.interactions: List[UserInteraction] = []
        self.user_profiles: Dict[str, Dict] = {}
        self.load_data()
    
    def load_data(self):
        """Load user interaction data from storage."""
        if os.path.exists(self.storage_path):
            try:
                with open(self.storage_path, 'r') as f:
                    data = json.load(f)
                    
                    # Load interactions
                    self.interactions = [
                        UserInteraction(**interaction)
                        for interaction in data.get("interactions", [])
                    ]
                    
                    # Load user profiles
                    self.user_profiles = data.get("user_profiles", {})
                    
                print(f"✅ Loaded {len(self.interactions)} interactions for {len(self.user_profiles)} users")
            except Exception as e:
                print(f"⚠️  Error loading preference data: {e}")
    
    def save_data(self):
        """Save user interaction data to storage."""
        try:
            data = {
                "interactions": [asdict(interaction) for interaction in self.interactions],
                "user_profiles": self.user_profiles,
                "last_updated": datetime.now().isoformat()
            }
            
            with open(self.storage_path, 'w') as f:
                json.dump(data, f, indent=2)
            
            print(f"✅ Saved {len(self.interactions)} interactions")
        except Exception as e:
            print(f"❌ Error saving preference data: {e}")
    
    def record_interaction(self, user_id: str, destination: str, action: str, rating: float = 0.0, metadata: Dict = None):
        """
        Record a user interaction.
        
        Args:
            user_id: Unique user identifier
            destination: Destination name
            action: Type of action (accepted, rejected, rated)
            rating: Optional rating (0-5)
            metadata: Additional metadata (budget, interests, etc.)
        """
        interaction = UserInteraction(
            user_id=user_id,
            destination=destination,
            action=action,
            rating=rating,
            metadata=metadata or {}
        )
        
        self.interactions.append(interaction)
        
        # Update user profile
        if user_id not in self.user_profiles:
            self.user_profiles[user_id] = {
                "accepted_destinations": [],
                "rejected_destinations": [],
                "interests": [],
                "budget_preferences": [],
                "interaction_count": 0
            }
        
        profile = self.user_profiles[user_id]
        profile["interaction_count"] = profile.get("interaction_count", 0) + 1
        
        # Convert lists to sets for operations, then back to lists
        accepted = set(profile.get("accepted_destinations", []))
        rejected = set(profile.get("rejected_destinations", []))
        interests = set(profile.get("interests", []))
        
        if action == "accepted":
            accepted.add(destination)
        elif action == "rejected":
            rejected.add(destination)
        
        # Extract interests from metadata
        if metadata and "interests" in metadata:
            interest_list = metadata["interests"].split(",")
            interests.update([i.strip().lower() for i in interest_list])
        
        # Convert sets back to lists for JSON serialization
        self.user_profiles[user_id] = {
            "accepted_destinations": list(accepted),
            "rejected_destinations": list(rejected),
            "interests": list(interests),
            "budget_preferences": profile.get("budget_preferences", []),
            "interaction_count": profile["interaction_count"]
        }
        
        self.save_data()
    
    def track_event(self, user_id: str, event_type: str, destination: str = None, metadata: Dict = None):
        """
        Track a rich user interaction event.
        
        Args:
            user_id: Google OAuth user ID
            event_type: Type of event (viewed, debated, searched, itinerary_reviewed, etc.)
            destination: Optional destination name
            metadata: Event-specific data (view_duration, scroll_depth, etc.)
        """
        if destination:
            interaction = UserInteraction(
                user_id=user_id,
                destination=destination,
                action=event_type,
                metadata=metadata or {}
            )
            self.interactions.append(interaction)
            self.save_data()
    
    def update_user_profile(self, user_id: str, email: str = None, name: str = None, picture: str = None):
        """
        Update or create user profile with Google OAuth data.
        
        Args:
            user_id: Google OAuth user ID
            email: User email from Google
            name: User display name
            picture: Profile picture URL
        """
        if user_id not in self.user_profiles:
            self.user_profiles[user_id] = {
                "email": email or "",
                "name": name or "",
                "picture": picture or "",
                "accepted_destinations": [],
                "rejected_destinations": [],
                "interests": [],
                "budget_preferences": [],
                "interaction_count": 0,
                "opt_out": False
            }
        else:
            # Update Google profile data if provided
            if email:
                self.user_profiles[user_id]["email"] = email
            if name:
                self.user_profiles[user_id]["name"] = name
            if picture:
                self.user_profiles[user_id]["picture"] = picture
        
        self.save_data()
    
    def set_opt_out(self, user_id: str, opt_out: bool):
        """
        Set user preference learning opt-out status.
        
        Args:
            user_id: User ID
            opt_out: True to disable preference learning
        """
        if user_id in self.user_profiles:
            self.user_profiles[user_id]["opt_out"] = opt_out
            self.save_data()
    
    def export_user_data(self, user_id: str) -> Dict[str, Any]:
        """
        Export all user data for GDPR compliance.
        
        Args:
            user_id: User ID
        
        Returns:
            Complete user data package
        """
        user_interactions = [
            asdict(interaction) for interaction in self.interactions
            if interaction.user_id == user_id
        ]
        
        profile = self.user_profiles.get(user_id, {})
        
        return {
            "user_id": user_id,
            "profile": profile,
            "interactions": user_interactions,
            "total_interactions": len(user_interactions),
            "export_timestamp": datetime.now().isoformat()
        }
    
    def delete_user_data(self, user_id: str):
        """
        Delete all user data (GDPR right to be forgotten).
        
        Args:
            user_id: User ID
        """
        # Remove all interactions
        self.interactions = [
            interaction for interaction in self.interactions
            if interaction.user_id != user_id
        ]
        
        # Remove user profile
        if user_id in self.user_profiles:
            del self.user_profiles[user_id]
        
        self.save_data()
        print(f"🗑️ Deleted all data for user {user_id}")
    
    def get_similar_users(self, user_id: str, top_k: int = 5) -> List[tuple]:
        """
        Find similar users using Jaccard similarity.
        
        Args:
            user_id: Target user ID
            top_k: Number of similar users to return
        
        Returns:
            List of (user_id, similarity_score) tuples
        """
        if user_id not in self.user_profiles:
            return []
        
        target_profile = self.user_profiles[user_id]
        target_destinations = set(target_profile.get("accepted_destinations", []))
        target_interests = set(target_profile.get("interests", []))
        
        if not target_destinations and not target_interests:
            return []
        
        similarities = []
        
        for other_id, other_profile in self.user_profiles.items():
            if other_id == user_id:
                continue
            
            other_destinations = set(other_profile.get("accepted_destinations", []))
            other_interests = set(other_profile.get("interests", []))
            
            # Calculate Jaccard similarity for destinations
            dest_similarity = self._jaccard_similarity(target_destinations, other_destinations)
            
            # Calculate Jaccard similarity for interests
            interest_similarity = self._jaccard_similarity(target_interests, other_interests)
            
            # Combined similarity (weighted average)
            combined_similarity = (0.6 * dest_similarity) + (0.4 * interest_similarity)
            
            if combined_similarity > 0:
                similarities.append((other_id, combined_similarity))
        
        # Sort by similarity and return top K
        similarities.sort(key=lambda x: x[1], reverse=True)
        return similarities[:top_k]
    
    def _jaccard_similarity(self, set1: Set, set2: Set) -> float:
        """
        Calculate Jaccard similarity between two sets.
        
        Formula: |A ∩ B| / |A ∪ B|
        
        Args:
            set1: First set
            set2: Second set
        
        Returns:
            Similarity score between 0 and 1
        """
        if not set1 or not set2:
            return 0.0
        
        intersection = len(set1.intersection(set2))
        union = len(set1.union(set2))
        
        return intersection / union if union > 0 else 0.0
    
    def recommend_destinations(self, user_id: str, top_n: int = 3) -> List[Dict[str, Any]]:
        """
        Recommend destinations based on similar users.
        
        Args:
            user_id: Target user ID
            top_n: Number of recommendations to return
        
        Returns:
            List of recommended destinations with scores
        """
        # Find similar users
        similar_users = self.get_similar_users(user_id, top_k=10)
        
        if not similar_users:
            return []
        
        # Get destinations from similar users
        destination_scores = {}
        
        for similar_user_id, similarity in similar_users:
            similar_profile = self.user_profiles[similar_user_id]
            accepted_destinations = similar_profile.get("accepted_destinations", [])
            
            for destination in accepted_destinations:
                # Skip if user has already interacted with this destination
                if user_id in self.user_profiles:
                    user_profile = self.user_profiles[user_id]
                    if destination in user_profile.get("accepted_destinations", []):
                        continue
                    if destination in user_profile.get("rejected_destinations", []):
                        continue
                
                # Add weighted score
                if destination not in destination_scores:
                    destination_scores[destination] = 0.0
                
                destination_scores[destination] += similarity
        
        # Sort by score and return top N
        recommendations = [
            {
                "destination": dest,
                "score": score,
                "reason": f"Recommended based on {len(similar_users)} similar users"
            }
            for dest, score in sorted(destination_scores.items(), key=lambda x: x[1], reverse=True)
        ]
        
        return recommendations[:top_n]
    
    def get_user_insights(self, user_id: str) -> Dict[str, Any]:
        """
        Get insights about a user's preferences.
        
        Args:
            user_id: User ID
        
        Returns:
            Dictionary with user insights
        """
        if user_id not in self.user_profiles:
            return {
                "exists": False,
                "message": "No interaction history found"
            }
        
        profile = self.user_profiles[user_id]
        
        # Find similar users
        similar_users = self.get_similar_users(user_id, top_k=3)
        
        return {
            "exists": True,
            "interaction_count": profile.get("interaction_count", 0),
            "accepted_destinations": profile.get("accepted_destinations", []),
            "rejected_destinations": profile.get("rejected_destinations", []),
            "interests": profile.get("interests", []),
            "similar_users_count": len(similar_users),
            "top_similar_users": [
                {"user_id": uid, "similarity": round(sim, 2)}
                for uid, sim in similar_users
            ]
        }
    
    def extract_preferences(self, user_id: str) -> Dict[str, Any]:
        """
        Extract learned preferences for prompt enhancement.
        
        Args:
            user_id: User ID
        
        Returns:
            Dictionary with extracted preferences
        """
        insights = self.get_user_insights(user_id)
        
        if not insights.get("exists"):
            return {}
        
        # Get recommendations
        recommendations = self.recommend_destinations(user_id, top_n=5)
        
        return {
            "preferred_interests": insights.get("interests", []),
            "liked_destinations": insights.get("accepted_destinations", []),
            "disliked_destinations": insights.get("rejected_destinations", []),
            "recommended_destinations": [r["destination"] for r in recommendations],
            "experience_level": "experienced" if insights.get("interaction_count", 0) > 5 else "new"
        }


# Singleton instance
_preference_learner = None

def get_preference_learner() -> PreferenceLearner:
    """Get the global preference learner instance."""
    global _preference_learner
    if _preference_learner is None:
        _preference_learner = PreferenceLearner()
    return _preference_learner
