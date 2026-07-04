'use client';

import React, { useState } from 'react';

interface AgentTrace {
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

interface AgentTracesPanelProps {
    traces: AgentTrace[];
}

export default function AgentTracesPanel({ traces }: AgentTracesPanelProps) {
    const [expanded, setExpanded] = useState<Record<number, boolean>>({});
    const [showAll, setShowAll] = useState(false);

    if (!traces || traces.length === 0) {
        return null;
    }

    const toggleExpand = (index: number) => {
        setExpanded(prev => ({ ...prev, [index]: !prev[index] }));
    };

    const getStatusColor = (status: string) => {
        switch (status) {
            case 'success': return 'bg-green-500';
            case 'error': return 'bg-red-500';
            case 'warning': return 'bg-yellow-500';
            case 'running': return 'bg-blue-500 animate-pulse';
            default: return 'bg-gray-500';
        }
    };

    const getTypeIcon = (type: string) => {
        switch (type) {
            case 'agent': return '🤖';
            case 'tool': return '🔧';
            case 'chain': return '⛓️';
            case 'llm': return '🧠';
            default: return '📦';
        }
    };

    const getAgentColor = (name: string) => {
        const colors: Record<string, string> = {
            'DestinationAgent': 'from-blue-500 to-indigo-600',
            'WeatherAgent': 'from-cyan-500 to-blue-500',
            'ItineraryAgent': 'from-orange-500 to-amber-600',
            'BudgetAgent': 'from-green-500 to-emerald-600',
            'ConflictDetector': 'from-red-500 to-rose-600',
            'PlacesAgent': 'from-purple-500 to-violet-600',
            'AmadeusAgent': 'from-pink-500 to-rose-500',
        };
        return colors[name] || 'from-gray-500 to-gray-600';
    };

    const formatDuration = (seconds: number) => {
        if (seconds < 1) return `${(seconds * 1000).toFixed(0)}ms`;
        return `${seconds.toFixed(2)}s`;
    };

    const totalDuration = traces.reduce((sum, t) => sum + t.duration_seconds, 0);

    return (
        <div className="bg-white rounded-3xl shadow-xl border border-orange-100 p-8 mb-12">
            <div className="flex items-center justify-between mb-6">
                <h3 className="text-2xl font-bold text-gray-900 flex items-center gap-3">
                    <span className="w-10 h-10 bg-gradient-to-br from-indigo-500 to-purple-600 rounded-xl flex items-center justify-center text-white">
                        🔍
                    </span>
                    Agent Execution Traces
                    <span className="text-sm font-normal text-gray-500">
                        (LangSmith-style)
                    </span>
                </h3>
                <div className="flex items-center gap-4">
                    <span className="text-sm text-gray-500">
                        {traces.length} traces • {formatDuration(totalDuration)} total
                    </span>
                    <button
                        onClick={() => setShowAll(!showAll)}
                        className="text-sm text-indigo-600 hover:text-indigo-800 font-medium"
                    >
                        {showAll ? 'Collapse All' : 'Expand All'}
                    </button>
                </div>
            </div>

            {/* Timeline visualization */}
            <div className="mb-6 bg-gray-50 rounded-xl p-4">
                <div className="text-xs text-gray-500 mb-2">Execution Timeline</div>
                <div className="flex h-6 rounded-lg overflow-hidden">
                    {traces.map((trace, i) => (
                        <div
                            key={i}
                            style={{ width: `${(trace.duration_seconds / totalDuration) * 100}%` }}
                            className={`bg-gradient-to-r ${getAgentColor(trace.agent_name)} hover:opacity-80 transition cursor-pointer relative group`}
                            onClick={() => toggleExpand(i)}
                        >
                            <div className="absolute -bottom-6 left-1/2 transform -translate-x-1/2 opacity-0 group-hover:opacity-100 transition whitespace-nowrap text-xs bg-gray-900 text-white px-2 py-1 rounded z-10">
                                {trace.agent_name}: {formatDuration(trace.duration_seconds)}
                            </div>
                        </div>
                    ))}
                </div>
                <div className="flex justify-between text-xs text-gray-400 mt-2">
                    <span>0s</span>
                    <span>{formatDuration(totalDuration)}</span>
                </div>
            </div>

            {/* Trace list */}
            <div className="space-y-3">
                {traces.map((trace, index) => (
                    <div
                        key={index}
                        className={`border rounded-2xl overflow-hidden transition-all ${expanded[index] || showAll ? 'border-indigo-200 shadow-md' : 'border-gray-100'
                            }`}
                    >
                        {/* Header */}
                        <div
                            onClick={() => toggleExpand(index)}
                            className="flex items-center gap-4 p-4 cursor-pointer hover:bg-gray-50 transition"
                        >
                            {/* Status indicator */}
                            <div className={`w-3 h-3 rounded-full ${getStatusColor(trace.status)}`}></div>

                            {/* Type icon */}
                            <span className="text-xl">{getTypeIcon(trace.agent_type)}</span>

                            {/* Agent name */}
                            <div className="flex-1">
                                <div className="font-semibold text-gray-900">{trace.agent_name}</div>
                                <div className="text-sm text-gray-500 truncate">{trace.output_summary}</div>
                            </div>

                            {/* Duration */}
                            <div className={`px-3 py-1 rounded-full text-sm font-medium bg-gradient-to-r ${getAgentColor(trace.agent_name)} text-white`}>
                                {formatDuration(trace.duration_seconds)}
                            </div>

                            {/* Expand icon */}
                            <svg
                                className={`w-5 h-5 text-gray-400 transition-transform ${expanded[index] || showAll ? 'rotate-180' : ''}`}
                                fill="none"
                                viewBox="0 0 24 24"
                                stroke="currentColor"
                            >
                                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" />
                            </svg>
                        </div>

                        {/* Expanded details */}
                        {(expanded[index] || showAll) && (
                            <div className="border-t border-gray-100 bg-gray-50 p-4">
                                <div className="grid md:grid-cols-2 gap-4">
                                    {/* Input */}
                                    <div>
                                        <div className="text-xs font-semibold text-gray-500 uppercase tracking-wider mb-1">
                                            📥 Input
                                        </div>
                                        <div className="bg-white rounded-lg p-3 text-sm text-gray-700 border border-gray-100">
                                            {trace.input_summary}
                                        </div>
                                    </div>

                                    {/* Output */}
                                    <div>
                                        <div className="text-xs font-semibold text-gray-500 uppercase tracking-wider mb-1">
                                            📤 Output
                                        </div>
                                        <div className="bg-white rounded-lg p-3 text-sm text-gray-700 border border-gray-100">
                                            {trace.output_summary}
                                        </div>
                                    </div>
                                </div>

                                {/* Metadata */}
                                <div className="flex flex-wrap gap-4 mt-4 text-xs text-gray-500">
                                    <div className="flex items-center gap-1">
                                        <span>🏷️</span>
                                        Type: <span className="font-medium text-gray-700">{trace.agent_type}</span>
                                    </div>
                                    {trace.model_name && (
                                        <div className="flex items-center gap-1">
                                            <span>🧠</span>
                                            Model: <span className="font-medium text-gray-700">{trace.model_name}</span>
                                        </div>
                                    )}
                                    <div className="flex items-center gap-1">
                                        <span>🕐</span>
                                        Start: <span className="font-medium text-gray-700">{trace.start_time.split('T')[1]?.split('.')[0] || trace.start_time}</span>
                                    </div>
                                    <div className="flex items-center gap-1">
                                        <span>✅</span>
                                        Status: <span className={`font-medium ${trace.status === 'success' ? 'text-green-600' : trace.status === 'warning' ? 'text-yellow-600' : 'text-red-600'}`}>{trace.status}</span>
                                    </div>
                                </div>

                                {trace.error_message && (
                                    <div className="mt-4 bg-red-50 border border-red-200 rounded-lg p-3 text-sm text-red-700">
                                        ❌ Error: {trace.error_message}
                                    </div>
                                )}
                            </div>
                        )}
                    </div>
                ))}
            </div>
        </div>
    );
}
