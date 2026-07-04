'use client';

import React from 'react';

interface MetricCardProps {
    title: string;
    value: string | number;
    subtitle: string;
    icon: string;
    color?: 'purple' | 'blue' | 'green' | 'orange';
}

export function MetricCard({ title, value, subtitle, icon, color = 'purple' }: MetricCardProps) {
    const colorClasses = {
        purple: 'from-purple-600 to-purple-800',
        blue: 'from-blue-600 to-blue-800',
        green: 'from-green-600 to-green-800',
        orange: 'from-orange-500 to-orange-700',
    };

    return (
        <div className={`bg-gradient-to-br ${colorClasses[color]} rounded-xl p-4 text-white`}>
            <div className="flex items-center justify-between">
                <span className="text-sm opacity-80">{title}</span>
                <span className="text-2xl">{icon}</span>
            </div>
            <div className="text-3xl font-bold mt-2">{value}</div>
            <div className="text-sm opacity-70 mt-1">{subtitle}</div>
        </div>
    );
}

interface MetricsDashboardProps {
    csr: number;
    hallucinationRate: number;
    iterations: number;
    conflicts: number;
}

export default function MetricsDashboard({
    csr,
    hallucinationRate,
    iterations,
    conflicts,
}: MetricsDashboardProps) {
    return (
        <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
            <MetricCard
                title="CSR"
                value={`${(csr * 100).toFixed(1)}%`}
                subtitle="Constraint Satisfaction"
                icon="📊"
                color="purple"
            />
            <MetricCard
                title="Hallucination"
                value={`${(hallucinationRate * 100).toFixed(1)}%`}
                subtitle="Error Rate"
                icon="🎯"
                color="blue"
            />
            <MetricCard
                title="Iterations"
                value={iterations}
                subtitle="Self-Healing Loops"
                icon="🔄"
                color="green"
            />
            <MetricCard
                title="Conflicts"
                value={conflicts}
                subtitle="Detected Issues"
                icon="⚠️"
                color="orange"
            />
        </div>
    );
}
