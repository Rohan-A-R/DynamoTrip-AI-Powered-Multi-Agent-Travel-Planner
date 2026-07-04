"use client";

import { useEffect, useState } from 'react';
import { getUserId } from '../lib/api';

interface RecommendedDestination {
    destination: string;
    tag: string;
    estimatedBudget: number;
    photoUrl: string;
    score: number;
    reason?: string;
}

interface RecommendedDestinationsProps {
    onPlanDestination: (destination: string) => void;
}

export default function RecommendedDestinations({ onPlanDestination }: RecommendedDestinationsProps) {
    const [recommendations, setRecommendations] = useState<RecommendedDestination[]>([]);
    const [loading, setLoading] = useState(true);
    const [source, setSource] = useState<string>('');

    useEffect(() => {
        loadRecommendations();
    }, []);

    const loadRecommendations = async () => {
        try {
            const userId = getUserId();
            const response = await fetch(`http://localhost:8000/api/preferences/${userId}/personalized-recommendations?top_n=3`);
            const data = await response.json();

            if (data.recommendations && data.recommendations.length > 0) {
                setRecommendations(data.recommendations);
                setSource(data.source || '');
            }
        } catch (error) {
            console.error('Failed to load recommendations:', error);
        } finally {
            setLoading(false);
        }
    };

    // Don't show if no recommendations
    if (!loading && recommendations.length === 0) {
        return null;
    }

    if (loading) {
        return (
            <div className="mb-12">
                <div className="flex items-center gap-2 mb-6">
                    <span className="text-2xl">🌟</span>
                    <h3 className="text-xl font-bold text-foreground" style={{ fontFamily: 'Playfair Display, serif' }}>
                        Recommended for You
                    </h3>
                </div>
                <div className="grid md:grid-cols-3 gap-6">
                    {[1, 2, 3].map((i) => (
                        <div key={i} className="bg-card rounded-2xl overflow-hidden shadow-card animate-pulse">
                            <div className="h-40 bg-gray-200"></div>
                            <div className="p-4">
                                <div className="h-5 bg-gray-200 rounded w-3/4 mb-2"></div>
                                <div className="h-4 bg-gray-100 rounded w-1/2"></div>
                            </div>
                        </div>
                    ))}
                </div>
            </div>
        );
    }

    return (
        <div className="mb-12">
            <div className="flex items-center gap-2 mb-6">
                <span className="text-2xl">🌟</span>
                <h3 className="text-xl font-bold text-foreground" style={{ fontFamily: 'Playfair Display, serif' }}>
                    Recommended for You
                </h3>
                <span className="text-sm text-muted-foreground ml-2">
                    {source === 'gemini_ai' ? '🤖 AI-powered picks' : 'Based on your travel history'}
                </span>
            </div>

            <div className="grid md:grid-cols-3 gap-6">
                {recommendations.map((dest, idx) => (
                    <div
                        key={idx}
                        className="bg-card rounded-2xl overflow-hidden shadow-card hover:shadow-elevated transition-all duration-300 group cursor-pointer border border-border"
                        onClick={() => onPlanDestination(dest.destination)}
                    >
                        {/* Photo */}
                        <div className="relative h-40 overflow-hidden">
                            <img
                                src={dest.photoUrl || `https://source.unsplash.com/400x300/?${encodeURIComponent(dest.destination)},travel`}
                                alt={dest.destination}
                                className="w-full h-full object-cover group-hover:scale-110 transition-transform duration-500"
                            />
                            <div className="absolute inset-0 bg-gradient-to-t from-black/60 to-transparent"></div>

                            {/* Tag */}
                            <div className="absolute top-3 left-3">
                                <span className="px-3 py-1 bg-white/90 backdrop-blur-sm rounded-full text-xs font-medium text-foreground">
                                    {dest.tag}
                                </span>
                            </div>

                            {/* Match Score */}
                            <div className="absolute top-3 right-3">
                                <span className="px-2 py-1 bg-primary/90 backdrop-blur-sm rounded-full text-xs font-medium text-white">
                                    {Math.round(dest.score * 100)}% match
                                </span>
                            </div>
                        </div>

                        {/* Content */}
                        <div className="p-4">
                            <h4 className="text-lg font-bold text-foreground mb-1" style={{ fontFamily: 'Playfair Display, serif' }}>
                                {dest.destination}
                            </h4>
                            {dest.reason && (
                                <p className="text-xs text-muted-foreground mb-2 line-clamp-2">{dest.reason}</p>
                            )}
                            <div className="flex items-center justify-between">
                                <span className="text-primary font-semibold">
                                    ${dest.estimatedBudget.toLocaleString()}
                                </span>
                                <button
                                    className="px-4 py-1.5 bg-gradient-to-r from-primary to-terracotta text-white text-sm font-medium rounded-full hover:shadow-md transition-all"
                                    onClick={(e) => {
                                        e.stopPropagation();
                                        onPlanDestination(dest.destination);
                                    }}
                                >
                                    Plan Trip →
                                </button>
                            </div>
                        </div>
                    </div>
                ))}
            </div>
        </div>
    );
}
