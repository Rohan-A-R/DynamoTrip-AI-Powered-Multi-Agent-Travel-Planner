'use client';

import { useEffect, useState } from 'react';
import { useRouter, useSearchParams } from 'next/navigation';

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

export default function AuthCallback() {
    const router = useRouter();
    const searchParams = useSearchParams();
    const [status, setStatus] = useState<'loading' | 'success' | 'error'>('loading');
    const [error, setError] = useState<string>('');

    useEffect(() => {
        const code = searchParams.get('code');

        if (!code) {
            setStatus('error');
            setError('No authorization code received');
            return;
        }

        // Exchange code for token
        async function handleCallback() {
            try {
                const response = await fetch(`${API_BASE_URL}/auth/google/callback`, {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json',
                    },
                    body: JSON.stringify({
                        code,
                        redirect_uri: `${window.location.origin}/auth/callback`
                    }),
                });

                if (!response.ok) {
                    throw new Error('Authentication failed');
                }

                const data = await response.json();

                // Store token and user info in localStorage
                localStorage.setItem('auth_token', data.token);
                localStorage.setItem('user', JSON.stringify(data.user));

                // Update the user ID for preference learning
                localStorage.setItem('dynamotrip_user_id', data.user.email);

                setStatus('success');

                // Redirect to home after 1 second
                setTimeout(() => {
                    router.push('/');
                }, 1500);

            } catch (e: any) {
                console.error('Auth error:', e);
                setStatus('error');
                setError(e.message || 'Authentication failed');
            }
        }

        handleCallback();
    }, [searchParams, router]);

    return (
        <div className="min-h-screen bg-gradient-to-br from-rose-500 to-orange-500 flex items-center justify-center">
            <div className="bg-white rounded-2xl shadow-xl p-8 max-w-md w-full mx-4 text-center">
                {status === 'loading' && (
                    <>
                        <div className="text-6xl mb-4 animate-bounce">🔐</div>
                        <h1 className="text-2xl font-bold text-gray-900 mb-2">Signing you in...</h1>
                        <p className="text-gray-600">Please wait while we complete authentication</p>
                        <div className="mt-6">
                            <div className="w-12 h-12 border-4 border-rose-500 border-t-transparent rounded-full animate-spin mx-auto"></div>
                        </div>
                    </>
                )}

                {status === 'success' && (
                    <>
                        <div className="text-6xl mb-4">✅</div>
                        <h1 className="text-2xl font-bold text-gray-900 mb-2">Welcome to DynamoTrip!</h1>
                        <p className="text-gray-600">Login successful. Redirecting...</p>
                        <div className="mt-6 text-green-500 font-medium">
                            Taking you to the app!
                        </div>
                    </>
                )}

                {status === 'error' && (
                    <>
                        <div className="text-6xl mb-4">❌</div>
                        <h1 className="text-2xl font-bold text-gray-900 mb-2">Login Failed</h1>
                        <p className="text-red-500 mb-4">{error}</p>
                        <button
                            onClick={() => router.push('/')}
                            className="bg-rose-500 text-white px-6 py-3 rounded-full font-medium hover:bg-rose-600 transition"
                        >
                            Back to Home
                        </button>
                    </>
                )}
            </div>
        </div>
    );
}
