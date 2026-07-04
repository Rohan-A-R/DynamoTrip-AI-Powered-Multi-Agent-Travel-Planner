'use client';

import React from 'react';
import { ResearchMetrics } from '@/lib/api';

interface ResearchMetricsPanelProps {
    metrics: ResearchMetrics;
}

export default function ResearchMetricsPanel({ metrics }: ResearchMetricsPanelProps) {
    const getCSRColor = (csr: number) => {
        if (csr >= 90) return 'text-green-500';
        if (csr >= 70) return 'text-yellow-500';
        return 'text-red-500';
    };

    const getHallucinationColor = (rate: number) => {
        if (rate <= 5) return 'text-green-500';
        if (rate <= 15) return 'text-yellow-500';
        return 'text-red-500';
    };

    return (
        <div className="bg-gradient-to-br from-slate-900 to-slate-800 rounded-2xl p-6 shadow-xl text-white mb-8">
            <h3 className="text-xl font-bold mb-6 flex items-center gap-2">
                📊 Research Metrics
                <span className="text-xs font-normal text-slate-400 ml-2">
                    (Paper Validation Data)
                </span>
            </h3>

            {/* Main Metrics Grid */}
            <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-6">
                {/* CSR */}
                <div className="bg-slate-800/50 rounded-xl p-4 border border-slate-700">
                    <div className="text-xs text-slate-400 uppercase tracking-wider mb-1">
                        Constraint Satisfaction
                    </div>
                    <div className={`text-3xl font-bold ${getCSRColor(metrics.csr)}`}>
                        {metrics.csr}%
                    </div>
                    <div className="text-xs text-slate-500 mt-1">
                        {metrics.constraints_satisfied}/{metrics.constraints_total} satisfied
                    </div>
                </div>

                {/* Hallucination Rate */}
                <div className="bg-slate-800/50 rounded-xl p-4 border border-slate-700">
                    <div className="text-xs text-slate-400 uppercase tracking-wider mb-1">
                        Hallucination Rate
                    </div>
                    <div className={`text-3xl font-bold ${getHallucinationColor(metrics.hallucination_rate)}`}>
                        {metrics.hallucination_rate}%
                    </div>
                    <div className="text-xs text-slate-500 mt-1">
                        {metrics.entities_verified}/{metrics.entities_total} verified
                    </div>
                </div>

                {/* Total Latency */}
                <div className="bg-slate-800/50 rounded-xl p-4 border border-slate-700">
                    <div className="text-xs text-slate-400 uppercase tracking-wider mb-1">
                        Total Latency
                    </div>
                    <div className="text-3xl font-bold text-blue-400">
                        {metrics.total_latency_seconds}s
                    </div>
                    <div className="text-xs text-slate-500 mt-1">
                        {Object.keys(metrics.latency_by_agent).length} agents
                    </div>
                </div>

                {/* Iterations */}
                <div className="bg-slate-800/50 rounded-xl p-4 border border-slate-700">
                    <div className="text-xs text-slate-400 uppercase tracking-wider mb-1">
                        Self-Healing Loop
                    </div>
                    <div className="text-3xl font-bold text-purple-400">
                        {metrics.iteration_count}
                    </div>
                    <div className="text-xs text-slate-500 mt-1">
                        {metrics.is_complete ? '✅ Complete' : `⚠️ ${metrics.conflicts_detected} conflicts`}
                    </div>
                </div>
            </div>

            {/* Agent Latency Breakdown */}
            <div className="bg-slate-800/30 rounded-xl p-4 border border-slate-700">
                <div className="text-sm font-medium text-slate-300 mb-3">
                    ⏱️ Agent Latency Breakdown
                </div>
                <div className="grid grid-cols-3 md:grid-cols-6 gap-2">
                    {Object.entries(metrics.latency_by_agent).map(([agent, latency]) => (
                        <div key={agent} className="text-center">
                            <div className="text-lg font-bold text-cyan-400">{latency}s</div>
                            <div className="text-xs text-slate-500 capitalize">
                                {agent.replace('_', ' ')}
                            </div>
                        </div>
                    ))}
                </div>
            </div>

            {/* Comparison with Paper */}
            <div className="mt-4 flex items-center justify-between text-xs text-slate-500 border-t border-slate-700 pt-4">
                <div className="flex items-center gap-4">
                    <span>📜 Paper Claims: CSR 92%, Hallucination 4%</span>
                    <span className={metrics.csr >= 92 ? 'text-green-400' : 'text-yellow-400'}>
                        {metrics.csr >= 92 ? '✅ Meets Target' : '⚠️ Below Target'}
                    </span>
                </div>
                <div className="text-slate-600">
                    DynamoTrip v1.0
                </div>
            </div>
        </div>
    );
}
