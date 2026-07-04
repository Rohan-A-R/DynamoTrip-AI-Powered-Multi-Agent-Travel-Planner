'use client';

import React from 'react';

interface Conflict {
    type: string;
    severity: number;
    description: string;
    suggested_fix: string;
}

interface ConflictPanelProps {
    conflicts: Conflict[];
}

export default function ConflictPanel({ conflicts }: ConflictPanelProps) {
    if (conflicts.length === 0) {
        return (
            <div className="bg-green-900/30 border border-green-700 rounded-xl p-4 text-green-300">
                ✅ No conflicts detected
            </div>
        );
    }

    const severityColor = (severity: number) => {
        if (severity >= 0.8) return 'border-red-500 bg-red-900/30';
        if (severity >= 0.5) return 'border-orange-500 bg-orange-900/30';
        return 'border-yellow-500 bg-yellow-900/30';
    };

    const severityIcon = (severity: number) => {
        if (severity >= 0.8) return '🔴';
        if (severity >= 0.5) return '🟠';
        return '🟡';
    };

    const typeIcon: Record<string, string> = {
        environmental: '🌧️',
        temporal: '⏰',
        monetary: '💸',
        preference: '💭',
    };

    return (
        <div className="space-y-3">
            <h3 className="text-lg font-semibold text-white flex items-center gap-2">
                ⚠️ Detected Conflicts ({conflicts.length})
            </h3>

            {conflicts.map((conflict, index) => (
                <div
                    key={index}
                    className={`border-l-4 rounded-lg p-4 ${severityColor(conflict.severity)}`}
                >
                    <div className="flex items-center gap-2 mb-2">
                        <span>{typeIcon[conflict.type] || '⚠️'}</span>
                        <span className="text-white font-semibold uppercase text-sm">
                            {conflict.type}
                        </span>
                        <span className="text-xs text-gray-400">
                            {severityIcon(conflict.severity)} Severity: {(conflict.severity * 100).toFixed(0)}%
                        </span>
                    </div>

                    <p className="text-gray-200 text-sm mb-2">{conflict.description}</p>

                    <div className="bg-gray-800/50 rounded p-2 text-sm text-gray-300">
                        💡 <strong>Suggested Fix:</strong> {conflict.suggested_fix}
                    </div>
                </div>
            ))}
        </div>
    );
}
