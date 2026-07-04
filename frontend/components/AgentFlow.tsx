'use client';

import React, { useCallback, useEffect, useState } from 'react';
import {
    ReactFlow,
    MiniMap,
    Controls,
    Background,
    useNodesState,
    useEdgesState,
    addEdge,
    Node,
    Edge,
    BackgroundVariant,
} from '@xyflow/react';
import '@xyflow/react/dist/style.css';

// Custom node types
import AgentNode from './AgentNode';

const nodeTypes = { agentNode: AgentNode };

// Initial nodes representing the agent workflow
const initialNodes: Node[] = [
    {
        id: 'router',
        type: 'agentNode',
        position: { x: 400, y: 50 },
        data: { label: 'Router', status: 'pending', icon: '🔀' },
    },
    {
        id: 'destination',
        type: 'agentNode',
        position: { x: 100, y: 200 },
        data: { label: 'Destination Agent', status: 'pending', icon: '🌍' },
    },
    {
        id: 'weather',
        type: 'agentNode',
        position: { x: 300, y: 200 },
        data: { label: 'Weather Agent', status: 'pending', icon: '🌤️' },
    },
    {
        id: 'itinerary',
        type: 'agentNode',
        position: { x: 500, y: 200 },
        data: { label: 'Itinerary Agent', status: 'pending', icon: '📅' },
    },
    {
        id: 'budget',
        type: 'agentNode',
        position: { x: 700, y: 200 },
        data: { label: 'Budget Agent', status: 'pending', icon: '💰' },
    },
    {
        id: 'conflict',
        type: 'agentNode',
        position: { x: 400, y: 350 },
        data: { label: 'Conflict Detector', status: 'pending', icon: '⚠️' },
    },
    {
        id: 'verifier',
        type: 'agentNode',
        position: { x: 400, y: 500 },
        data: { label: 'Verifier Agent', status: 'pending', icon: '✅' },
    },
];

const initialEdges: Edge[] = [
    { id: 'e-router-dest', source: 'router', target: 'destination', animated: false },
    { id: 'e-router-weather', source: 'router', target: 'weather', animated: false },
    { id: 'e-router-itin', source: 'router', target: 'itinerary', animated: false },
    { id: 'e-router-budget', source: 'router', target: 'budget', animated: false },
    { id: 'e-dest-conflict', source: 'destination', target: 'conflict', animated: false },
    { id: 'e-weather-conflict', source: 'weather', target: 'conflict', animated: false },
    { id: 'e-itin-conflict', source: 'itinerary', target: 'conflict', animated: false },
    { id: 'e-budget-conflict', source: 'budget', target: 'conflict', animated: false },
    { id: 'e-conflict-router', source: 'conflict', target: 'router', animated: false, style: { stroke: '#ff9800' } },
    { id: 'e-conflict-verifier', source: 'conflict', target: 'verifier', animated: false },
];

interface AgentFlowProps {
    agentStatuses?: Record<string, string>;
    onAgentClick?: (agentId: string) => void;
}

export default function AgentFlow({ agentStatuses = {}, onAgentClick }: AgentFlowProps) {
    const [nodes, setNodes, onNodesChange] = useNodesState(initialNodes);
    const [edges, setEdges, onEdgesChange] = useEdgesState(initialEdges);

    // Update node statuses when agentStatuses changes
    useEffect(() => {
        setNodes((nds) =>
            nds.map((node) => {
                const status = agentStatuses[node.id] || 'pending';
                return {
                    ...node,
                    data: { ...node.data, status },
                };
            })
        );

        // Animate edges based on status
        setEdges((eds) =>
            eds.map((edge) => {
                const sourceStatus = agentStatuses[edge.source];
                return {
                    ...edge,
                    animated: sourceStatus === 'running',
                };
            })
        );
    }, [agentStatuses, setNodes, setEdges]);

    const onNodeClick = useCallback(
        (_: React.MouseEvent, node: Node) => {
            if (onAgentClick) {
                onAgentClick(node.id);
            }
        },
        [onAgentClick]
    );

    return (
        <div className="w-full h-[600px] bg-gray-900 rounded-xl overflow-hidden">
            <ReactFlow
                nodes={nodes}
                edges={edges}
                onNodesChange={onNodesChange}
                onEdgesChange={onEdgesChange}
                onNodeClick={onNodeClick}
                nodeTypes={nodeTypes}
                fitView
                attributionPosition="bottom-left"
            >
                <Controls className="bg-gray-800" />
                <MiniMap
                    nodeColor={(node) => {
                        switch (node.data?.status) {
                            case 'running':
                                return '#3b82f6';
                            case 'complete':
                                return '#22c55e';
                            case 'error':
                                return '#ef4444';
                            default:
                                return '#6b7280';
                        }
                    }}
                    className="bg-gray-800"
                />
                <Background variant={BackgroundVariant.Dots} gap={12} size={1} color="#374151" />
            </ReactFlow>
        </div>
    );
}
