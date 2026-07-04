'use client';

import React, { useState, useEffect } from 'react';

interface AgentWorkflowPanelProps {
    agentStatuses: Record<string, string>;
    selectedDestination?: string | null;
}

interface AgentStep {
    id: string;
    name: string;
    description: string;
    icon: string;
    estimatedTime: string;
}

const AGENTS: AgentStep[] = [
    { id: 'router', name: 'Router Agent', description: 'Orchestrating workflow', icon: '🔀', estimatedTime: '~1s' },
    { id: 'destination', name: 'Destination Agent', description: 'Finding perfect places', icon: '🌍', estimatedTime: '~2s' },
    { id: 'debate', name: 'Debate Coordinator', description: 'Multi-agent consensus', icon: '🗣️', estimatedTime: '~1s' },
    { id: 'weather', name: 'Weather Agent', description: 'Checking conditions', icon: '🌤️', estimatedTime: '~3s' },
    { id: 'itinerary', name: 'Itinerary Agent', description: 'Planning your days', icon: '📅', estimatedTime: '~10s' },
    { id: 'budget', name: 'Budget Agent', description: 'Optimizing costs', icon: '💰', estimatedTime: '~1s' },
    { id: 'conflict', name: 'Conflict Detector', description: 'Validating plan', icon: '🛡️', estimatedTime: '~1s' },
    { id: 'verifier', name: 'Verifier Agent', description: 'Final verification', icon: '✅', estimatedTime: '~1s' },
];

