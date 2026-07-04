'use client';

import React, { useState, useEffect } from 'react';
import { getUserInsights, getRecommendations, getUserId } from '@/lib/api';

interface UserInsightsPanelProps {
    onSelectRecommendation?: (destination: string) => void;
}

export default function UserInsightsPanel({ onSelectRecommendation }: UserInsightsPanelProps) {
    const [insights, setInsights] = useState<any>(null);
    const [recommendations, setRecommendations] = useState<any[]>([]);
    const [similarUsers, setSimilarUsers] = useState<any[]>([]);
    const [loading, setLoading] = useState(true);
    const userId = typeof window !== 'undefined' ? getUserId() : 'anonymous';

    useEffect(() => {
        async function loadData() {
            try {
                setLoading(true);

                const [insightsData, recsData] = await Promise.all([
                    getUserInsights(userId),
                    getRecommendations(userId, 3)
                ]);

                setInsights(insightsData);
                setRecommendations(recsData.recommendations || []);
                setSimilarUsers(recsData.similar_users || []);
            } catch (e) {
                console.warn('Could not load user insights:', e);
            } finally {
                setLoading(false);
            }
        }

        loadData();
    }, [userId]);

    if (loading) {
        return (
            <div className="bg-gradient-to-br from-indigo-900 to-purple-900 rounded-2xl p-6 shadow-xl text-white mb-8 animate-pulse">
                <div className="h-6 bg-white/20 rounded w-1/3 mb-4"></div>
                <div className="h-20 bg-white/10 rounded"></div>
            </div>
        );
    }

    const hasInteractions = insights?.insights?.total_interactions > 0;

    return (
        <div className="bg-gradient-to-br from-indigo-900 to-purple-900 rounded-2xl p-6 shadow-xl text-white mb-8">
            <h3 className="text-xl font-bold mb-4 flex items-center gap-2">
                🧠 Your Travel Profile
                <span className="text-xs font-normal text-indigo-300 ml-2">
                    (Preference Learning)
                </span>
            </h3>

            {!hasInteractions ? (
                <div className="text-center py-8 text-indigo-200">
                    <div className="text-4xl mb-4">👋</div>
                    <p className="text-lg font-medium">Welcome, new traveler!</p>
                    <p className="text-sm text-indigo-300/70">
                        Select destinations to build your personalized profile.
                    </p>
                </div>
            ) : (
                <div className="grid md:grid-cols-3 gap-6">
                    {/* User Stats */}
                    <div className="bg-white/10 rounded-xl p-4">
                        <div className="text-xs text-indigo-300 uppercase tracking-wider mb-2">
                            Your Stats
                        </div>
                        <div className="space-y-2">
                            <div className="flex justify-between">
                                <span className="text-indigo-200">Trips Planned</span>
                                <span className="font-bold">{insights?.insights?.total_interactions || 0}</span>
                            </div>
                            <div className="flex justify-between">
                                <span className="text-indigo-200">Destinations</span>
                                <span className="font-bold">{insights?.insights?.unique_destinations || 0}</span>
                            </div>
                            <div className="flex justify-between">
                                <span className="text-indigo-200">Avg Rating</span>
                                <span className="font-bold">
                                    {insights?.insights?.average_rating?.toFixed(1) || '-'} ⭐
                                </span>
                            </div>
                        </div>
                    </div>

                    {/* Favorite Destinations */}
                    <div className="bg-white/10 rounded-xl p-4">
                        <div className="text-xs text-indigo-300 uppercase tracking-wider mb-2">
                            Favorite Destinations
                        </div>
                        <div className="space-y-1">
                            {insights?.insights?.top_destinations?.slice(0, 3).map((dest: any, i: number) => (
                                <div key={i} className="flex items-center gap-2 text-sm">
                                    <span className="text-lg">{['🥇', '🥈', '🥉'][i]}</span>
                                    <span className="truncate">{dest.destination}</span>
                                    <span className="text-indigo-400 text-xs">×{dest.count}</span>
                                </div>
                            )) || <span className="text-indigo-300/50">No favorites yet</span>}
                        </div>
                    </div>

                    {/* Personalized Recommendations */}
                    <div className="bg-white/10 rounded-xl p-4">
                        <div className="text-xs text-indigo-300 uppercase tracking-wider mb-2">
                            🎯 Recommended for You
                        </div>
                        <div className="space-y-2">
                            {recommendations.length > 0 ? (
                                recommendations.map((rec: any, i: number) => (
                                    <button
                                        key={i}
                                        onClick={() => onSelectRecommendation?.(rec.destination)}
                                        className="w-full text-left px-3 py-2 bg-white/10 hover:bg-white/20 rounded-lg transition text-sm"
                                    >
                                        <span className="font-medium">{rec.destination}</span>
                                        <span className="text-indigo-300 text-xs ml-2">
                                            Score: {rec.score?.toFixed(2)}
                                        </span>
                                    </button>
                                ))
                            ) : (
                                <span className="text-indigo-300/50 text-sm">
                                    Keep exploring to get recommendations!
                                </span>
                            )}
                        </div>
                    </div>
                </div>
            )}

            {/* Similar Users */}
            {similarUsers.length > 0 && (
                <div className="mt-4 pt-4 border-t border-white/10 flex items-center gap-4 text-xs text-indigo-300">
                    <span>Similar travelers:</span>
                    {similarUsers.map((user, i) => (
                        <span key={i} className="bg-white/10 px-2 py-1 rounded">
                            {user.user_id} ({(user.similarity * 100).toFixed(0)}% match)
                        </span>
                    ))}
                </div>
            )}

            <div className="mt-4 text-xs text-indigo-400/50 text-center">
                User ID: {userId}
            </div>
        </div>
    );
}
