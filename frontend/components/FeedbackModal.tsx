"use client";

import { useState, useEffect } from 'react';
import { submitFeedback } from '../lib/api';

interface FeedbackModalProps {
    isOpen: boolean;
    onClose: () => void;
    destination: string;
    userId: string;
}

export default function FeedbackModal({ isOpen, onClose, destination, userId }: FeedbackModalProps) {
    const [rating, setRating] = useState(0);
    const [hoverRating, setHoverRating] = useState(0);
    const [expanded, setExpanded] = useState(false);
    const [feedbackTags, setFeedbackTags] = useState<string[]>([]);
    const [comments, setComments] = useState('');
    const [submitting, setSubmitting] = useState(false);
    const [submitted, setSubmitted] = useState(false);

    const availableTags = [
        'Matched my budget',
        'Great weather',
        'Unique activities',
        'Beautiful scenery'
    ];

    const toggleTag = (tag: string) => {
        if (feedbackTags.includes(tag)) {
            setFeedbackTags(feedbackTags.filter(t => t !== tag));
        } else {
            setFeedbackTags([...feedbackTags, tag]);
        }
    };

    const handleSubmit = async () => {
        if (rating === 0) return;

        setSubmitting(true);
        try {
            await submitFeedback(userId, destination, rating, feedbackTags, comments);
            setSubmitted(true);
            // Auto-close after 2 seconds
            setTimeout(() => {
                onClose();
                // Reset form
                setRating(0);
                setFeedbackTags([]);
                setComments('');
                setSubmitted(false);
                setExpanded(false);
            }, 2000);
        } catch (error) {
            console.error('Failed to submit feedback');
        } finally {
            setSubmitting(false);
        }
    };

    // Reset when destination changes
    useEffect(() => {
        setRating(0);
        setFeedbackTags([]);
        setComments('');
        setSubmitted(false);
        setExpanded(false);
    }, [destination]);

    if (!isOpen) return null;

    // Show success message after submission
    if (submitted) {
        return (
            <div className="fixed bottom-6 right-6 z-40 animate-in slide-in-from-right">
                <div className="bg-green-500 text-white rounded-xl p-4 shadow-lg flex items-center gap-3">
                    <span className="text-2xl">✅</span>
                    <div>
                        <div className="font-semibold">Thanks for your feedback!</div>
                        <div className="text-sm opacity-90">Rated {rating} stars</div>
                    </div>
                </div>
            </div>
        );
    }

    return (
        <div className="fixed bottom-6 right-6 z-40 animate-in slide-in-from-right">
            <div className="bg-white rounded-2xl shadow-2xl border border-gray-200 overflow-hidden" style={{ width: expanded ? '320px' : '280px' }}>
                {/* Header - Always visible */}
                <div className="bg-gradient-to-r from-orange-500 to-pink-500 text-white p-4">
                    <div className="flex items-center justify-between">
                        <div className="flex items-center gap-2">
                            <span className="text-xl">⭐</span>
                            <span className="font-semibold">Rate this trip</span>
                        </div>
                        <button
                            onClick={onClose}
                            className="text-white/80 hover:text-white text-lg"
                        >
                            ✕
                        </button>
                    </div>
                    <div className="text-sm text-white/80 mt-1">{destination}</div>
                </div>

                {/* Star Rating - Always visible */}
                <div className="p-4 bg-gray-50">
                    <div className="flex justify-center gap-1 mb-2">
                        {[1, 2, 3, 4, 5].map((star) => (
                            <button
                                key={star}
                                onClick={() => {
                                    setRating(star);
                                    if (!expanded) setExpanded(true);
                                }}
                                onMouseEnter={() => setHoverRating(star)}
                                onMouseLeave={() => setHoverRating(0)}
                                className="text-3xl transition-transform hover:scale-110"
                            >
                                {star <= (hoverRating || rating) ? '⭐' : '☆'}
                            </button>
                        ))}
                    </div>
                    <p className="text-center text-xs text-gray-500">
                        {rating === 0 ? 'Tap a star to rate' : `${rating}/5 stars`}
                    </p>
                </div>

                {/* Expanded content - Shows after rating */}
                {expanded && rating > 0 && (
                    <div className="p-4 border-t border-gray-100">
                        {/* Quick tags */}
                        <div className="mb-3">
                            <div className="text-xs font-medium text-gray-600 mb-2">Quick feedback:</div>
                            <div className="flex flex-wrap gap-1.5">
                                {availableTags.map((tag) => (
                                    <button
                                        key={tag}
                                        onClick={() => toggleTag(tag)}
                                        className={`px-2 py-1 rounded-full text-xs transition ${feedbackTags.includes(tag)
                                                ? 'bg-orange-500 text-white'
                                                : 'bg-gray-100 text-gray-600 hover:bg-gray-200'
                                            }`}
                                    >
                                        {feedbackTags.includes(tag) ? '✓' : '+'} {tag}
                                    </button>
                                ))}
                            </div>
                        </div>

                        {/* Comment */}
                        <textarea
                            value={comments}
                            onChange={(e) => setComments(e.target.value)}
                            placeholder="Optional comment..."
                            className="w-full px-3 py-2 text-sm border border-gray-200 rounded-lg resize-none focus:ring-2 focus:ring-orange-500 focus:border-transparent"
                            rows={2}
                        />

                        {/* Submit */}
                        <button
                            onClick={handleSubmit}
                            disabled={submitting}
                            className="w-full mt-3 py-2 bg-gradient-to-r from-orange-500 to-pink-500 text-white rounded-lg font-medium text-sm hover:shadow-md transition"
                        >
                            {submitting ? '...' : 'Submit Feedback'}
                        </button>
                    </div>
                )}

                {/* Quick submit if not expanded but rated */}
                {!expanded && rating > 0 && (
                    <div className="p-3 border-t border-gray-100 flex gap-2">
                        <button
                            onClick={() => setExpanded(true)}
                            className="flex-1 py-2 text-sm text-gray-600 hover:bg-gray-100 rounded-lg transition"
                        >
                            Add details
                        </button>
                        <button
                            onClick={handleSubmit}
                            disabled={submitting}
                            className="flex-1 py-2 bg-orange-500 text-white text-sm rounded-lg font-medium hover:bg-orange-600 transition"
                        >
                            {submitting ? '...' : 'Submit'}
                        </button>
                    </div>
                )}
            </div>
        </div>
    );
}
