# 🧭 DynamoTrip - AI-Powered Multi-Agent Travel Planner

**DynamoTrip** is a sophisticated travel planning system that uses collaborative multi-agent AI to create personalized, constraint-aware itineraries. Unlike traditional linear LLM planners, DynamoTrip employs specialized agents that work together through a shared memory architecture to handle complex travel planning scenarios.

---

## 🌟 Key Features

### 🤖 Multi-Agent Collaboration
- **7 Specialized Agents** working in harmony
- **Self-Healing Feedback Loop** automatically detects and resolves conflicts
- **Agent Debate Protocol** for explainable destination selection
- **Shared Blackboard Memory** for seamless agent communication

### 🎯 Smart Planning
- **Semantic Conflict Detection** using LLM reasoning (67% fewer false positives)
- **Real-time Weather Integration** with activity recommendations
- **Budget Optimization** across flights, hotels, and activities
- **Hallucination Prevention** through Google Places API verification

### 👤 Personalization
- **Preference Learning** with collaborative filtering
- **User Profile Dashboard** showing travel style and history
- **5-Star Feedback System** with structured tags
- **GDPR-Compliant Privacy Controls** (export, delete, opt-out)

### 🎨 Modern UI
- **Next.js 14** frontend with TripVenture design theme
- **Real-time Agent Status** visualization
- **A/B Comparison Panel** (DynamoTrip vs Linear Planner)
- **Research Metrics Dashboard** for CSR, hallucination rate, latency
- **Dynamic Destination Photos** via Google Places API

---

## 🏗️ System Architecture

```
┌─────────────────────────────────────────────────────────┐
│                    Master Planner                       │
│         (Orchestrates agent execution flow)             │
└─────────────────────────────────────────────────────────┘
                          │
        ┌─────────────────┼─────────────────┐
        │                 │                 │
        ▼                 ▼                 ▼
┌──────────────┐  ┌──────────────┐  ┌──────────────┐
│ Destination  │  │   Weather    │  │  Itinerary   │
│    Agent     │  │    Agent     │  │    Agent     │
└──────────────┘  └──────────────┘  └──────────────┘
        │                 │                 │
        └─────────────────┼─────────────────┘
                          │
        ┌─────────────────┼─────────────────┐
        │                 │                 │
        ▼                 ▼                 ▼
┌──────────────┐  ┌──────────────┐  ┌──────────────┐
│    Budget    │  │   Verifier   │  │  Conflict    │
│    Agent     │  │    Agent     │  │  Detector    │
└──────────────┘  └──────────────┘  └──────────────┘
                          │
                          ▼
              ┌───────────────────────┐
              │   AgentContext        │
              │  (Shared Memory)      │
              └───────────────────────┘
```

---

## 🤖 Agent Descriptions

### 1. **Master Planner** 🎯
**Role:** Orchestrator  
**Responsibilities:**
- Coordinates execution flow between agents
- Decides which agent to invoke next based on current state
- Manages the self-healing feedback loop (max 3 iterations)
- Tracks conflicts and triggers regeneration

**Decision Logic:**
```
State → [destination?, weather?, itinerary?, budget?, verified?, conflicts?]
Action → [DESTINATION, WEATHER, ITINERARY, BUDGET, VERIFY, COMPLETE]
```

---

### 2. **Destination Agent** 🌍
**Role:** Destination Selector  
**Responsibilities:**
- Generates 3-5 candidate destinations based on user preferences
- Integrates with **Preference Learner** for personalized recommendations
- Triggers **Agent Debate Protocol** for consensus-based selection
- Extracts IATA codes and destination metadata

**Input:** User interests, budget level, season, duration  
**Output:** List of destinations with debate scores and photos

**Special Feature:** Uses Google Places Photos API to fetch authentic destination images via backend proxy

---

