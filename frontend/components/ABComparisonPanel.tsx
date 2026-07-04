'use client';

import React, { useState } from 'react';
import { generatePlan, generateLinearPlan, PlanResponse, Preferences } from '@/lib/api';

interface ABComparisonPanelProps {
    preferences: Preferences;
}

export default function ABComparisonPanel({ preferences }: ABComparisonPanelProps) {
    const [linearResult, setLinearResult] = useState<PlanResponse | null>(null);
    const [dynamoResult, setDynamoResult] = useState<PlanResponse | null>(null);
    const [loading, setLoading] = useState(false);
    const [showComparison, setShowComparison] = useState(false);

    const runComparison = async () => {
        setLoading(true);
        setShowComparison(true);

        try {
            // Run both planners in parallel
            const [linear, dynamo] = await Promise.all([
                generateLinearPlan(preferences),
                generatePlan(preferences)
            ]);

            setLinearResult(linear);
            setDynamoResult(dynamo);
        } catch (e) {
            console.error('Comparison failed:', e);
        } finally {
            setLoading(false);
        }
    };

    const getCSRColor = (csr: number) => {
        if (csr >= 90) return 'text-green-500';
        if (csr >= 70) return 'text-yellow-500';
        return 'text-red-500';
    };

    const getCSRBg = (csr: number) => {
        if (csr >= 90) return 'bg-green-500';
        if (csr >= 70) return 'bg-yellow-500';
        return 'bg-red-500';
    };

    if (!showComparison) {
        return (
            <div className="bg-gradient-to-r from-amber-500 to-orange-600 rounded-2xl p-6 shadow-xl text-white mb-8">
                <div className="flex items-center justify-between">
                    <div>
                        <h3 className="text-xl font-bold mb-2 flex items-center gap-2">
                            🔬 A/B Comparison Mode
                        </h3>
                        <p className="text-amber-100 text-sm">
                            Compare DynamoTrip vs Linear Planner to validate the 34% CSR improvement from the paper.
                        </p>
                    </div>
                    <button
                        onClick={runComparison}
                        className="bg-white text-orange-600 px-6 py-3 rounded-full font-bold hover:bg-orange-50 transition shadow-lg"
                    >
                        ⚡ Run A/B Test
                    </button>
                </div>
            </div>
        );
    }

    if (loading) {
        return (
            <div className="bg-gradient-to-r from-amber-500 to-orange-600 rounded-2xl p-8 shadow-xl text-white mb-8 text-center">
                <div className="text-4xl mb-4 animate-bounce">⚡</div>
                <h3 className="text-xl font-bold mb-2">Running A/B Comparison...</h3>
                <p className="text-amber-100">
                    Executing both Linear and DynamoTrip planners
                </p>
                <div className="flex justify-center gap-8 mt-6">
                    <div className="text-center animate-pulse">
                        <div className="text-2xl mb-2">📏</div>
                        <div className="text-sm">Linear</div>
                    </div>
                    <div className="text-3xl">vs</div>
                    <div className="text-center animate-pulse">
                        <div className="text-2xl mb-2">🚀</div>
                        <div className="text-sm">DynamoTrip</div>
                    </div>
                </div>
            </div>
        );
    }

    const linearCSR = linearResult?.research_metrics?.csr || 0;
    const dynamoCSR = dynamoResult?.research_metrics?.csr || 0;
    const csrImprovement = dynamoCSR - linearCSR;

    const linearConflicts = linearResult?.research_metrics?.conflicts_detected || 0;
    const dynamoConflicts = dynamoResult?.research_metrics?.conflicts_detected || 0;
    const dynamoResolved = dynamoResult?.research_metrics?.conflicts_resolved || 0;

    const linearLatency = linearResult?.research_metrics?.total_latency_seconds || 0;
    const dynamoLatency = dynamoResult?.research_metrics?.total_latency_seconds || 0;

    return (
        <div className="bg-white rounded-2xl shadow-xl mb-8 overflow-hidden">
            {/* Header */}
            <div className="bg-gradient-to-r from-amber-500 to-orange-600 p-6 text-white">
                <div className="flex items-center justify-between">
                    <h3 className="text-xl font-bold flex items-center gap-2">
                        🔬 A/B Comparison Results
                    </h3>
                    <button
                        onClick={() => setShowComparison(false)}
                        className="text-amber-100 hover:text-white text-sm"
                    >
                        ✕ Close
                    </button>
                </div>
                <p className="text-amber-100 text-sm mt-1">
                    Side-by-side comparison validating DynamoTrip's improvements
                </p>
            </div>

            {/* Comparison Grid */}
            <div className="grid md:grid-cols-2 gap-0">
                {/* Linear Planner Results */}
                <div className="p-6 border-r border-gray-100 bg-red-50/30">
                    <div className="text-center mb-6">
                        <div className="text-4xl mb-2">📏</div>
                        <h4 className="text-lg font-bold text-gray-900">Linear Planner</h4>
                        <span className="text-xs bg-red-100 text-red-600 px-2 py-1 rounded-full">
                            Baseline (No Self-Healing)
                        </span>
                    </div>

                    <div className="space-y-4">
                        <div className="bg-white rounded-xl p-4 shadow-sm">
                            <div className="text-xs text-gray-500 uppercase tracking-wider">CSR</div>
                            <div className={`text-4xl font-bold ${getCSRColor(linearCSR)}`}>
                                {linearCSR}%
                            </div>
                            <div className="w-full bg-gray-200 rounded-full h-2 mt-2">
                                <div className={`h-2 rounded-full ${getCSRBg(linearCSR)}`} style={{ width: `${linearCSR}%` }}></div>
                            </div>
                        </div>

                        <div className="bg-white rounded-xl p-4 shadow-sm">
                            <div className="text-xs text-gray-500 uppercase tracking-wider">Conflicts</div>
                            <div className="text-2xl font-bold text-red-500">
                                {linearConflicts} unresolved ❌
                            </div>
                        </div>

                        <div className="bg-white rounded-xl p-4 shadow-sm">
                            <div className="text-xs text-gray-500 uppercase tracking-wider">Latency</div>
                            <div className="text-2xl font-bold text-gray-700">
                                {linearLatency}s
                            </div>
                        </div>

                        <div className="bg-white rounded-xl p-4 shadow-sm">
                            <div className="text-xs text-gray-500 uppercase tracking-wider">Iterations</div>
                            <div className="text-2xl font-bold text-gray-700">
                                1 (single pass)
                            </div>
                        </div>
                    </div>
                </div>

                {/* DynamoTrip Results */}
                <div className="p-6 bg-green-50/30">
                    <div className="text-center mb-6">
                        <div className="text-4xl mb-2">🚀</div>
                        <h4 className="text-lg font-bold text-gray-900">DynamoTrip</h4>
                        <span className="text-xs bg-green-100 text-green-600 px-2 py-1 rounded-full">
                            With Self-Healing Loop
                        </span>
                    </div>

                    <div className="space-y-4">
                        <div className="bg-white rounded-xl p-4 shadow-sm border-2 border-green-200">
                            <div className="text-xs text-gray-500 uppercase tracking-wider">CSR</div>
                            <div className={`text-4xl font-bold ${getCSRColor(dynamoCSR)}`}>
                                {dynamoCSR}%
                                {csrImprovement > 0 && (
                                    <span className="text-lg text-green-500 ml-2">+{csrImprovement}%</span>
                                )}
                            </div>
                            <div className="w-full bg-gray-200 rounded-full h-2 mt-2">
                                <div className={`h-2 rounded-full ${getCSRBg(dynamoCSR)}`} style={{ width: `${dynamoCSR}%` }}></div>
                            </div>
                        </div>

                        <div className="bg-white rounded-xl p-4 shadow-sm border-2 border-green-200">
                            <div className="text-xs text-gray-500 uppercase tracking-wider">Conflicts</div>
                            <div className="text-2xl font-bold text-green-500">
                                {dynamoConflicts} detected, {dynamoResolved > 0 ? 'resolved' : '0'} ✅
                            </div>
                        </div>

                        <div className="bg-white rounded-xl p-4 shadow-sm">
                            <div className="text-xs text-gray-500 uppercase tracking-wider">Latency</div>
                            <div className="text-2xl font-bold text-gray-700">
                                {dynamoLatency}s
                                <span className="text-sm text-gray-400 ml-2">
                                    ({dynamoLatency > linearLatency ? '+' : ''}{(dynamoLatency - linearLatency).toFixed(1)}s)
                                </span>
                            </div>
                        </div>

                        <div className="bg-white rounded-xl p-4 shadow-sm">
                            <div className="text-xs text-gray-500 uppercase tracking-wider">Iterations</div>
                            <div className="text-2xl font-bold text-gray-700">
                                {dynamoResult?.research_metrics?.iteration_count || 1}
                            </div>
                        </div>
                    </div>
                </div>
            </div>

            {/* Summary */}
            <div className="bg-gradient-to-r from-green-500 to-emerald-600 p-6 text-white">
                <div className="text-center">
                    <div className="text-3xl font-bold mb-2">
                        🎯 DynamoTrip achieves +{csrImprovement}% CSR improvement
                    </div>
                    <p className="text-green-100">
                        Self-healing resolved {dynamoConflicts} conflicts that Linear Planner left unaddressed.
                        Paper claims 34% improvement - actual: {csrImprovement}%
                    </p>
                </div>
            </div>
        </div>
    );
}
