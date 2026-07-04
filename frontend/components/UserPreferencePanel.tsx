"use client";

import { useEffect, useState } from 'react';
import { getUserProfile, setOptOut, exportUserData, deleteUserData, type UserProfile } from '../lib/api';

interface UserPreferencePanelProps {
    userId: string;
}

export default function UserPreferencePanel({ userId }: UserPreferencePanelProps) {
    const [profile, setProfile] = useState<UserProfile | null>(null);
    const [loading, setLoading] = useState(true);
    const [optedOut, setOptedOut] = useState(false);

    useEffect(() => {
        loadProfile();
    }, [userId]);

    const loadProfile = async () => {
        try {
            const data = await getUserProfile(userId);
            setProfile(data);
        } catch (error) {
            console.error('Failed to load profile:', error);
        } finally {
            setLoading(false);
        }
    };

    const handleOptOut = async () => {
        const newOptOut = !optedOut;
        await setOptOut(userId, newOptOut);
        setOptedOut(newOptOut);
    };

    const handleExport = async () => {
        const blob = await exportUserData(userId);
        const url = window.URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `dynamotrip_data_${userId}.json`;
        a.click();
    };

    const handleDelete = async () => {
        if (confirm('Are you sure? This will permanently delete all your data.')) {
            await deleteUserData(userId);
            setProfile(null);
            alert('All data deleted successfully');
        }
    };

    if (loading) {
        return (
            <div className="bg-white rounded-2xl shadow-lg p-6 animate-pulse">
                <div className="h-6 bg-gray-200 rounded w-1/2 mb-4"></div>
                <div className="h-4 bg-gray-200 rounded w-3/4"></div>
            </div>
        );
    }

    if (!profile || !profile.exists) {
        return (
            <div className="bg-gradient-to-br from-orange-50 to-coral-50 rounded-2xl shadow-lg p-6 border border-orange-100">
                <div className="text-center">
                    <div className="text-5xl mb-3">🧳</div>
                    <h3 className="text-xl font-semibold text-gray-800 mb-2">Welcome, Traveler!</h3>
                    <p className="text-gray-600">
                        Plan your first trip to start building your travel profile
                    </p>
                </div>
            </div>
        );
    }

    const budgetStyle = profile.interaction_count > 10 ? 'Seasoned Explorer' :
        profile.interaction_count > 5 ? 'Frequent Wanderer' : 'New Adventurer';

    return (
        <div className="bg-white rounded-2xl shadow-xl p-6 border border-orange-100">
            <div className="flex items-center justify-between mb-6">
                <h2 className="text-2xl font-bold text-gray-800 flex items-center gap-2">
                    <span className="text-3xl">🧳</span>
                    Your Travel Profile
                </h2>
                <div className="flex gap-2">
                    <button
                        onClick={handleExport}
                        className="px-3 py-1 bg-blue-100 text-blue-700 rounded-lg text-sm hover:bg-blue-200 transition"
                        title="Export your data"
                    >
                        📥 Export
                    </button>
                    <button
                        onClick={handleDelete}
                        className="px-3 py-1 bg-red-100 text-red-700 rounded-lg text-sm hover:bg-red-200 transition"
                        title="Delete all data"
                    >
                        🗑️ Delete
                    </button>
                </div>
            </div>

            {/* Profile Stats */}
            <div className="grid grid-cols-2 gap-4 mb-6">
                <div className="bg-gradient-to-br from-orange-50 to-coral-50 rounded-xl p-4">
                    <div className="text-sm text-gray-600 mb-1">Travel Style</div>
                    <div className="text-lg font-semibold text-orange-600">{budgetStyle}</div>
                </div>
                <div className="bg-gradient-to-br from-blue-50 to-indigo-50 rounded-xl p-4">
                    <div className="text-sm text-gray-600 mb-1">Trips Planned</div>
                    <div className="text-lg font-semibold text-blue-600">{profile.interaction_count}</div>
                </div>
            </div>

            {/* Interests */}
            {profile.interests && profile.interests.length > 0 && (
                <div className="mb-6">
                    <h3 className="text-md font-semibold text-gray-700 mb-2 flex items-center gap-2">
                        ✨ Your Interests
                    </h3>
                    <div className="flex flex-wrap gap-2">
                        {profile.interests.map((interest, idx) => (
                            <span
                                key={idx}
                                className="px-3 py-1 bg-orange-100 text-orange-700 rounded-full text-sm font-medium"
                            >
                                {interest}
                            </span>
                        ))}
                    </div>
                </div>
            )}

            {/* Favorite Destinations */}
            {profile.accepted_destinations && profile.accepted_destinations.length > 0 && (
                <div className="mb-6">
                    <h3 className="text-md font-semibold text-gray-700 mb-2 flex items-center gap-2">
                        📍 Places You've Loved
                    </h3>
                    <div className="space-y-2">
                        {profile.accepted_destinations.slice(0, 5).map((dest, idx) => (
                            <div key={idx} className="flex items-center gap-2 text-gray-700">
                                <span className="text-orange-500">•</span>
                                <span>{dest}</span>
                                <span className="text-yellow-500">⭐⭐⭐⭐⭐</span>
                            </div>
                        ))}
                    </div>
                </div>
            )}

            {/* Similar Travelers */}
            {profile.similar_users_count > 0 && (
                <div className="mb-6">
                    <h3 className="text-md font-semibold text-gray-700 mb-2 flex items-center gap-2">
                        👥 Similar Travelers
                    </h3>
                    <div className="text-sm text-gray-600">
                        Found {profile.similar_users_count} travelers with similar tastes
                    </div>
                    <div className="mt-2 space-y-1">
                        {profile.top_similar_users.slice(0, 3).map((user, idx) => (
                            <div key={idx} className="text-sm text-gray-600">
                                • User #{user.user_id.slice(-6)} ({Math.round(user.similarity * 100)}% match)
                            </div>
                        ))}
                    </div>
                </div>
            )}

            {/* Privacy Controls */}
            <div className="pt-4 border-t border-gray-200">
                <h3 className="text-md font-semibold text-gray-700 mb-3">🔒 Privacy Settings</h3>
                <label className="flex items-center gap-3 cursor-pointer">
                    <input
                        type="checkbox"
                        checked={optedOut}
                        onChange={handleOptOut}
                        className="w-4 h-4 text-orange-500 rounded focus:ring-orange-500"
                    />
                    <span className="text-sm text-gray-600">
                        Disable personalized recommendations
                    </span>
                </label>
                <p className="text-xs text-gray-500 mt-2 ml-7">
                    When enabled, we won't track your preferences or suggest destinations
                </p>
            </div>
        </div>
    );
}