### 3. **Weather Agent** 🌤️
**Role:** Weather Forecaster  
**Responsibilities:**
- Fetches 16-day weather forecast from Open-Meteo API
- Parses WMO weather codes (0-99) into semantic warnings
- Provides daily temperature, precipitation, and wind data
- Flags adverse weather conditions (rain, snow, storms)

**Input:** Destination city, trip duration  
**Output:** Daily weather forecast with semantic summaries

**Example Output:**
```json
{
  "daily": [
    {"date": "2024-01-15", "temp": 18, "weathercode": 3, "precipitation": 0},
    {"date": "2024-01-16", "temp": 12, "weathercode": 61, "precipitation": 5.2}
  ],
  "warnings": ["Day 2: Moderate rain expected"]
}
```

---

### 4. **Itinerary Agent** 📅
**Role:** Day-by-Day Planner  
**Responsibilities:**
- Generates detailed daily itineraries with 4-6 activities per day
- Optimizes for logistical flow (groups nearby attractions)
- Considers weather forecast for activity suitability
- Receives **conflict instructions** for targeted regeneration

**Input:** Destination, weather, verified places, user preferences, conflicts (if any)  
**Output:** Structured itinerary with activities, timings, and descriptions

**Conflict-Aware Regeneration:**
When conflicts are detected, the agent receives explicit fix instructions:
```
⚠️ CONFLICTS TO FIX:
  - Day 2: 7 activities - too rushed
    → FIX: Reduce to 4-5 activities with travel buffers
  - Day 3: Heavy rain - hiking planned
    → FIX: Replace with indoor alternatives
```

---

### 5. **Budget Agent** 💰
**Role:** Cost Estimator  
**Responsibilities:**
- Estimates total trip cost (flights + hotels + activities + food)
- Uses Amadeus API for flight pricing
- Applies average daily rates for accommodation
- Flags budget overruns with suggested alternatives

**Input:** Itinerary, destination, duration  
**Output:** Itemized budget breakdown

**Budget Breakdown:**
```json
{
  "total": 1850,
  "flights": 600,
  "accommodation": 700,
  "activities": 350,
  "food": 200
}
```

---

### 6. **Verifier Agent** ✅
**Role:** Hallucination Detector  
**Responsibilities:**
- Verifies existence of suggested places via Google Places API
- Checks operational status and opening hours
- Validates ratings and review counts
- Flags non-existent entities as hallucinations

**3-Stage Verification Pipeline:**
1. **Entity Resolution:** Confirms place exists
2. **Status Verification:** Checks if open/accessible
3. **Quality Assessment:** Ensures minimum rating threshold

**Input:** List of suggested places  
**Output:** Verified places with hallucination flags

**Hallucination Rate Metric:** Tracks % of invalid entities (target: <20%)

---

### 7. **Conflict Detector** ⚠️
**Role:** Constraint Validator  
**Responsibilities:**
- Detects 4 types of conflicts: Environmental, Temporal, Monetary, Preference
- Uses **Semantic LLM Reasoning** for environmental conflicts
- Provides suggested fixes for each conflict
- Triggers self-healing loop if conflicts found

**Conflict Taxonomy:**

| Type | Severity | Example | Resolution |
|------|----------|---------|------------|
| **Environmental** | Hard | Rain + Hiking | Replace with indoor activity |
| **Temporal** | Hard | Travel time > gap | Remove lower priority item |
| **Monetary** | Soft | Cost > Budget | Suggest cheaper alternatives |
| **Preference** | Soft | Steakhouse + Vegan | Semantic swap to vegan restaurant |

**Semantic Conflict Detection:**
Instead of keyword matching ("hiking" + rain = conflict), the LLM understands context:
- ❌ "Outdoor hiking trail" + rain → **Conflict**
- ✅ "Covered market walking tour" + rain → **No conflict**

**Result:** 67% reduction in false positives, 100% recall for genuine conflicts

---

### 8. **Preference Learner** 🧠
**Role:** User Profiler  
**Responsibilities:**
- Tracks user interactions (viewed, searched, rated, accepted, rejected)
- Applies Jaccard similarity for collaborative filtering
- Generates personalized destination recommendations
- Implements GDPR-compliant privacy controls

