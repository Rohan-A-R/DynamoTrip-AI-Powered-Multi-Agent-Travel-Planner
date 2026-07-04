'use client';

import React, { useState } from 'react';

interface DebateEntry {
    agent_name: string;
    agent_emoji: string;
    message_type: string;
    message: string;
    destination?: string;
    timestamp: number;
}

interface AgentOpinion {
    agent_name: string;
    agent_emoji: string;
    destination: string;
    score: number;
    verdict: string;
    reason: string;
}

interface DebateTranscript {
    winner: string;
    winner_score: number;
    all_scores: Record<string, number>;
    transcript: DebateEntry[];
    opinions: AgentOpinion[];
    consensus_reason: string;
    debate_duration: number;
    rounds: number;
}

interface DebateTranscriptPanelProps {
    debate: DebateTranscript;
}

export default function DebateTranscriptPanel({ debate }: DebateTranscriptPanelProps) {
    const [isExpanded, setIsExpanded] = useState(true);
    const [showFullTranscript, setShowFullTranscript] = useState(false);

    if (!debate) return null;

    const getVerdictIcon = (verdict: string) => {
        switch (verdict) {
            case 'approve':
                return '✅';
            case 'concern':
                return '⚠️';
            case 'reject':
                return '❌';
            default:
                return '🔹';
        }
    };

    const getMessageTypeColor = (type: string) => {
        switch (type) {
            case 'proposal':
                return 'bg-primary/10 border-primary/30';
            case 'objection':
                return 'bg-destructive/10 border-destructive/30';
            case 'concern':
                return 'bg-amber-500/10 border-amber-500/30';
            case 'consensus':
                return 'bg-sage/10 border-sage/30';
            default:
                return 'bg-sand-light border-border';
        }
    };

    const sortedScores = Object.entries(debate.all_scores).sort((a, b) => b[1] - a[1]);

    return (
        <div className="bg-card rounded-2xl border border-border shadow-card overflow-hidden mb-6">
            {/* Header */}
            <button
                onClick={() => setIsExpanded(!isExpanded)}
                className="w-full p-6 flex items-center justify-between hover:bg-sand-light/50 transition-colors"
            >
                <div className="flex items-center gap-3">
                    <div className="w-12 h-12 bg-primary/10 rounded-xl flex items-center justify-center">
                        <span className="text-2xl">🗣️</span>
                    </div>
                    <div className="text-left">
                        <h3 className="text-xl font-bold text-foreground" style={{ fontFamily: 'Playfair Display, serif' }}>
                            Agent Debate Protocol
                        </h3>
                        <p className="text-sm text-muted-foreground">
                            {debate.rounds} round • {debate.debate_duration}s • Winner: {debate.winner}
                        </p>
                    </div>
                </div>
                <div className="flex items-center gap-3">
                    <span className="px-3 py-1 bg-sage/20 text-sage rounded-full text-sm font-semibold">
                        Score: {debate.winner_score}/100
                    </span>
                    <span className="text-muted-foreground text-xl">
                        {isExpanded ? '▼' : '▶'}
                    </span>
                </div>
            </button>

            {isExpanded && (
                <div className="p-6 pt-0 space-y-6">
                    {/* Scores Overview */}
                    <div className="bg-sand-light rounded-xl p-4">
                        <h4 className="font-semibold text-foreground mb-3 flex items-center gap-2">
                            📊 Destination Scores
                        </h4>
                        <div className="space-y-2">
                            {sortedScores.map(([dest, score], index) => (
                                <div key={dest} className="flex items-center gap-3">
                                    <span className={`w-6 text-center font-bold ${index === 0 ? 'text-primary' : 'text-muted-foreground'}`}>
                                        {index === 0 ? '🏆' : `#${index + 1}`}
                                    </span>
                                    <div className="flex-1">
                                        <div className="flex justify-between items-center mb-1">
                                            <span className={`font-medium ${index === 0 ? 'text-primary' : 'text-foreground'}`}>
                                                {dest}
                                            </span>
                                            <span className="font-bold text-foreground">{score}/100</span>
                                        </div>
                                        <div className="h-2 bg-border rounded-full overflow-hidden">
                                            <div
                                                className={`h-full rounded-full transition-all ${index === 0 ? 'bg-gradient-hero' : 'bg-muted-foreground/30'}`}
                                                style={{ width: `${score}%` }}
                                            />
                                        </div>
                                    </div>
                                </div>
                            ))}
                        </div>
                    </div>

                    {/* Agent Opinions Grid */}
                    <div>
                        <h4 className="font-semibold text-foreground mb-3 flex items-center gap-2">
                            🤖 Agent Evaluations
                        </h4>
                        <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-3">
                            {debate.opinions.map((opinion, i) => (
                                <div
                                    key={i}
                                    className={`rounded-xl p-4 border ${opinion.verdict === 'approve' ? 'bg-sage/5 border-sage/20' :
                                            opinion.verdict === 'reject' ? 'bg-destructive/5 border-destructive/20' :
                                                'bg-amber-500/5 border-amber-500/20'
                                        }`}
                                >
                                    <div className="flex items-center justify-between mb-2">
                                        <span className="text-lg">{opinion.agent_emoji}</span>
                                        <span className={`text-xs px-2 py-0.5 rounded-full font-medium ${opinion.verdict === 'approve' ? 'bg-sage/20 text-sage' :
                                                opinion.verdict === 'reject' ? 'bg-destructive/20 text-destructive' :
                                                    'bg-amber-500/20 text-amber-600'
                                            }`}>
                                            {opinion.score}/100
                                        </span>
                                    </div>
                                    <div className="font-medium text-foreground text-sm mb-1">
                                        {opinion.destination}
                                    </div>
                                    <div className="text-xs text-muted-foreground line-clamp-2">
                                        {getVerdictIcon(opinion.verdict)} {opinion.reason}
                                    </div>
                                </div>
                            ))}
                        </div>
                    </div>

                    {/* Debate Transcript */}
                    <div>
                        <button
                            onClick={() => setShowFullTranscript(!showFullTranscript)}
                            className="w-full flex items-center justify-between font-semibold text-foreground mb-3"
                        >
                            <span className="flex items-center gap-2">
                                📜 Full Debate Transcript
                            </span>
                            <span className="text-sm text-muted-foreground">
                                {showFullTranscript ? 'Hide' : 'Show'} ({debate.transcript.length} messages)
                            </span>
                        </button>

                        {showFullTranscript && (
                            <div className="space-y-2 max-h-80 overflow-y-auto">
                                {debate.transcript.map((entry, i) => (
                                    <div
                                        key={i}
                                        className={`rounded-lg p-3 border ${getMessageTypeColor(entry.message_type)}`}
                                    >
                                        <div className="flex items-center gap-2 mb-1">
                                            <span className="text-lg">{entry.agent_emoji}</span>
                                            <span className="font-semibold text-foreground text-sm">
                                                {entry.agent_name}
                                            </span>
                                            {entry.destination && (
                                                <span className="text-xs bg-foreground/10 px-2 py-0.5 rounded text-muted-foreground">
                                                    {entry.destination}
                                                </span>
                                            )}
                                            <span className={`text-xs px-2 py-0.5 rounded-full ${entry.message_type === 'consensus' ? 'bg-sage text-white' :
                                                    entry.message_type === 'objection' ? 'bg-destructive text-white' :
                                                        'bg-muted text-muted-foreground'
                                                }`}>
                                                {entry.message_type}
                                            </span>
                                        </div>
                                        <p className="text-sm text-foreground/80">{entry.message}</p>
                                    </div>
                                ))}
                            </div>
                        )}
                    </div>

                    {/* Consensus */}
                    <div className="bg-sage/10 border border-sage/30 rounded-xl p-4">
                        <div className="flex items-center gap-2 mb-2">
                            <span className="text-xl">✅</span>
                            <h4 className="font-bold text-sage">Consensus Reached</h4>
                        </div>
                        <p className="text-foreground text-sm">
                            <span className="font-bold text-primary">{debate.winner}</span> was selected with a score of {debate.winner_score}/100.
                        </p>
                        <p className="text-muted-foreground text-xs mt-1">
                            {debate.consensus_reason}
                        </p>
                    </div>
                </div>
            )}
        </div>
    );
}