export default function AgentWorkflowPanel({ agentStatuses, selectedDestination }: AgentWorkflowPanelProps) {
    const [elapsedTimes, setElapsedTimes] = useState<Record<string, number>>({});
    const [startTimes, setStartTimes] = useState<Record<string, number>>({});

    // Track elapsed time for running agents
    useEffect(() => {
        const interval = setInterval(() => {
            const now = Date.now();
            setElapsedTimes(prev => {
                const next: Record<string, number> = { ...prev };
                AGENTS.forEach(agent => {
                    if (agentStatuses[agent.id] === 'running') {
                        if (!startTimes[agent.id]) {
                            setStartTimes(s => ({ ...s, [agent.id]: now }));
                        }
                        next[agent.id] = Math.floor((now - (startTimes[agent.id] || now)) / 1000);
                    }
                });
                return next;
            });
        }, 100);
        return () => clearInterval(interval);
    }, [agentStatuses, startTimes]);

    const completedCount = Object.values(agentStatuses).filter(s => s === 'complete').length;
    const progress = (completedCount / AGENTS.length) * 100;
    const currentAgent = AGENTS.find(a => agentStatuses[a.id] === 'running');

    return (
        <div className="bg-card rounded-3xl shadow-elevated border border-border overflow-hidden">
            {/* Elegant Header */}
            <div className="relative bg-gradient-to-r from-primary via-terracotta to-sage p-8 text-white overflow-hidden">
                {/* Decorative circles */}
                <div className="absolute -right-20 -top-20 w-64 h-64 bg-white/10 rounded-full blur-3xl" />
                <div className="absolute -left-10 -bottom-10 w-40 h-40 bg-white/10 rounded-full blur-2xl" />

                <div className="relative z-10">
                    <div className="flex items-center justify-between mb-6">
                        <div>
                            <div className="flex items-center gap-3 mb-2">
                                <div className="w-12 h-12 bg-white/20 backdrop-blur-sm rounded-xl flex items-center justify-center shadow-lg">
                                    <span className="text-2xl">✈️</span>
                                </div>
                                <div>
                                    <h2 className="text-2xl font-bold" style={{ fontFamily: 'Playfair Display, serif' }}>
                                        AI Planning in Progress
                                    </h2>
                                    <p className="text-white/80 text-sm">
                                        {selectedDestination ? `Crafting your perfect trip to ${selectedDestination}` : 'Our agents are collaborating'}
                                    </p>
                                </div>
                            </div>
                        </div>
                        <div className="text-right bg-white/15 backdrop-blur-sm rounded-2xl px-6 py-4">
                            <div className="text-4xl font-bold">{completedCount}/{AGENTS.length}</div>
                            <div className="text-white/70 text-sm font-medium">Steps Complete</div>
                        </div>
                    </div>

                    {/* Progress Bar */}
                    <div className="relative h-3 bg-white/20 rounded-full overflow-hidden">
                        <div
                            className="absolute inset-y-0 left-0 bg-white rounded-full transition-all duration-700 ease-out"
                            style={{ width: `${progress}%` }}
                        />
                        <div
                            className="absolute inset-y-0 left-0 bg-white/50 rounded-full animate-pulse"
                            style={{ width: `${progress}%` }}
                        />
                    </div>

                    {/* Current Status */}
                    {currentAgent && (
                        <div className="mt-4 flex items-center gap-3 bg-white/10 backdrop-blur-sm rounded-xl px-4 py-2 w-fit">
                            <div className="w-2 h-2 bg-white rounded-full animate-pulse" />
                            <span className="font-medium">{currentAgent.icon} {currentAgent.name} is working...</span>
                            <span className="text-white/60">{elapsedTimes[currentAgent.id] || 0}s</span>
                        </div>
                    )}
                </div>
            </div>

            {/* Agent Steps Grid */}
            <div className="p-8">
                <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
                    {AGENTS.map((agent, index) => {
                        const status = agentStatuses[agent.id];
                        const isComplete = status === 'complete';
                        const isRunning = status === 'running';
                        const isPending = !status || status === 'pending';
                        const elapsed = elapsedTimes[agent.id] || 0;

                        return (
                            <div
                                key={agent.id}
                                className={`
                  relative p-5 rounded-2xl border-2 transition-all duration-500
                  ${isComplete
                                        ? 'bg-sage/10 border-sage shadow-lg shadow-sage/10'
                                        : isRunning
                                            ? 'bg-primary/5 border-primary shadow-lg shadow-primary/20 scale-[1.02]'
                                            : 'bg-sand-light/50 border-border opacity-60'}
                `}
                            >
                                {/* Step Number */}
                                <div className={`
                  absolute -top-3 -left-3 w-8 h-8 rounded-full flex items-center justify-center text-sm font-bold
                  ${isComplete ? 'bg-sage text-white' : isRunning ? 'bg-primary text-white' : 'bg-sand text-foreground/50'}
                `}>
                                    {isComplete ? '✓' : (index + 1)}
                                </div>

                                {/* Agent Icon */}
                                <div className={`
                  w-14 h-14 rounded-2xl flex items-center justify-center text-2xl mb-4 mx-auto
                  ${isComplete ? 'bg-sage/20' : isRunning ? 'bg-primary/20 animate-pulse' : 'bg-sand'}
                `}>
                                    <span className={isRunning ? 'animate-bounce' : ''}>{agent.icon}</span>
                                </div>

                                {/* Agent Info */}
                                <div className="text-center">
                                    <h3 className={`font-semibold mb-1 ${isComplete ? 'text-sage' : isRunning ? 'text-primary' : 'text-foreground/70'}`}>
                                        {agent.name}
                                    </h3>
                                    <p className="text-xs text-muted-foreground mb-3">{agent.description}</p>

                                    {/* Status Badge */}
                                    {isComplete && (
                                        <span className="inline-flex items-center gap-1 bg-sage/20 text-sage text-xs font-medium px-3 py-1 rounded-full">
                                            ✓ Complete
                                        </span>
                                    )}
                                    {isRunning && (
                                        <div className="space-y-2">
                                            <span className="inline-flex items-center gap-2 bg-primary/20 text-primary text-xs font-medium px-3 py-1 rounded-full">
                                                <div className="w-1.5 h-1.5 bg-primary rounded-full animate-ping" />
                                                Processing
                                            </span>
                                            <div className="text-sm font-mono text-primary font-bold">{elapsed}s</div>
                                        </div>
                                    )}
                                    {isPending && (
                                        <span className="text-xs text-muted-foreground">Waiting</span>
                                    )}
                                </div>

                                {/* Running Progress Bar */}
                                {isRunning && (
                                    <div className="absolute bottom-0 left-0 right-0 h-1 bg-primary/20 rounded-b-2xl overflow-hidden">
                                        <div className="h-full bg-primary animate-progress-indeterminate" />
                                    </div>
                                )}
                            </div>
                        );
                    })}
                </div>
            </div>

            {/* Footer */}
            <div className="px-8 py-5 bg-sand-light/50 border-t border-border">
                <div className="flex items-center justify-between">
                    <div className="flex items-center gap-6">
                        <div className="flex items-center gap-2">
                            <div className="w-3 h-3 rounded-full bg-sage" />
                            <span className="text-sm text-muted-foreground">Complete</span>
                        </div>
                        <div className="flex items-center gap-2">
                            <div className="w-3 h-3 rounded-full bg-primary animate-pulse" />
                            <span className="text-sm text-muted-foreground">Running</span>
                        </div>
                        <div className="flex items-center gap-2">
                            <div className="w-3 h-3 rounded-full bg-sand border border-border" />
                            <span className="text-sm text-muted-foreground">Pending</span>
                        </div>
                    </div>
                    <div className="flex items-center gap-2 text-muted-foreground text-sm">
                        <span className="text-primary">⚡</span>
                        <span>Powered by LangChain + Gemini</span>
                    </div>
                </div>
            </div>

            <style jsx>{`
        @keyframes progress-indeterminate {
          0% { transform: translateX(-100%); width: 50%; }
          50% { transform: translateX(100%); width: 50%; }
          100% { transform: translateX(300%); width: 50%; }
        }
        .animate-progress-indeterminate {
          animation: progress-indeterminate 1.5s ease-in-out infinite;
        }
      `}</style>
        </div>
    );
}