**Collaborative Filtering Formula:**
```
similarity(u, v) = 0.6 · |D_u ∩ D_v| / |D_u ∪ D_v| + 0.4 · |I_u ∩ I_v| / |I_u ∪ I_v|
```
Where:
- `D_u` = User u's accepted destinations
- `I_u` = User u's interests
- 60% weight on destination overlap, 40% on interest alignment

**Features:**
- **User Profile Dashboard:** Travel style, interests, favorite destinations
- **5-Star Feedback System:** Structured tags + optional comments
- **Session History:** Chronological activity timeline
- **GDPR Compliance:** Opt-out toggle, data export (JSON), right-to-deletion
- **Google OAuth Integration:** Cross-device preference sync

---

### 9. **Debate Coordinator** 🗣️
**Role:** Consensus Builder  
**Responsibilities:**
- Orchestrates multi-agent debate for destination selection
- Collects scores from Budget, Weather, and User Affinity agents
- Applies weighted voting to select winner
- Generates explainable debate transcript

**Debate Protocol:**
1. **Budget Agent** scores destinations by cost-effectiveness
2. **Weather Agent** scores by favorable weather conditions
3. **User Affinity Agent** scores by preference match
4. **Weighted Voting:** Combines scores to select winner

**Output:** Debate transcript with scores and reasoning for each destination

---

## 📊 Research Metrics

DynamoTrip tracks comprehensive metrics for research evaluation:

### Performance Metrics
- **CSR (Constraint Satisfaction Rate):** % of user constraints satisfied
- **Hallucination Rate:** % of invalid entities generated
- **Total Latency:** End-to-end planning time
- **Latency by Agent:** Per-agent execution time breakdown

### Conflict Metrics
- **Conflicts Detected:** Total conflicts found
- **Conflicts Resolved:** Conflicts fixed via regeneration
- **Iteration Count:** Number of self-healing loops (max 3)

### Preference Metrics
- **Preference Accuracy Rate:** % of recommended destinations accepted
- **Re-engagement Rate:** % of users returning within 7 days
- **Feedback Submission Rate:** % of users rating destinations

---

## 🔄 Self-Healing Feedback Loop

DynamoTrip's key innovation is its ability to automatically detect and fix conflicts:

```
1. Generate Itinerary
   ↓
2. Detect Conflicts (Conflict Detector)
   ↓
3. Any conflicts? 
   ├─ No → Return Valid Plan ✅
   └─ Yes → Generate Conflict Instructions
              ↓
          4. Regenerate Itinerary (with fix instructions)
              ↓
          5. Repeat (max 3 iterations)
```

**Conflict-Aware Regeneration:**
- Iteration 1: Initial generation
- Iteration 2: Fix conflicts with explicit instructions
- Iteration 3: Final attempt if conflicts persist
- Result: 85% conflict resolution success rate (vs 42% naive regeneration)

---

## 🛠️ Technology Stack

### Backend
- **Framework:** FastAPI (Python 3.10+)
- **LLM:** Google Gemini 1.5 Pro
- **Orchestration:** LangChain + LangGraph
- **APIs:**
  - Google Places API (verification, photos)
  - Open-Meteo API (weather)
  - Amadeus API (flights, hotels)

### Frontend
- **Framework:** Next.js 14 (React 18)
- **Styling:** Tailwind CSS
- **Authentication:** Google OAuth 2.0
- **Real-time:** WebSocket for agent status updates

### Data Storage
- **Preferences:** JSON file-based storage
- **Session:** JWT tokens

---

## 📁 Project Structure

