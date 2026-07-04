'use client';

import React, { useState, useEffect } from 'react';

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

interface User {
    id: string;
    email: string;
    name: string;
    picture: string;
}

export default function LoginButton() {
    const [user, setUser] = useState<User | null>(null);
    const [loading, setLoading] = useState(true);
    const [showDropdown, setShowDropdown] = useState(false);

    useEffect(() => {
        // Check for existing login
        const storedUser = localStorage.getItem('user');
        if (storedUser) {
            try {
                setUser(JSON.parse(storedUser));
            } catch (e) {
                console.warn('Invalid stored user');
            }
        }
        setLoading(false);
    }, []);

    const handleLogin = async () => {
        try {
            const response = await fetch(`${API_BASE_URL}/auth/google?redirect_uri=${encodeURIComponent(window.location.origin + '/auth/callback')}`);
            const data = await response.json();

            // Redirect to Google OAuth
            window.location.href = data.auth_url;
        } catch (e) {
            console.error('Login error:', e);
        }
    };

    const handleLogout = async () => {
        try {
            const token = localStorage.getItem('auth_token');

            await fetch(`${API_BASE_URL}/auth/logout`, {
                method: 'POST',
                headers: {
                    'Authorization': `Bearer ${token}`
                }
            });

            // Clear local storage
            localStorage.removeItem('auth_token');
            localStorage.removeItem('user');
            localStorage.removeItem('dynamotrip_user_id');

            setUser(null);
            setShowDropdown(false);

            // Reload page
            window.location.reload();
        } catch (e) {
            console.error('Logout error:', e);
        }
    };

    if (loading) {
        return (
            <div className="w-10 h-10 bg-gray-200 rounded-full animate-pulse"></div>
        );
    }

    if (!user) {
        return (
            <button
                onClick={handleLogin}
                className="flex items-center gap-2 bg-white text-gray-800 px-4 py-2 rounded-full font-medium shadow-md hover:shadow-lg transition border border-gray-200"
            >
                <svg className="w-5 h-5" viewBox="0 0 24 24">
                    <path
                        fill="#4285F4"
                        d="M22.56 12.25c0-.78-.07-1.53-.2-2.25H12v4.26h5.92c-.26 1.37-1.04 2.53-2.21 3.31v2.77h3.57c2.08-1.92 3.28-4.74 3.28-8.09z"
                    />
                    <path
                        fill="#34A853"
                        d="M12 23c2.97 0 5.46-.98 7.28-2.66l-3.57-2.77c-.98.66-2.23 1.06-3.71 1.06-2.86 0-5.29-1.93-6.16-4.53H2.18v2.84C3.99 20.53 7.7 23 12 23z"
                    />
                    <path
                        fill="#FBBC05"
                        d="M5.84 14.09c-.22-.66-.35-1.36-.35-2.09s.13-1.43.35-2.09V7.07H2.18C1.43 8.55 1 10.22 1 12s.43 3.45 1.18 4.93l2.85-2.22.81-.62z"
                    />
                    <path
                        fill="#EA4335"
                        d="M12 5.38c1.62 0 3.06.56 4.21 1.64l3.15-3.15C17.45 2.09 14.97 1 12 1 7.7 1 3.99 3.47 2.18 7.07l3.66 2.84c.87-2.6 3.3-4.53 6.16-4.53z"
                    />
                </svg>
                <span>Sign in</span>
            </button>
        );
    }

    return (
        <div className="relative">
            <button
                onClick={() => setShowDropdown(!showDropdown)}
                className="flex items-center gap-2 bg-white rounded-full p-1 pr-4 shadow-md hover:shadow-lg transition"
            >
                <img
                    src={user.picture}
                    alt={user.name}
                    className="w-8 h-8 rounded-full"
                />
                <span className="text-gray-800 font-medium text-sm hidden md:block">
                    {user.name.split(' ')[0]}
                </span>
            </button>

            {showDropdown && (
                <div className="absolute right-0 mt-2 w-64 bg-white rounded-xl shadow-xl border border-gray-100 py-2 z-50">
                    <div className="px-4 py-3 border-b border-gray-100">
                        <div className="font-medium text-gray-900">{user.name}</div>
                        <div className="text-sm text-gray-500">{user.email}</div>
                    </div>
                    <button
                        onClick={handleLogout}
                        className="w-full text-left px-4 py-2 text-gray-700 hover:bg-gray-50 flex items-center gap-2"
                    >
                        <span>🚪</span>
                        Sign out
                    </button>
                </div>
            )}
        </div>
    );
}
