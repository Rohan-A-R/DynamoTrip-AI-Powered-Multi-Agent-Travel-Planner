'use client';

import React, { memo } from 'react';
import { Handle, Position, NodeProps } from '@xyflow/react';

interface AgentNodeData {
    label: string;
    status: 'pending' | 'running' | 'complete' | 'error';
    icon: string;
    message?: string;
}

function AgentNode({ data }: NodeProps) {
    const nodeData = data as AgentNodeData;

    const statusColors = {
        pending: 'bg-gray-700 border-gray-500',
        running: 'bg-blue-900 border-blue-500 animate-pulse',
        complete: 'bg-green-900 border-green-500',
        error: 'bg-red-900 border-red-500',
    };

    const statusIcons = {
        pending: '⏳',
        running: '🔄',
        complete: '✅',
        error: '❌',
    };

    return (
        <div
            className={`px-4 py-3 rounded-lg border-2 shadow-lg min-w-[140px] ${statusColors[nodeData.status]
                }`}
        >
            <Handle
                type="target"
                position={Position.Top}
                className="w-3 h-3 !bg-purple-500"
            />

            <div className="flex items-center gap-2">
                <span className="text-2xl">{nodeData.icon}</span>
                <div className="flex flex-col">
                    <span className="text-white font-semibold text-sm">{nodeData.label}</span>
                    <span className="text-gray-400 text-xs flex items-center gap-1">
                        {statusIcons[nodeData.status]} {nodeData.status}
                    </span>
                </div>
            </div>

            {nodeData.message && (
                <div className="mt-2 text-xs text-gray-300 max-w-[150px] truncate">
                    {nodeData.message}
                </div>
            )}

            <Handle
                type="source"
                position={Position.Bottom}
                className="w-3 h-3 !bg-purple-500"
            />
        </div>
    );
}

export default memo(AgentNode);