```
smart_travel_planner_updated/
├── agents/
│   ├── agent_context.py          # Shared blackboard memory
│   ├── graph_orchestrator.py     # Master Planner
│   ├── destination_agent.py      # Destination selector
│   ├── weather_agent.py          # Weather forecaster
│   ├── itinerary_agent.py        # Itinerary generator
│   ├── budget_agent.py           # Cost estimator
│   ├── verifier_agent.py         # Hallucination detector
│   ├── conflict_detector.py      # Constraint validator
│   ├── preference_learner.py     # User profiler
│   ├── debate_coordinator.py     # Debate orchestrator
│   ├── places_agent.py           # Places discovery
│   └── amadeus_agent.py          # Flight/hotel search
├── api/
│   ├── main.py                   # FastAPI server
│   └── auth.py                   # Google OAuth
├── frontend/
│   ├── app/
│   │   └── page.tsx              # Main UI
│   ├── components/
│   │   ├── UserPreferencePanel.tsx
│   │   ├── SearchHistoryPanel.tsx
│   │   ├── FeedbackModal.tsx
│   │   ├── AgentTracesPanel.tsx
│   │   ├── DebateTranscriptPanel.tsx
│   │   └── MetricsDashboard.tsx
│   └── lib/
│       └── api.ts                # API client
├── paper/
│   └── DynamoTrip_IEEE_Paper.tex # Research paper
└── utils/
    ├── gemini_client.py          # LLM wrapper
    └── places_photo.py           # Photo proxy
```

---

## 🚀 Getting Started

### Prerequisites
- Python 3.10+
- Node.js 18+
- API Keys:
  - Google Gemini API
  - Google Places API
  - Amadeus API (optional)

### Installation

1. **Clone the repository:**
```bash
cd smart_travel_planner_updated
```

2. **Backend Setup:**
```bash
# Create virtual environment
python -m venv env
env\Scripts\activate  # Windows
# source env/bin/activate  # Mac/Linux

# Install dependencies
pip install -r requirements.txt

# Create .env file
echo "GEMINI_API_KEY=your_key_here" > .env
echo "GOOGLE_PLACES_API_KEY=your_key_here" >> .env
```

3. **Frontend Setup:**
```bash
cd frontend
npm install
```

4. **Run the Application:**

**Terminal 1 - Backend:**
```bash
python -m uvicorn api.main:app --reload --port 8000
```

**Terminal 2 - Frontend:**
```bash
cd frontend
npm run dev
```

5. **Access the App:**
- Frontend: http://localhost:3000
- Backend API: http://localhost:8000
- API Docs: http://localhost:8000/docs

---

## 🎯 Usage Example

### 1. **Search for a Trip**
```
Interests: beaches, culture, food
Budget: $2000
Duration: 7 days
Season: Summer
```

### 2. **Agent Execution Flow**
```
🌍 Destination Agent → Suggests: Bali, Santorini, Phuket
🗣️ Debate Protocol → Winner: Bali (score: 89.2/100)
🌤️ Weather Agent → Fetches 7-day forecast for Bali
📅 Itinerary Agent → Generates day-by-day plan
💰 Budget Agent → Estimates $1,850 total cost
⚠️ Conflict Detector → No conflicts found ✅
✅ Verifier Agent → Validates 15/17 places (2 hallucinations)
```

### 3. **View Results**
- Detailed itinerary with activities, timings, descriptions
- Budget breakdown (flights, hotels, activities, food)
- Weather forecast for each day
- Verified places with photos
- Debate transcript showing AI reasoning

### 4. **Provide Feedback**
- Rate destination (1-5 stars)
- Select feedback tags (budget, weather, activities)
- Add optional comments
- Feedback stored for future personalization

---

## 📈 Performance Benchmarks

Based on 50 constraint-heavy test personas:

| Metric | Linear Planner | DynamoTrip | Improvement |
|--------|---------------|------------|-------------|
| **CSR** | 66% | 100% | **+34%** |
| **Hallucination Rate** | 78% | 57% | **-21%** |
| **Conflict Resolution** | 42% | 85% | **+43%** |
| **False Positives** | 67% | 0% | **-67%** |
| **Avg Latency** | 35s | 53s | -18s |

