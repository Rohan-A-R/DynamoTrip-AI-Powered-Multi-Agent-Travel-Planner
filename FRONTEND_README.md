# 🚀 DynamoTrip: Next.js + FastAPI Setup

## Quick Start

### 1️⃣ Install Dependencies

```bash
# Backend (Python)
pip install fastapi uvicorn websockets

# Frontend (Node.js)
cd frontend
npm install
```

### 2️⃣ Set Environment Variables

Create `.env` in the root folder:
```
GOOGLE_API_KEY=your_gemini_api_key_here
GOOGLE_PLACES_API_KEY=your_places_api_key_here
```

### 3️⃣ Run the Application

**Terminal 1 - FastAPI Backend:**
```bash
python -m uvicorn api.main:app --reload --port 8000
```

**Terminal 2 - Next.js Frontend:**
```bash
cd frontend
npm run dev
```

### 4️⃣ Open in Browser

- **Frontend:** http://localhost:3000
- **API Docs:** http://localhost:8000/docs

---

## 📁 Project Structure

```
smart_travel_planner_updated/
├── api/
│   └── main.py              # FastAPI backend
├── frontend/
│   ├── app/
│   │   └── page.tsx         # Main page
│   ├── components/
│   │   ├── AgentFlow.tsx    # React Flow visualization
│   │   ├── AgentNode.tsx    # Custom agent node
│   │   ├── PreferenceForm.tsx
│   │   ├── MetricsDashboard.tsx
│   │   └── ConflictPanel.tsx
│   └── lib/
│       └── api.ts           # API client
└── agents/                   # Python agents (unchanged)
```

---

## 🎯 Features

✅ **Agent Flow Visualization** - React Flow with animated edges
✅ **Real-time Status** - WebSocket updates
✅ **Tabbed Results** - Destination, Weather, Itinerary, Budget
✅ **Research Metrics** - CSR, Hallucination Rate, Iterations
✅ **Conflict Detection** - Visual severity indicators
✅ **Modern UI** - Tailwind CSS, dark theme, gradients
