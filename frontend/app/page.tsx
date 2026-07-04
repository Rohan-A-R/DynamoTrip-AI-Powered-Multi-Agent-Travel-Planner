'use client';

import React, { useState, useEffect } from 'react';
import { generatePlan, getDestinations, PlanResponse, recordInteraction, getUserId } from '@/lib/api';
import ResearchMetricsPanel from '@/components/ResearchMetricsPanel';
import UserInsightsPanel from '@/components/UserInsightsPanel';
import ABComparisonPanel from '@/components/ABComparisonPanel';
import LoginButton from '@/components/LoginButton';
import AgentTracesPanel from '@/components/AgentTracesPanel';
import DebateTranscriptPanel from '@/components/DebateTranscriptPanel';
import AgentWorkflowPanel from '@/components/AgentWorkflowPanel';
import UserPreferencePanel from '@/components/UserPreferencePanel';
import SearchHistoryPanel from '@/components/SearchHistoryPanel';
import FeedbackModal from '@/components/FeedbackModal';
import RecommendedDestinations from '@/components/RecommendedDestinations';

type Step = 'search' | 'destinations' | 'planning' | 'results';

export default function Home() {
  const [step, setStep] = useState<Step>('search');
  const [destinations, setDestinations] = useState<any[]>([]);
  const [selectedDestination, setSelectedDestination] = useState<string | null>(null);
  const [plan, setPlan] = useState<PlanResponse | null>(null);
  const [agentStatuses, setAgentStatuses] = useState<Record<string, string>>({});
  const [showAnalytics, setShowAnalytics] = useState(false);
  const [showFeedback, setShowFeedback] = useState(true);
  const [destinationDebate, setDestinationDebate] = useState<any>(null);
  const [formData, setFormData] = useState({
    interests: '',
    budget_level: 'Medium',
    duration: 7,
    season: 'Summer',
    budget_limit: 2000,
  });
  const [isScrolled, setIsScrolled] = useState(false);

  // Track scroll position for navbar styling
  useEffect(() => {
    const handleScroll = () => {
      setIsScrolled(window.scrollY > 100);
    };
    window.addEventListener('scroll', handleScroll);
    return () => window.removeEventListener('scroll', handleScroll);
  }, []);

  const handleSearch = async () => {
    setStep('planning');
    setAgentStatuses({ router: 'running' });
    await new Promise(r => setTimeout(r, 500));
    setAgentStatuses({ router: 'complete', destination: 'running' });

    try {
      const result = await getDestinations({
        interests: formData.interests,
        budget_level: formData.budget_level,
        duration: formData.duration,
        season: formData.season,
        budget_limit: formData.budget_limit,
        dietary_restrictions: [],
      });

      setAgentStatuses({ router: 'complete', destination: 'complete' });
      setDestinations(result.destinations || []);
      setDestinationDebate(result.debate_transcript || null);
      setStep('destinations');
    } catch (err) {
      console.error(err);
      setStep('search');
    }
  };

  const handleSelectDestination = async (dest: any) => {
    setSelectedDestination(dest.destination);
    setStep('planning');

    // Record interaction
    try {
      await recordInteraction({
        user_id: getUserId(),
        destination: dest.destination,
        action: 'accepted',
        metadata: { interests: formData.interests, budget_level: formData.budget_level, duration: formData.duration }
      });
    } catch (e) {
      console.warn('Could not record preference:', e);
    }

    // Start with initial agents - debate already happened during destination selection
    setAgentStatuses({ router: 'complete', destination: 'complete', debate: 'complete', weather: 'running' });

    // Start the actual API call - this is the real work
    const planPromise = generatePlan({
      ...formData,
      interests: formData.interests + `, ${dest.destination}`,
      dietary_restrictions: [],
    });

    // Simulate realistic agent progression while API works
    // Weather takes ~2-3 seconds
    await new Promise(r => setTimeout(r, 2500));
    setAgentStatuses(prev => ({ ...prev, weather: 'complete', itinerary: 'running' }));

    // Itinerary takes longest ~6-8 seconds (main LLM work)
    await new Promise(r => setTimeout(r, 5000));
    setAgentStatuses(prev => ({ ...prev, itinerary: 'complete', budget: 'running' }));

    // Budget ~2 seconds
    await new Promise(r => setTimeout(r, 2000));
    setAgentStatuses(prev => ({ ...prev, budget: 'complete', conflict: 'running' }));

    // Conflict detection ~1.5 seconds
    await new Promise(r => setTimeout(r, 1500));
    setAgentStatuses(prev => ({ ...prev, conflict: 'complete', verifier: 'running' }));

    try {
      // Wait for actual API result
      const result = await planPromise;

      // Mark verifier complete when we have results
      setAgentStatuses(prev => ({ ...prev, verifier: 'complete' }));

      // Small delay to show verification complete
      await new Promise(r => setTimeout(r, 500));

      result.destination = dest.destination;
      result.destinations = [dest];
      setPlan(result);
      setStep('results');
    } catch (err) {
      console.error('API Error:', err);
      setAgentStatuses(prev => ({ ...prev, verifier: 'error' }));
      setStep('destinations');
    }
  };

  const resetSearch = () => {
    setStep('search');
    setDestinations([]);
    setSelectedDestination(null);
    setPlan(null);
    setAgentStatuses({});
  };

  // Handle click on recommended destination
  const handleRecommendedPlan = async (destination: string) => {
    // Set the destination and trigger planning directly
    setSelectedDestination(destination);
    setStep('planning');

    try {
      await recordInteraction({
        user_id: getUserId(),
        destination: destination,
        action: 'accepted',
        metadata: { source: 'recommendation', interests: formData.interests, budget_level: formData.budget_level }
      });
    } catch (e) {
      console.warn('Could not record preference:', e);
    }

    // Start with router and destination, then debate
    setAgentStatuses({ router: 'complete', destination: 'running' });

    // Start the actual API call in parallel
    const planPromise = generatePlan({
      ...formData,
      interests: formData.interests + `, ${destination}`,
      dietary_restrictions: [],
    });

    // Destination selection ~1 second
    await new Promise(r => setTimeout(r, 1000));
    setAgentStatuses(prev => ({ ...prev, destination: 'complete', debate: 'running' }));

    // Debate coordinator ~1.5 seconds
    await new Promise(r => setTimeout(r, 1500));
    setAgentStatuses(prev => ({ ...prev, debate: 'complete', weather: 'running' }));

    // Weather ~2 seconds
    await new Promise(r => setTimeout(r, 2000));
    setAgentStatuses(prev => ({ ...prev, weather: 'complete', itinerary: 'running' }));

    // Itinerary ~5 seconds
    await new Promise(r => setTimeout(r, 5000));
    setAgentStatuses(prev => ({ ...prev, itinerary: 'complete', budget: 'running' }));

    // Budget ~1.5 seconds
    await new Promise(r => setTimeout(r, 1500));
    setAgentStatuses(prev => ({ ...prev, budget: 'complete', conflict: 'running' }));

    // Conflict detection ~1 second
    await new Promise(r => setTimeout(r, 1000));
    setAgentStatuses(prev => ({ ...prev, conflict: 'complete', verifier: 'running' }));

    try {
      const result = await planPromise;

      setAgentStatuses(prev => ({ ...prev, verifier: 'complete' }));
      await new Promise(r => setTimeout(r, 500));

      result.destination = destination;
      setPlan(result);
      setShowFeedback(true);
      setStep('results');
    } catch (err) {
      console.error('API Error:', err);
      setAgentStatuses(prev => ({ ...prev, verifier: 'error' }));
      setStep('search');
    }
  };

  return (
    <div className="min-h-screen bg-background">
      {/* Navbar - Dynamic Glass/Solid Design */}
      <nav className={`fixed top-0 w-full z-50 transition-all duration-300 ${isScrolled
        ? 'bg-white/95 backdrop-blur-xl shadow-lg border-b border-border/20'
        : 'bg-white/10 backdrop-blur-lg border-b border-white/10'
        }`}>
        <div className="max-w-7xl mx-auto px-6 py-4">
          <div className="flex items-center justify-between">
            {/* Logo */}
            <div onClick={resetSearch} className="flex items-center gap-3 cursor-pointer group">
              <div className="relative">
                <div className="w-11 h-11 bg-gradient-to-br from-primary to-terracotta rounded-xl flex items-center justify-center shadow-lg group-hover:shadow-xl transition-all duration-300 group-hover:scale-105">
                  <span className="text-xl">🧭</span>
                </div>
              </div>
              <div className="flex flex-col">
                <span className={`text-xl font-bold tracking-tight leading-tight drop-shadow-sm transition-colors duration-300 ${isScrolled ? 'text-foreground' : 'text-white'
                  }`} style={{ fontFamily: 'Playfair Display, serif' }}>
                  DynamoTrip
                </span>
                <span className={`text-[10px] -mt-0.5 font-medium tracking-wide transition-colors duration-300 ${isScrolled ? 'text-muted-foreground' : 'text-white/70'
                  }`}>
                  AI-Powered Travel
                </span>
              </div>
            </div>

            {/* Nav Links - Center */}
            <div className={`hidden md:flex items-center gap-1 backdrop-blur-sm rounded-full px-2 py-1 transition-colors duration-300 ${isScrolled ? 'bg-sand-light/50' : 'bg-white/10'
              }`}>
              <a href="#" className={`flex items-center gap-2 px-4 py-2 rounded-full transition-all font-medium text-sm ${isScrolled
                ? 'text-muted-foreground hover:text-primary hover:bg-sand-light'
                : 'text-white/80 hover:text-white hover:bg-white/15'
                }`}>
                <span className="text-sm">🌍</span>
                <span>Destinations</span>
              </a>
              <a href="#" className={`flex items-center gap-2 px-4 py-2 rounded-full transition-all font-medium text-sm ${isScrolled
                ? 'text-muted-foreground hover:text-primary hover:bg-sand-light'
                : 'text-white/80 hover:text-white hover:bg-white/15'
                }`}>
                <span className="text-sm">✨</span>
                <span>AI Planning</span>
              </a>
              <a href="#" className={`flex items-center gap-2 px-4 py-2 rounded-full transition-all font-medium text-sm ${isScrolled
                ? 'text-muted-foreground hover:text-primary hover:bg-sand-light'
                : 'text-white/80 hover:text-white hover:bg-white/15'
                }`}>
                <span className="text-sm">📖</span>
                <span>Guides</span>
              </a>
            </div>

            {/* CTA */}
            <div className="flex items-center gap-3">
              <LoginButton />
            </div>
          </div>
        </div>
      </nav>

      {/* Hero Section */}
      {step === 'search' && (
        <section className="relative min-h-screen flex items-center overflow-hidden">
          {/* Background Video */}
          <div className="absolute inset-0 z-0">
            <video
              autoPlay
              muted
              loop
              playsInline
              className="w-full h-full object-cover"
              poster="https://images.unsplash.com/photo-1488646953014-85cb44e25828?w=1920&q=80"
            >
              <source
                src="https://videos.pexels.com/video-files/1093662/1093662-hd_1920_1080_30fps.mp4"
                type="video/mp4"
              />
              {/* Fallback image if video doesn't load */}
              <img
                src="https://images.unsplash.com/photo-1488646953014-85cb44e25828?w=1920&q=80"
                alt="Beautiful travel destination"
                className="w-full h-full object-cover"
              />
            </video>
            {/* Gradient Overlays */}
            <div className="absolute inset-0 bg-gradient-to-r from-foreground/90 via-foreground/70 to-foreground/50" />
            <div className="absolute inset-0 bg-gradient-to-t from-foreground/80 via-transparent to-transparent" />
          </div>

          {/* Content - Two Column Layout */}
          <div className="relative z-10 max-w-7xl mx-auto px-6 py-24 w-full">
            <div className="grid lg:grid-cols-2 gap-12 items-center">

              {/* Left Column - Headline & Search Form */}
              <div>
                {/* Badge */}
                <div className="inline-flex items-center gap-2 bg-cream/20 backdrop-blur-sm text-cream px-4 py-2 rounded-full text-sm font-medium mb-6 border border-cream/20">
                  <span className="w-2 h-2 bg-cream rounded-full animate-pulse"></span>
                  AI-Powered Travel Planning
                </div>

                {/* Headline */}
                <h1 className="text-5xl md:text-6xl font-bold text-cream mb-6 leading-tight" style={{ fontFamily: 'Playfair Display, serif' }}>
                  Discover Your
                  <span className="block text-terracotta-light">Perfect Escape</span>
                </h1>

                <p className="text-lg text-cream/80 mb-8">
                  Let our AI craft personalized travel experiences tailored just for you.
                </p>

                {/* Search Form */}
                <div className="bg-cream/95 backdrop-blur-xl rounded-2xl p-6 shadow-elevated">
                  <div className="space-y-4">
                    {/* Interests */}
                    <div>
                      <label className="flex items-center gap-2 text-sm font-semibold text-foreground mb-2">
                        📍 What are you looking for?
                      </label>
                      <input
                        type="text"
                        placeholder="Beach, Adventure, Culture, Relaxation..."
                        value={formData.interests}
                        onChange={(e) => setFormData({ ...formData, interests: e.target.value })}
                        className="w-full px-4 py-3 text-base border-2 border-border rounded-xl focus:border-primary focus:ring-4 focus:ring-primary/10 outline-none transition bg-background"
                      />
                    </div>

                    {/* Duration & Budget Style */}
                    <div className="grid grid-cols-2 gap-4">
                      <div>
                        <label className="flex items-center gap-2 text-sm font-semibold text-foreground mb-2">
                          📅 Duration
                        </label>
                        <select
                          value={formData.duration}
                          onChange={(e) => setFormData({ ...formData, duration: parseInt(e.target.value) })}
                          className="w-full px-4 py-3 text-base border-2 border-border rounded-xl focus:border-primary focus:ring-4 focus:ring-primary/10 outline-none transition bg-background cursor-pointer"
                        >
                          {[3, 5, 7, 10, 14, 21].map(d => (
                            <option key={d} value={d}>{d} Days</option>
                          ))}
                        </select>
                      </div>

                      <div>
                        <label className="flex items-center gap-2 text-sm font-semibold text-foreground mb-2">
                          💼 Budget Style
                        </label>
                        <select
                          value={formData.budget_level}
                          onChange={(e) => setFormData({ ...formData, budget_level: e.target.value })}
                          className="w-full px-4 py-3 text-base border-2 border-border rounded-xl focus:border-primary focus:ring-4 focus:ring-primary/10 outline-none transition bg-background cursor-pointer"
                        >
                          <option value="Budget">Budget Traveler</option>
                          <option value="Medium">Comfort Seeker</option>
                          <option value="Luxury">Luxury Explorer</option>
                        </select>
                      </div>
                    </div>

                    {/* Budget Limit */}
                    <div>
                      <div className="flex justify-between items-center mb-2">
                        <label className="text-sm font-semibold text-foreground">Max Budget</label>
                        <span className="text-lg font-bold text-primary" style={{ fontFamily: 'Playfair Display, serif' }}>
                          ${formData.budget_limit.toLocaleString()}
                        </span>
                      </div>
                      <input
                        type="range"
                        min="500"
                        max="10000"
                        step="100"
                        value={formData.budget_limit}
                        onChange={(e) => setFormData({ ...formData, budget_limit: parseInt(e.target.value) })}
                        className="w-full h-2 bg-sand rounded-full appearance-none cursor-pointer accent-primary"
                      />
                    </div>
                  </div>

                  {/* Search Button */}
                  <button
                    onClick={handleSearch}
                    disabled={!formData.interests.trim()}
                    className="w-full mt-4 py-4 bg-gradient-hero text-primary-foreground text-lg font-semibold rounded-xl shadow-card hover:shadow-elevated transition-all disabled:opacity-50 disabled:cursor-not-allowed flex items-center justify-center gap-3"
                  >
                    ✨ Find My Perfect Destination
                  </button>
                </div>

                {/* Trust Badges */}
                <div className="flex flex-wrap items-center gap-6 mt-6 text-cream/70">
                  <div className="flex items-center gap-2 text-sm">
                    <span className="w-2 h-2 bg-sage rounded-full"></span>
                    Verified Destinations
                  </div>
                  <div className="flex items-center gap-2 text-sm">
                    <span className="w-2 h-2 bg-terracotta-light rounded-full"></span>
                    Real-time Weather
                  </div>
                  <div className="flex items-center gap-2 text-sm">
                    <span className="w-2 h-2 bg-sand rounded-full"></span>
                    AI Self-Healing
                  </div>
                </div>
              </div>

              {/* Right Column - 3 Steps */}
              <div className="hidden lg:block">
                <div className="bg-black/5 rounded-3xl p-8 ">
                  <h3 className="text-2xl font-bold text-white mb-8 text-center" style={{ fontFamily: 'Playfair Display, serif' }}>
                    How It Works
                  </h3>

                  <div className="space-y-4">
                    {[
                      { step: '1', icon: '💭', title: 'Tell Us Your Dreams', desc: 'Share your interests, budget, and travel dates.' },
                      { step: '2', icon: '🤖', title: 'AI Does the Hard Work', desc: 'We research destinations, check weather, verify places.' },
                      { step: '3', icon: '✈️', title: 'Pack Your Bags!', desc: 'Get a complete verified itinerary in minutes.' },
                    ].map((item, i) => (
                      <div key={i} className="flex gap-4 items-start">
                        <div className="flex-shrink-0">
                          <div className="w-12 h-12 bg-white/20 backdrop-blur-sm rounded-lg flex items-center justify-center border border-white/30">
                            <span className="text-xl">{item.icon}</span>
                          </div>
                        </div>
                        <div>
                          <div className="text-xs font-bold text-white/70 mb-0.5">STEP {item.step}</div>
                          <div className="font-bold text-white text-base mb-0.5">{item.title}</div>
                          <div className="text-white/80 text-sm leading-snug">{item.desc}</div>
                        </div>
                      </div>
                    ))}
                  </div>

                  {/* Quick stat */}
                  <div className="mt-6 pt-5 border-t border-white/20 flex items-center justify-center gap-3">
                    <div className="text-3xl font-bold text-white">⚡ 2 min</div>
                    <div className="text-white/70 text-sm">Average<br />planning time</div>
                  </div>
                </div>
              </div>

            </div>
          </div>
        </section>
      )}

      {/* Recommended Destinations Section */}
      {step === 'search' && (
        <section className="py-16 px-6 bg-gradient-to-b from-background to-sand-light">
          <div className="max-w-6xl mx-auto">
            <RecommendedDestinations onPlanDestination={handleRecommendedPlan} />
          </div>
        </section>
      )}

      {/* Why Users Love Us - Benefits focused */}
      {step === 'search' && (
        <section className="py-20 px-6 bg-sand-light">
          <div className="max-w-6xl mx-auto">
            <div className="text-center mb-16">
              <div className="inline-flex items-center gap-2 bg-sage/10 text-sage px-4 py-2 rounded-full text-sm font-medium mb-6">
                ⭐ Loved by Travelers
              </div>
              <h2 className="text-4xl font-bold text-foreground mb-4" style={{ fontFamily: 'Playfair Display, serif' }}>
                What Makes Us Different
              </h2>
              <p className="text-xl text-muted-foreground max-w-2xl mx-auto">
                We don't just suggest places—we create experiences tailored to YOU
              </p>
            </div>

            <div className="grid md:grid-cols-2 gap-8">
              {/* Left column - Big benefit */}
              <div className="bg-gradient-to-br from-primary to-terracotta rounded-3xl p-8 text-white relative overflow-hidden">
                <div className="absolute top-0 right-0 w-64 h-64 bg-white/10 rounded-full -translate-y-1/2 translate-x-1/2"></div>
                <div className="relative z-10">
                  <div className="text-6xl mb-4">🎯</div>
                  <h3 className="text-2xl font-bold mb-4" style={{ fontFamily: 'Playfair Display, serif' }}>
                    Your Perfect Trip, Every Time
                  </h3>
                  <p className="text-white/90 text-lg leading-relaxed mb-6">
                    Our AI remembers your preferences. Love beach sunsets? Prefer boutique hotels over chains? Allergic to long walks?
                    We adapt to YOU, not the other way around.
                  </p>
                  <div className="flex items-center gap-4 text-sm">
                    <div className="flex items-center gap-2">
                      <span className="w-2 h-2 bg-white rounded-full"></span>
                      Learns your style
                    </div>
                    <div className="flex items-center gap-2">
                      <span className="w-2 h-2 bg-white rounded-full"></span>
                      Gets smarter over time
                    </div>
                  </div>
                </div>
              </div>

              {/* Right column - Smaller benefits */}
              <div className="space-y-6">
                {[
                  {
                    icon: '⏱️',
                    title: 'Save 10+ Hours of Research',
                    desc: 'Skip the endless tabs. Get flight options, hotels, activities, and costs—all in one place.'
                  },
                  {
                    icon: '🌧️',
                    title: 'Weather-Proof Plans',
                    desc: 'Rainy day coming? We automatically suggest indoor alternatives. No umbrella-less surprises.'
                  },
                  {
                    icon: '✅',
                    title: 'Only Real Places',
                    desc: 'Every restaurant, museum, and attraction is verified. No phantom places or closed venues.'
                  },
                ].map((benefit, i) => (
                  <div key={i} className="bg-card rounded-2xl p-6 border border-border hover:shadow-elevated transition-all duration-300 flex gap-5">
                    <div className="w-14 h-14 bg-sand-light rounded-xl flex items-center justify-center flex-shrink-0">
                      <span className="text-2xl">{benefit.icon}</span>
                    </div>
                    <div>
                      <h4 className="font-bold text-foreground mb-1">{benefit.title}</h4>
                      <p className="text-muted-foreground text-sm">{benefit.desc}</p>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </div>
        </section>
      )}

      {/* Your Travel Profile Section - Visible on Home Page */}
      {step === 'search' && (
        <section className="py-20 px-6 bg-sand-light">
          <div className="max-w-6xl mx-auto">
            <div className="text-center mb-12">
              <h2 className="text-4xl font-bold text-foreground mb-4" style={{ fontFamily: 'Playfair Display, serif' }}>
                Your Travel Profile
              </h2>
              <p className="text-xl text-muted-foreground max-w-2xl mx-auto">
                Track your preferences and see personalized recommendations
              </p>
            </div>
            <div className="grid md:grid-cols-2 gap-8">
              <UserPreferencePanel userId={getUserId()} />
              <SearchHistoryPanel userId={getUserId()} />
            </div>
          </div>
        </section>
      )}

      {/* Destinations Section */}
      {step === 'destinations' && (
        <section className="pt-32 pb-20 px-6 min-h-screen bg-gradient-warm">
          <div className="max-w-6xl mx-auto">
            {/* Header */}
            <div className="text-center mb-16">
              <div className="inline-flex items-center gap-2 bg-sage-light text-sage px-4 py-2 rounded-full text-sm font-medium mb-6">
                🧭 AI-Curated Destinations
              </div>
              <h2 className="text-4xl md:text-5xl font-bold text-foreground mb-4" style={{ fontFamily: 'Playfair Display, serif' }}>
                Your Perfect Matches
              </h2>
              <p className="text-xl text-muted-foreground max-w-2xl mx-auto">
                Based on your preferences, our AI has curated these stunning destinations.
                Click any card to start planning your journey.
              </p>
            </div>

            {/* Grid */}
            <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-8 mb-12">
              {destinations.map((dest, index) => (
                <div
                  key={index}
                  onClick={() => handleSelectDestination(dest)}
                  className="group cursor-pointer"
                >
                  <div className="relative overflow-hidden rounded-2xl bg-card shadow-card hover:shadow-elevated transition-all duration-500">
                    {/* Dynamic Image from Google Places API with Fallback */}
                    <div className="h-64 relative overflow-hidden bg-gradient-to-br from-terracotta via-primary to-sage">
                      {dest.photo_url && (
                        <img
                          src={`${process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000'}${dest.photo_url}`}
                          alt={dest.destination}
                          className="w-full h-full object-cover transition-transform duration-500 group-hover:scale-110"
                          loading="lazy"
                          onError={(e) => {
                            // Hide on error, show gradient fallback
                            (e.target as HTMLImageElement).style.display = 'none';
                          }}
                        />
                      )}
                      {/* Gradient Overlay */}
                      <div className="absolute inset-0 bg-gradient-to-t from-foreground/80 via-foreground/30 to-transparent" />
                      <div className="absolute inset-0 bg-foreground/10 group-hover:bg-transparent transition-colors duration-500" />

                      {/* Overlay Content */}
                      <div className="absolute inset-0 p-6 flex flex-col justify-between">
                        <div className="flex justify-between items-start gap-2">
                          {/* Debate Score Badge */}
                          <span className={`px-3 py-1.5 rounded-full text-sm font-semibold shadow-soft ${dest.recommended
                            ? 'bg-sage text-white'
                            : 'bg-cream/95 backdrop-blur-sm text-foreground'
                            }`}>
                            {dest.recommended && '🏆 '}{dest.debate_score || 75}/100
                          </span>
                          {/* AI Recommended Badge */}
                          {dest.recommended && (
                            <span className="bg-primary text-white px-3 py-1.5 rounded-full text-xs font-bold shadow-soft animate-pulse">
                              ✨ AI Pick
                            </span>
                          )}
                          <div className="w-10 h-10 bg-cream/95 backdrop-blur-sm rounded-full flex items-center justify-center opacity-0 group-hover:opacity-100 transition-opacity ml-auto">
                            <span className="text-primary">→</span>
                          </div>
                        </div>

                        <div className="flex items-center gap-2 text-cream">
                          <span>📍</span>
                          <span className="text-sm font-medium">Explore Now</span>
                        </div>
                      </div>

                      {/* Hover Overlay */}
                      <div className="absolute inset-0 bg-gradient-to-t from-foreground/80 via-foreground/20 to-transparent opacity-0 group-hover:opacity-100 transition-opacity duration-500" />
                    </div>

                    {/* Content */}
                    <div className="p-6">
                      <h3 className="text-2xl font-bold text-foreground mb-2 group-hover:text-primary transition-colors" style={{ fontFamily: 'Playfair Display, serif' }}>
                        {dest.destination}
                      </h3>
                      <p className="text-muted-foreground mb-4 line-clamp-2">
                        {dest.description}
                      </p>

                      {/* Highlights */}
                      <div className="flex flex-wrap gap-2">
                        {dest.highlights?.slice(0, 3).map((highlight: string, i: number) => (
                          <span
                            key={i}
                            className="bg-sand-light text-foreground/80 px-3 py-1 rounded-full text-xs font-medium"
                          >
                            {highlight}
                          </span>
                        ))}
                      </div>
                    </div>
                  </div>
                </div>
              ))}
            </div>

            {/* Debate Transcript - Show AI Reasoning */}
            {destinationDebate && (
              <div className="mb-8">
                <DebateTranscriptPanel debate={destinationDebate} />
              </div>
            )}

            {/* Back Button */}
            <div className="text-center">
              <button
                onClick={resetSearch}
                className="inline-flex items-center gap-2 text-primary font-medium hover:gap-3 transition-all"
              >
                ← Back to Search
              </button>
            </div>
          </div>
        </section>
      )}

      {/* Planning Section - Enhanced Agent Workflow */}
      {step === 'planning' && (
        <section className="pt-32 pb-20 px-6 min-h-screen bg-gradient-warm">
          <div className="max-w-4xl mx-auto">
            <AgentWorkflowPanel
              agentStatuses={agentStatuses}
              selectedDestination={selectedDestination}
            />
          </div>
        </section>
      )}

      {/* Results Section */}
      {step === 'results' && plan && (
        <section className="pt-32 pb-20 px-6 bg-gradient-warm min-h-screen">
          <div className="max-w-6xl mx-auto">
            {/* Header */}
            <div className="text-center mb-12">
              <div className="inline-flex items-center gap-2 bg-sage-light text-sage px-4 py-2 rounded-full text-sm font-medium mb-6">
                ✓ Plan Generated Successfully
              </div>
              <h1 className="text-5xl md:text-6xl font-bold text-foreground mb-4" style={{ fontFamily: 'Playfair Display, serif' }}>
                Your Trip to{' '}
                <span className="text-primary">{plan.destination}</span>
              </h1>
              <p className="text-xl text-muted-foreground">
                {formData.duration} days • {formData.budget_level} budget
              </p>
              <div className="flex items-center justify-center gap-4 mt-4">
                <button
                  onClick={resetSearch}
                  className="inline-flex items-center gap-2 text-primary font-medium hover:gap-3 transition-all"
                >
                  ← Plan Another Trip
                </button>
                <span className="text-muted-foreground">•</span>
                <button
                  onClick={() => setShowAnalytics(!showAnalytics)}
                  className="inline-flex items-center gap-2 px-4 py-2 bg-card border border-border rounded-lg text-foreground font-medium hover:bg-sand-light transition-all"
                >
                  📊 {showAnalytics ? 'Hide' : 'View'} Research Analytics
                </button>
              </div>
            </div>

            {/* Analytics Panels - Hidden by default */}
            {showAnalytics && (
              <div className="mb-12 space-y-6">
                {plan.debate_transcript && <DebateTranscriptPanel debate={plan.debate_transcript} />}
                {plan.research_metrics && <ResearchMetricsPanel metrics={plan.research_metrics} />}
                {plan.traces && plan.traces.length > 0 && <AgentTracesPanel traces={plan.traces} />}
                <UserInsightsPanel />
                <ABComparisonPanel preferences={{ ...formData, dietary_restrictions: [] }} />
              </div>
            )}

            {/* Weather & Budget Grid */}
            <div className="grid md:grid-cols-2 gap-8 mb-12">
              {/* Weather */}
              <div className="bg-card rounded-2xl p-8 shadow-card border border-border">
                <h3 className="text-2xl font-bold text-foreground mb-6 flex items-center gap-3" style={{ fontFamily: 'Playfair Display, serif' }}>
                  <div className="w-12 h-12 bg-sand-light rounded-xl flex items-center justify-center">
                    🌤️
                  </div>
                  Weather Forecast
                </h3>
                <div className="flex gap-3 overflow-x-auto pb-2">
                  {plan.weather?.daily?.slice(0, 5).map((day: any, i: number) => (
                    <div
                      key={i}
                      className="flex-shrink-0 text-center bg-sand-light rounded-xl p-4 min-w-[90px]"
                    >
                      <div className="text-xs text-muted-foreground mb-2 font-medium">
                        {day.date?.split('-').slice(1).join('/')}
                      </div>
                      <div className="text-3xl mb-2">☀️</div>
                      <div className="text-xl font-bold text-foreground">{day.temp_max}°</div>
                      <div className="text-sm text-muted-foreground">{day.temp_min}°</div>
                    </div>
                  ))}
                </div>
              </div>

              {/* Budget */}
              <div className="bg-card rounded-2xl p-8 shadow-card border border-border">
                <h3 className="text-2xl font-bold text-foreground mb-6 flex items-center gap-3" style={{ fontFamily: 'Playfair Display, serif' }}>
                  <div className="w-12 h-12 bg-sage-light rounded-xl flex items-center justify-center">
                    💰
                  </div>
                  Budget Breakdown
                </h3>
                <div className="text-center mb-6">
                  <div className="text-5xl font-bold text-primary mb-2" style={{ fontFamily: 'Playfair Display, serif' }}>
                    ${plan.budget?.total?.toLocaleString() || 0}
                  </div>
                  <div className="text-muted-foreground">Estimated Total</div>
                </div>
                <div className="grid grid-cols-3 gap-3">
                  <div className="bg-sand-light rounded-xl p-4 text-center">
                    <div className="text-lg font-bold text-foreground">
                      ${plan.budget?.accommodation || 0}
                    </div>
                    <div className="text-xs text-muted-foreground">Accommodation</div>
                  </div>
                  <div className="bg-sand-light rounded-xl p-4 text-center">
                    <div className="text-lg font-bold text-foreground">
                      ${plan.budget?.activities || 0}
                    </div>
                    <div className="text-xs text-muted-foreground">Activities</div>
                  </div>
                  <div className="bg-sand-light rounded-xl p-4 text-center">
                    <div className="text-lg font-bold text-foreground">
                      ${plan.budget?.food || 0}
                    </div>
                    <div className="text-xs text-muted-foreground">Food & Dining</div>
                  </div>
                </div>
              </div>
            </div>


            {/* Flights & Hotels */}
            <div className="grid md:grid-cols-2 gap-8 mb-12">
              {/* Flights */}
              <div className="bg-card rounded-2xl p-8 shadow-card border border-border">
                <h3 className="text-2xl font-bold text-foreground mb-6 flex items-center gap-3" style={{ fontFamily: 'Playfair Display, serif' }}>
                  <div className="w-12 h-12 bg-terracotta/10 rounded-xl flex items-center justify-center">
                    ✈️
                  </div>
                  Available Flights
                </h3>
                {plan.flights?.length ? (
                  <div className="space-y-4">
                    {plan.flights.slice(0, 3).map((flight: any, i: number) => (
                      <div
                        key={i}
                        className="bg-sand-light rounded-xl p-4 flex justify-between items-center"
                      >
                        <div>
                          <div className="font-bold text-foreground">{flight.airline}</div>
                          <div className="text-sm text-muted-foreground">
                            {flight.duration} • {flight.stops === 0 ? 'Direct' : `${flight.stops} stop`}
                          </div>
                        </div>
                        <div className="text-2xl font-bold text-primary" style={{ fontFamily: 'Playfair Display, serif' }}>
                          ${flight.price}
                        </div>
                      </div>
                    ))}
                  </div>
                ) : (
                  <div className="text-center text-muted-foreground py-8">
                    No flight data available
                  </div>
                )}
              </div>

              {/* Hotels */}
              <div className="bg-card rounded-2xl p-8 shadow-card border border-border">
                <h3 className="text-2xl font-bold text-foreground mb-6 flex items-center gap-3" style={{ fontFamily: 'Playfair Display, serif' }}>
                  <div className="w-12 h-12 bg-terracotta/10 rounded-xl flex items-center justify-center">
                    🏨
                  </div>
                  Recommended Hotels
                </h3>
                {plan.hotels?.length ? (
                  <div className="space-y-4">
                    {plan.hotels.slice(0, 3).map((hotel: any, i: number) => (
                      <div key={i} className="bg-sand-light rounded-xl p-4">
                        <div className="font-bold text-foreground">{hotel.name}</div>
                        {hotel.distance && (
                          <div className="text-sm text-muted-foreground mt-1 flex items-center gap-1">
                            📍 {hotel.distance} {hotel.distance_unit} from center
                          </div>
                        )}
                      </div>
                    ))}
                  </div>
                ) : (
                  <div className="text-center text-muted-foreground py-8">
                    No hotel data available
                  </div>
                )}
              </div>
            </div>

            {/* Itinerary */}
            {plan.itinerary && (
              <div className="bg-card rounded-2xl p-8 shadow-card border border-border mb-12">
                <h3 className="text-2xl font-bold text-foreground mb-8 flex items-center gap-3" style={{ fontFamily: 'Playfair Display, serif' }}>
                  <div className="w-12 h-12 bg-terracotta/10 rounded-xl flex items-center justify-center">
                    📅
                  </div>
                  Your Itinerary
                </h3>
                <div className="space-y-6">
                  {Object.entries(plan.itinerary)
                    .filter(([key]) => key.startsWith('day_'))
                    .map(([dayKey, dayData]: [string, any], index) => (
                      <div key={dayKey} className="relative pl-8 border-l-2 border-primary/30">
                        <div className="absolute -left-4 w-8 h-8 bg-gradient-hero rounded-full flex items-center justify-center text-primary-foreground font-bold text-sm">
                          {index + 1}
                        </div>
                        <div className="bg-sand-light rounded-xl p-6 ml-4">
                          <h4 className="text-xl font-bold text-foreground mb-4" style={{ fontFamily: 'Playfair Display, serif' }}>
                            {dayData.title || `Day ${index + 1}`}
                          </h4>
                          <div className="space-y-3">
                            {dayData.activities?.map((activity: any, i: number) => (
                              <div key={i} className="flex items-start gap-3">
                                <span className="text-primary font-medium text-sm min-w-[60px]">
                                  {activity.time}
                                </span>
                                <div>
                                  <div className="font-medium text-foreground">{activity.name}</div>
                                  {activity.description && (
                                    <div className="text-sm text-muted-foreground">
                                      {activity.description}
                                    </div>
                                  )}
                                </div>
                              </div>
                            ))}
                          </div>
                        </div>
                      </div>
                    ))}
                </div>
              </div>
            )}

            {/* Places */}
            {plan.places?.length > 0 && (
              <div className="bg-card rounded-2xl p-8 shadow-card border border-border mb-12">
                <h3 className="text-2xl font-bold text-foreground mb-6 flex items-center gap-3" style={{ fontFamily: 'Playfair Display, serif' }}>
                  <div className="w-12 h-12 bg-sage-light rounded-xl flex items-center justify-center">
                    📍
                  </div>
                  Verified Places
                </h3>
                <div className="grid md:grid-cols-3 gap-4">
                  {plan.places.slice(0, 6).map((place: any, i: number) => (
                    <div key={i} className="bg-sand-light rounded-xl p-4">
                      <div className="font-bold text-foreground">{place.name}</div>
                      {place.rating && (
                        <div className="flex items-center gap-1 mt-1">
                          <span className="text-terracotta">★</span>
                          <span className="font-medium">{place.rating}</span>
                          {place.user_ratings_total && (
                            <span className="text-muted-foreground text-sm">
                              ({place.user_ratings_total})
                            </span>
                          )}
                        </div>
                      )}
                      <div className="text-xs text-muted-foreground mt-1 line-clamp-2">
                        {place.address}
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {/* Conflicts */}
            {plan.conflicts?.length > 0 && (
              <div className="bg-destructive/10 rounded-2xl p-8 border border-destructive/20">
                <h3 className="text-xl font-bold text-destructive mb-4 flex items-center gap-3" style={{ fontFamily: 'Playfair Display, serif' }}>
                  ⚠️ Detected Conflicts
                </h3>
                <div className="space-y-3">
                  {plan.conflicts.map((conflict: any, i: number) => (
                    <div key={i} className="bg-card rounded-xl p-4 border border-destructive/20">
                      <div className="font-medium text-foreground">{conflict.description}</div>
                      <div className="text-sm text-sage mt-1">💡 {conflict.suggested_fix}</div>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>

          {/* Preference Learner Section */}
          <div className="max-w-7xl mx-auto px-6 mb-16">
            <div className="grid md:grid-cols-2 gap-8">
              <UserPreferencePanel userId={getUserId()} />
              <SearchHistoryPanel userId={getUserId()} />
            </div>
          </div>
        </section>
      )}

      {/* Feedback Modal */}
      {selectedDestination && step === 'results' && showFeedback && (
        <FeedbackModal
          isOpen={true}
          onClose={() => setShowFeedback(false)}
          destination={selectedDestination}
          userId={getUserId()}
        />
      )}

      {/* Footer */}
      {step !== 'planning' && (
        <footer className="bg-foreground text-background py-16 px-6">
          <div className="max-w-6xl mx-auto">
            <div className="grid md:grid-cols-4 gap-12 mb-12">
              {/* Brand */}
              <div className="md:col-span-2">
                <div className="flex items-center gap-3 mb-4">
                  <div className="w-12 h-12 bg-gradient-hero rounded-xl flex items-center justify-center">
                    🧭
                  </div>
                  <span className="text-2xl font-bold text-primary-foreground" style={{ fontFamily: 'Playfair Display, serif' }}>
                    DynamoTrip
                  </span>
                </div>
                <p className="text-primary-foreground/70 mb-6 max-w-sm">
                  AI-powered travel planning that crafts personalized journeys
                  tailored to your unique preferences and dreams.
                </p>
              </div>

              {/* Links */}
              <div>
                <h4 className="font-bold text-primary-foreground mb-4" style={{ fontFamily: 'Playfair Display, serif' }}>Explore</h4>
                <ul className="space-y-3">
                  <li><a href="#" className="text-primary-foreground/70 hover:text-primary-foreground transition-colors">Destinations</a></li>
                  <li><a href="#" className="text-primary-foreground/70 hover:text-primary-foreground transition-colors">Experiences</a></li>
                  <li><a href="#" className="text-primary-foreground/70 hover:text-primary-foreground transition-colors">AI Planning</a></li>
                  <li><a href="#" className="text-primary-foreground/70 hover:text-primary-foreground transition-colors">Travel Guides</a></li>
                </ul>
              </div>

              {/* Support */}
              <div>
                <h4 className="font-bold text-primary-foreground mb-4" style={{ fontFamily: 'Playfair Display, serif' }}>Support</h4>
                <ul className="space-y-3">
                  <li><a href="#" className="text-primary-foreground/70 hover:text-primary-foreground transition-colors">Help Center</a></li>
                  <li><a href="#" className="text-primary-foreground/70 hover:text-primary-foreground transition-colors">Contact Us</a></li>
                  <li><a href="#" className="text-primary-foreground/70 hover:text-primary-foreground transition-colors">Privacy Policy</a></li>
                  <li><a href="#" className="text-primary-foreground/70 hover:text-primary-foreground transition-colors">Terms of Service</a></li>
                </ul>
              </div>
            </div>

            {/* Bottom */}
            <div className="border-t border-primary-foreground/20 pt-8 flex flex-col md:flex-row justify-between items-center gap-4">
              <div className="text-primary-foreground/50 text-sm">
                © 2024 DynamoTrip. All rights reserved.
              </div>
              <div className="flex items-center gap-2 text-primary-foreground/50 text-sm">
                Made with ❤️ using AI
              </div>
            </div>
          </div>
        </footer>
      )}
    </div>
  );
}