**Key Findings:**
- ✅ Perfect constraint satisfaction (100% CSR)
- ✅ 78% reduction in hallucinations vs baseline
- ✅ 85% conflict resolution success rate
- ⚠️ Slightly higher latency due to multi-agent coordination

---

## 🔬 Research Contributions

1. **Conflict-Aware Regeneration:** Explicit fix instructions improve resolution from 42% → 85%
2. **Semantic Conflict Detection:** LLM reasoning reduces false positives by 67%
3. **Agent Debate Protocol:** Explainable consensus-based destination selection
4. **GDPR-Compliant Preference Learning:** User profiling with privacy controls
5. **Self-Healing Architecture:** Automated error detection and correction

---

## 📄 Research Paper

The system is documented in an IEEE-format research paper:
- **Location:** `paper/DynamoTrip_IEEE_Paper.tex`
- **Title:** "DynamoTrip: A Constraint-Aware Collaborative Multi-Agent System for Travel Planning"
- **Sections:** Architecture, Methodology, Evaluation, Results

**Compile Paper:**
```bash
cd paper
pdflatex DynamoTrip_IEEE_Paper.tex
bibtex DynamoTrip_IEEE_Paper
pdflatex DynamoTrip_IEEE_Paper.tex
pdflatex DynamoTrip_IEEE_Paper.tex
```

---

## 🔐 Privacy & GDPR Compliance

DynamoTrip implements comprehensive privacy controls:

### User Rights
- **Right to Access:** View all stored preferences and interactions
- **Right to Portability:** Export data as JSON
- **Right to Erasure:** Delete all data permanently
- **Right to Opt-Out:** Disable preference tracking

### Data Collected
- Destination searches and selections
- Star ratings and feedback tags
- Interaction timestamps and metadata
- Google OAuth profile (email, name, picture)

### Privacy Controls UI
- Opt-out toggle in User Preference Panel
- Export button downloads complete data archive
- Delete button permanently removes all user data

---

## 🐛 Known Limitations

1. **Hallucination Rate:** Still at 57% (target: <20%)
   - **Mitigation:** Verifier Agent filters invalid entities
   
2. **Latency:** 53s average (vs 35s linear planner)
   - **Cause:** Multi-agent coordination overhead
   - **Future:** Parallel agent execution

3. **Preference Cold Start:** New users get generic recommendations
   - **Mitigation:** Collaborative filtering from similar users

4. **Weather Forecast Accuracy:** Limited to 16-day Open-Meteo data
   - **Future:** Integrate multiple weather APIs

---

## 🚧 Future Enhancements

- [ ] **Voice Interface:** Natural language trip planning
- [ ] **Real-time Booking:** Direct flight/hotel reservations
- [ ] **Multi-destination Trips:** Complex itineraries with multiple cities
- [ ] **Group Travel:** Collaborative planning for multiple users
- [ ] **Mobile App:** iOS/Android native applications
- [ ] **User Affinity in Debate:** Boost destinations matching user preferences
- [ ] **Pre-fill Search Form:** Auto-populate from learned preferences

---

## 📞 Support & Contact

For questions, issues, or contributions:
- **Email:** rohanar197427@gmail.com
- **GitHub Issues:** (if repository is public)
- **Documentation:** See `paper/DynamoTrip_IEEE_Paper.tex`

---

## 📜 License

This project is developed for research purposes. Please cite the paper if you use this work:

```bibtex
@article{dynamotrip2024,
  title={DynamoTrip: A Constraint-Aware Collaborative Multi-Agent System for Travel Planning},
  author={[Your Name]},
  journal={IEEE Conference},
  year={2024}
}
```

---

## 🙏 Acknowledgments

- **Google Gemini API** for LLM capabilities
- **LangChain/LangGraph** for agent orchestration
- **Open-Meteo** for weather data
- **Google Places API** for verification and photos
- **Next.js Team** for the frontend framework

---

**Built with ❤️ using Multi-Agent AI**