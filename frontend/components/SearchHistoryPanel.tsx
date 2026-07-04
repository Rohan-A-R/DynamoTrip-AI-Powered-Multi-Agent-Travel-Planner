"use client";

import { useEffect, useState } from 'react';
import { getUserHistory, type UserInteraction } from '../lib/api';

interface SearchHistoryPanelProps {
    userId: string;
}

export default function SearchHistoryPanel({ userId }: SearchHistoryPanelProps) {
    const [history, setHistory] = useState<UserInteraction[]>([]);
    const [loading, setLoading] = useState(true);

    useEffect(() => {
        loadHistory();
    }, [userId]);

    const loadHistory = async () => {
        try {
            const data = await getUserHistory(userId, 10);
            setHistory(data.history || []);
        } catch (error) {
            console.error('Failed to load history:', error);
        } finally {
            setLoading(false);
        }
    };

    const formatDate = (timestamp: string) => {
        const date = new Date(timestamp);
        return date.toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' });
    };

    const getActionIcon = (action: string) => {
        switch (action) {
            case 'accepted': return '✅';
            case 'rejected': return '❌';
            case 'rated': return '⭐';
            case 'viewed': return '👁️';
            case 'searched': return '🔍';
            default: return '📍';
        }
    };

    const getActionLabel = (action: string) => {
        switch (action) {
            case 'accepted': return 'Planned';
            case 'rejected': return 'Skipped';
            case 'rated': return 'Rated';
            case 'viewed': return 'Viewed';
            case 'searched': return 'Searched';
            default: return action;
        }
    };

    if (loading) {
        return (
            <div className="bg-white rounded-2xl shadow-lg p-6 animate-pulse">
                <div className="h-6 bg-gray-200 rounded w-1/2 mb-4"></div>
                {[1, 2, 3].map((i) => (
                    <div key={i} className="h-16 bg-gray-100 rounded mb-2"></div>
                ))}
            </div>
        );
    }

    if (history.length === 0) {
        return (
            <div className="bg-gradient-to-br from-blue-50 to-indigo-50 rounded-2xl shadow-lg p-6 border border-blue-100">
                <div className="text-center">
                    <div className="text-5xl mb-3">📜</div>
                    <h3 className="text-xl font-semibold text-gray-800 mb-2">No History Yet</h3>
                    <p className="text-gray-600">
                        Your search history will appear here
                    </p>
                </div>
            </div>
        );
    }

    return (
        <div className="bg-white rounded-2xl shadow-xl p-6 border border-blue-100">
            <h2 className="text-2xl font-bold text-gray-800 mb-4 flex items-center gap-2">
                <span className="text-3xl">📜</span>
                Recent Activity
            </h2>

            <div className="space-y-3">
                {history.map((item, idx) => (
                    <div
                        key={idx}
                        className="bg-gradient-to-r from-gray-50 to-white rounded-xl p-4 border border-gray-200 hover:shadow-md transition"
                    >
                        <div className="flex items-start justify-between">
                            <div className="flex-1">
                                <div className="flex items-center gap-2 mb-1">
                                    <span className="text-xl">{getActionIcon(item.action)}</span>
                                    <span className="font-semibold text-gray-800">
                                        {item.destination}
                                    </span>
                                    {item.rating && (
                                        <span className="text-yellow-500">
                                            {'⭐'.repeat(Math.round(item.rating))}
                                        </span>
                                    )}
                                </div>
                                <div className="flex items-center gap-3 text-sm text-gray-600">
                                    <span className="px-2 py-0.5 bg-gray-100 rounded text-xs font-medium">
                                        {getActionLabel(item.action)}
                                    </span>
                                    <span>🗓️ {formatDate(item.timestamp)}</span>
                                </div>

                                {/* Show metadata if available */}
                                {item.metadata && item.metadata.interests && (
                                    <div className="mt-2 text-xs text-gray-500">
                                        Interests: {item.metadata.interests}
                                    </div>
                                )}
                            </div>
                        </div>
                    </div>
                ))}
            </div>

            {history.length >= 10 && (
                <div className="mt-4 text-center">
                    <p className="text-sm text-gray-500">Showing 10 most recent activities</p>
                </div>
            )}
        </div>
    );
}
