'use client';

import React, { useState } from 'react';

interface Preferences {
    interests: string;
    budget_level: string;
    duration: number;
    season: string;
    budget_limit: number;
    dietary_restrictions: string[];
}

interface PreferenceFormProps {
    onSubmit: (preferences: Preferences) => void;
    isLoading?: boolean;
}

export default function PreferenceForm({ onSubmit, isLoading }: PreferenceFormProps) {
    const [preferences, setPreferences] = useState<Preferences>({
        interests: '',
        budget_level: 'Medium',
        duration: 7,
        season: 'Summer',
        budget_limit: 2000,
        dietary_restrictions: [],
    });

    const handleSubmit = (e: React.FormEvent) => {
        e.preventDefault();
        onSubmit(preferences);
    };

    return (
        <form onSubmit={handleSubmit} className="bg-gray-800 rounded-xl p-6 space-y-6">
            <h2 className="text-2xl font-bold text-white flex items-center gap-2">
                🎯 Your Preferences
            </h2>

            {/* Interests */}
            <div>
                <label className="block text-gray-300 text-sm font-medium mb-2">
                    What are your interests?
                </label>
                <textarea
                    value={preferences.interests}
                    onChange={(e) => setPreferences({ ...preferences, interests: e.target.value })}
                    placeholder="e.g., beaches, history, food, adventure..."
                    className="w-full px-4 py-3 bg-gray-700 border border-gray-600 rounded-lg text-white placeholder-gray-400 focus:outline-none focus:border-purple-500 focus:ring-1 focus:ring-purple-500"
                    rows={3}
                    required
                />
            </div>

            {/* Budget Level & Duration */}
            <div className="grid grid-cols-2 gap-4">
                <div>
                    <label className="block text-gray-300 text-sm font-medium mb-2">
                        Budget Level
                    </label>
                    <select
                        value={preferences.budget_level}
                        onChange={(e) => setPreferences({ ...preferences, budget_level: e.target.value })}
                        className="w-full px-4 py-3 bg-gray-700 border border-gray-600 rounded-lg text-white focus:outline-none focus:border-purple-500"
                    >
                        <option value="Low">💵 Low</option>
                        <option value="Medium">💰 Medium</option>
                        <option value="High">💎 High</option>
                    </select>
                </div>

                <div>
                    <label className="block text-gray-300 text-sm font-medium mb-2">
                        Duration (days)
                    </label>
                    <input
                        type="number"
                        value={preferences.duration}
                        onChange={(e) => setPreferences({ ...preferences, duration: parseInt(e.target.value) })}
                        min={1}
                        max={30}
                        className="w-full px-4 py-3 bg-gray-700 border border-gray-600 rounded-lg text-white focus:outline-none focus:border-purple-500"
                    />
                </div>
            </div>

            {/* Season & Budget Limit */}
            <div className="grid grid-cols-2 gap-4">
                <div>
                    <label className="block text-gray-300 text-sm font-medium mb-2">
                        Preferred Season
                    </label>
                    <select
                        value={preferences.season}
                        onChange={(e) => setPreferences({ ...preferences, season: e.target.value })}
                        className="w-full px-4 py-3 bg-gray-700 border border-gray-600 rounded-lg text-white focus:outline-none focus:border-purple-500"
                    >
                        <option value="Spring">🌸 Spring</option>
                        <option value="Summer">☀️ Summer</option>
                        <option value="Fall">🍂 Fall</option>
                        <option value="Winter">❄️ Winter</option>
                    </select>
                </div>

                <div>
                    <label className="block text-gray-300 text-sm font-medium mb-2">
                        Budget Limit ($)
                    </label>
                    <input
                        type="number"
                        value={preferences.budget_limit}
                        onChange={(e) => setPreferences({ ...preferences, budget_limit: parseInt(e.target.value) })}
                        min={100}
                        max={50000}
                        step={100}
                        className="w-full px-4 py-3 bg-gray-700 border border-gray-600 rounded-lg text-white focus:outline-none focus:border-purple-500"
                    />
                </div>
            </div>

            {/* Dietary Restrictions */}
            <div>
                <label className="block text-gray-300 text-sm font-medium mb-2">
                    Dietary Restrictions
                </label>
                <div className="flex flex-wrap gap-2">
                    {['Vegetarian', 'Vegan', 'Halal', 'Kosher', 'Gluten-Free'].map((diet) => (
                        <button
                            key={diet}
                            type="button"
                            onClick={() => {
                                const current = preferences.dietary_restrictions;
                                if (current.includes(diet)) {
                                    setPreferences({
                                        ...preferences,
                                        dietary_restrictions: current.filter((d) => d !== diet),
                                    });
                                } else {
                                    setPreferences({
                                        ...preferences,
                                        dietary_restrictions: [...current, diet],
                                    });
                                }
                            }}
                            className={`px-3 py-1 rounded-full text-sm font-medium transition-colors ${preferences.dietary_restrictions.includes(diet)
                                    ? 'bg-purple-600 text-white'
                                    : 'bg-gray-700 text-gray-300 hover:bg-gray-600'
                                }`}
                        >
                            {diet}
                        </button>
                    ))}
                </div>
            </div>

            {/* Submit Button */}
            <button
                type="submit"
                disabled={isLoading}
                className="w-full py-4 bg-gradient-to-r from-purple-600 to-blue-600 text-white font-bold rounded-lg hover:from-purple-700 hover:to-blue-700 transition-all disabled:opacity-50 disabled:cursor-not-allowed flex items-center justify-center gap-2"
            >
                {isLoading ? (
                    <>
                        <svg className="animate-spin h-5 w-5" viewBox="0 0 24 24">
                            <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" fill="none" />
                            <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z" />
                        </svg>
                        Generating Plan...
                    </>
                ) : (
                    <>🚀 Generate Travel Plan</>
                )}
            </button>
        </form>
    );
}
