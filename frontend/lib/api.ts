const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

export interface Preferences {
    interests: string;
    budget_level: string;
    duration: number;
    season: string;
    budget_limit: number;
    dietary_restrictions: string[];
}

export interface ResearchMetrics {
    csr: number;
    constraints_total: number;
    constraints_satisfied: number;
    hallucination_rate: number;
    entities_total: number;
    entities_verified: number;
    entities_invalid: number;
    total_tokens: number;
    tokens_by_agent: Record<string, number>;
    total_latency_seconds: number;
    latency_by_agent: Record<string, number>;
    iteration_count: number;
    conflicts_detected: number;
    conflicts_resolved: number;
    is_complete: boolean;
}

export interface AgentTrace {
    agent_name: string;
    agent_type: string;
    status: string;
    start_time: string;
    end_time: string;
    duration_seconds: number;
    input_summary: string;
    output_summary: string;
    model_name?: string;
    tokens_used?: number;
    error_message?: string;
    children?: any[];
}

export interface PlanResponse {
    success: boolean;
    destination: string | null;
    destinations: any[];
    weather: any | null;
    itinerary: any | null;
    budget: any | null;
    places: any[];
    flights: any[];
    hotels: any[];
    conflicts: any[];
    metrics: {
        iteration_count: number;
        is_complete: boolean;
    };
    research_metrics?: ResearchMetrics;
    traces?: AgentTrace[];
    debate_transcript?: any;
}


export async function generatePlan(preferences: Preferences): Promise<PlanResponse> {
    const response = await fetch(`${API_BASE_URL}/api/plan`, {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
        },
        body: JSON.stringify(preferences),
    });

    if (!response.ok) {
        throw new Error(`API error: ${response.statusText}`);
    }

    return response.json();
}

// Linear planner (baseline for A/B comparison - NO self-healing)
export async function generateLinearPlan(preferences: Preferences): Promise<PlanResponse> {
    const response = await fetch(`${API_BASE_URL}/api/plan/linear`, {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
        },
        body: JSON.stringify(preferences),
    });

    if (!response.ok) {
        throw new Error(`API error: ${response.statusText}`);
    }

    return response.json();
}


export async function getDestinations(preferences: Partial<Preferences>) {
    const response = await fetch(`${API_BASE_URL}/api/destination`, {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
        },
        body: JSON.stringify(preferences),
    });

    if (!response.ok) {
        throw new Error(`API error: ${response.statusText}`);
    }

    return response.json();
}

export async function getWeather(city: string, days: number = 7) {
    const response = await fetch(`${API_BASE_URL}/api/weather/${encodeURIComponent(city)}?days=${days}`);

    if (!response.ok) {
        throw new Error(`API error: ${response.statusText}`);
    }

    return response.json();
}

export function createWebSocket(): WebSocket {
    return new WebSocket(`${API_BASE_URL.replace('http', 'ws')}/ws/agents`);
}

// ============ PREFERENCE LEARNER API ============

export interface InteractionRequest {
    user_id: string;
    destination: string;
    action: 'accepted' | 'rejected' | 'rated' | 'viewed';
    rating?: number;
    metadata?: Record<string, any>;
}

export async function recordInteraction(request: InteractionRequest): Promise<any> {
    const response = await fetch(`${API_BASE_URL}/api/preferences/record`, {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
        },
        body: JSON.stringify(request),
    });

    if (!response.ok) {
        throw new Error(`API error: ${response.statusText}`);
    }

    return response.json();
}

export async function getRecommendations(userId: string, topN: number = 3): Promise<any> {
    const response = await fetch(`${API_BASE_URL}/api/preferences/${userId}/recommendations?top_n=${topN}`);

    if (!response.ok) {
        throw new Error(`API error: ${response.statusText}`);
    }

    return response.json();
}

export async function getUserInsights(userId: string): Promise<any> {
    const response = await fetch(`${API_BASE_URL}/api/preferences/${userId}/insights`);

    if (!response.ok) {
        throw new Error(`API error: ${response.statusText}`);
    }

    return response.json();
}

export async function getPreferenceStats(): Promise<any> {
    const response = await fetch(`${API_BASE_URL}/api/preferences/stats`);

    if (!response.ok) {
        throw new Error(`API error: ${response.statusText}`);
    }

    return response.json();
}

// Helper to generate a simple user ID (persist in localStorage)
export function getUserId(): string {
    if (typeof window === 'undefined') return 'anonymous';

    let userId = localStorage.getItem('dynamotrip_user_id');
    if (!userId) {
        userId = 'user_' + Math.random().toString(36).substring(2, 9);
        localStorage.setItem('dynamotrip_user_id', userId);
    }
    return userId;
}

// ===== PREFERENCE LEARNER API =====

export interface UserProfile {
    exists: boolean;
    interaction_count: number;
    accepted_destinations: string[];
    rejected_destinations: string[];
    interests: string[];
    similar_users_count: number;
    top_similar_users: Array<{ user_id: string; similarity: number }>;
}

export interface UserInteraction {
    destination: string;
    action: string;
    rating?: number;
    timestamp: string;
    metadata: any;
}

export async function trackEvent(
    userId: string,
    eventType: string,
    destination?: string,
    metadata?: any
): Promise<{ success: boolean }> {
    const response = await fetch(`${API_BASE_URL}/api/preferences/track-event`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ user_id: userId, event_type: eventType, destination, metadata })
    });
    return response.json();
}

export async function submitFeedback(
    userId: string,
    destination: string,
    rating: number,
    feedbackTags?: string[],
    comments?: string
): Promise<{ success: boolean }> {
    const response = await fetch(`${API_BASE_URL}/api/preferences/feedback`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ user_id: userId, destination, rating, feedback_tags: feedbackTags, comments })
    });
    return response.json();
}

export async function getUserProfile(userId: string): Promise<UserProfile> {
    const response = await fetch(`${API_BASE_URL}/api/preferences/${userId}/insights`);
    const data = await response.json();
    return data.insights || {};
}

export async function getUserHistory(userId: string, limit = 20): Promise<{ history: UserInteraction[]; total_count: number }> {
    const response = await fetch(`${API_BASE_URL}/api/preferences/history/${userId}?limit=${limit}`);
    return response.json();
}

export async function updateUserProfile(
    userId: string,
    email?: string,
    name?: string,
    picture?: string
): Promise<{ success: boolean }> {
    const response = await fetch(`${API_BASE_URL}/api/preferences/update-profile`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ user_id: userId, email, name, picture })
    });
    return response.json();
}

export async function setOptOut(userId: string, optOut: boolean): Promise<{ success: boolean }> {
    const response = await fetch(`${API_BASE_URL}/api/preferences/opt-out`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ user_id: userId, opt_out: optOut })
    });
    return response.json();
}

export async function exportUserData(userId: string): Promise<Blob> {
    const response = await fetch(`${API_BASE_URL}/api/preferences/export/${userId}`);
    return response.blob();
}

export async function deleteUserData(userId: string): Promise<{ success: boolean }> {
    const response = await fetch(`${API_BASE_URL}/api/preferences/delete/${userId}`, {
        method: 'DELETE'
    });
    return response.json();
}

