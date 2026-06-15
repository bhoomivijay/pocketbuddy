# PocketBuddy — Technical Architecture (Final)

## Changelog

| Rev | Change | Description |
|-----|--------|-------------|
| 1.0 | 1 | Added Events system (exams, assignments, projects, deadlines) |
| 1.0 | 2 | Added Savings Goals table (dedicated goal tracking) |
| 1.0 | 3 | Created Context Service (centralized context aggregation) |
| 1.0 | 4 | Structured Recommendation Engine output format |
| 1.0 | 5 | Weather marked as optional (graceful degradation) |
| 1.0 | 6 | Energy model updated (neutral, stressed instead of okay, exhausted) |
| 1.0 | 7 | Simplified recommendation storage (minimal MVP persistence) |
| 2.0 | 1 | Removed users table — Supabase Auth is identity source of truth |
| 2.0 | 2 | Added Demo Data Service for hackathon presentations |
| 2.0 | 3 | Added Recommendation Fallbacks (deterministic rules when AI fails) |
| 2.0 | 4 | Simplified timetable upload — image/screenshot primary, PDF optional |
| 2.0 | 5 | Page renaming: Plan→Schedule, Energy→Wellness |
| 2.0 | 6 | Added Cross-Domain Insights as first-class recommendation type |

---

## System Overview

PocketBuddy is a three-tier application: React SPA frontend, FastAPI backend, and Supabase (PostgreSQL + Auth). AI capabilities are powered by Amazon Bedrock (Claude Sonnet) with deterministic fallbacks.

```
┌─────────────────────────────────────────────────────────────┐
│                        CLIENT LAYER                          │
│                                                             │
│   React + TypeScript + Vite + TailwindCSS + shadcn/ui       │
│   Deployed on Vercel                                        │
└────────────────────────────┬────────────────────────────────┘
                             │ HTTPS (REST)
                             ▼
┌─────────────────────────────────────────────────────────────┐
│                       API LAYER                              │
│                                                             │
│   FastAPI + Python 3.12+ + Pydantic                         │
│   Deployed on Railway                                       │
│                                                             │
│   ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐     │
│   │   Auth   │ │ Schedule │ │ Expenses │ │ Wellness │     │
│   └──────────┘ └──────────┘ └──────────┘ └──────────┘     │
│   ┌──────────┐ ┌──────────────────┐ ┌──────────────────┐  │
│   │  Events  │ │ Recommendations  │ │   Buddy Chat     │  │
│   └──────────┘ └──────────────────┘ └──────────────────┘  │
│   ┌──────────────────┐ ┌──────────────────┐                │
│   │ Context Service  │ │   Demo Service   │                │
│   └──────────────────┘ └──────────────────┘                │
└──────────┬──────────────────────────┬───────────────────────┘
           │                          │
           ▼                          ▼
┌─────────────────────┐    ┌─────────────────────────┐
│      SUPABASE       │    │     AMAZON BEDROCK      │
│                     │    │                         │
│  PostgreSQL         │    │  Claude Sonnet Model    │
│  Auth (identity)    │    │  Timetable Extraction   │
│  Row Level Security │    │  Recommendation Engine  │
│  Storage (images)   │    │  Buddy Chat             │
└─────────────────────┘    └─────────────────────────┘
                                      │
                                      ▼ (fallback if unavailable)
                           ┌─────────────────────────┐
                           │  Deterministic Rules    │
                           │  Engine (local)         │
                           └─────────────────────────┘
```

---

## Module Architecture

### Modules

| Module           | Responsibility                                         |
|------------------|--------------------------------------------------------|
| auth             | Session management via Supabase Auth (no custom table) |
| profile          | Student metadata, preferences, onboarding state        |
| schedule         | Timetable upload (image), extraction, free slot detection |
| events           | Exams, assignments, projects, deadlines tracking       |
| expenses         | Transaction logging, budget tracking, categorization   |
| wellness         | Daily check-in, energy score calculation               |
| savings_goals    | Goal-based savings tracking and progress               |
| context          | Centralized context aggregation for AI services        |
| recommendations  | AI reasoning + fallback rules, structured output       |
| chat             | Buddy conversational interface                         |
| demo             | Demo data generation for hackathon presentations       |

### Module Interaction

```
schedule ───────┐
events ─────────┤
expenses ───────┤
wellness ───────┼──► context_service ──► recommendations ──► Today Screen
savings_goals ──┤                   └──► chat
profile ────────┤
weather (opt) ──┘

demo_service ──► populates all tables with sample data
```

**Critical Rule:** All AI-facing modules (recommendations, chat) consume context exclusively through Context Service. No module aggregates context independently.

---

## Data Architecture

### Identity Model (Change 2.0-1)

There is NO custom `users` table. Supabase Auth is the single source of truth for user identity.

- User ID comes from `auth.users.id` (Supabase managed)
- Email comes from `auth.users.email` (Supabase managed)
- All application-specific metadata lives in `profiles`
- All other tables reference Supabase Auth user ID directly

### Database Schema (Supabase PostgreSQL)

```
profiles                                        ← UPDATED (absorbs user metadata)
├── user_id (uuid, PK, references auth.users.id)
├── name
├── university
├── year_of_study
├── monthly_budget (decimal)
├── currency
├── timezone
├── onboarding_completed (boolean)
├── created_at
└── updated_at

schedules
├── id (uuid, PK)
├── user_id (FK → auth.users.id)
├── day_of_week (enum: mon-sun)
├── start_time (time)
├── end_time (time)
├── title (class name)
├── location (optional)
├── type (enum: class, lab, tutorial)
└── semester

events
├── id (uuid, PK)
├── user_id (FK → auth.users.id)
├── title
├── description (optional)
├── type (enum: exam, assignment, project, event)
├── due_date (date)
├── priority (enum: low, medium, high)
└── created_at

savings_goals
├── id (uuid, PK)
├── user_id (FK → auth.users.id)
├── goal_name
├── target_amount (decimal)
├── target_date (date)
├── current_progress (decimal, default 0)
└── created_at

expenses
├── id (uuid, PK)
├── user_id (FK → auth.users.id)
├── amount (decimal)
├── category (enum: food, transport, entertainment, academic, other)
├── description
├── date (date)
└── created_at

energy_logs
├── id (uuid, PK)
├── user_id (FK → auth.users.id)
├── date (date)
├── feeling (enum: great, good, neutral, tired, stressed)
├── sleep_hours (optional, decimal)
├── activity_level (optional, enum: high, medium, low)
├── notes (optional)
└── created_at

recommendations
├── id (uuid, PK)
├── user_id (FK → auth.users.id)
├── content (jsonb)
└── created_at

chat_messages
├── id (uuid, PK)
├── user_id (FK → auth.users.id)
├── role (enum: user, assistant)
├── content (text)
├── context_snapshot (jsonb, optional)
└── created_at
```

### Key Schema Decisions

- No `users` table — Supabase Auth handles identity
- `profiles.user_id` is the PK (one profile per auth user, no separate surrogate key)
- All FKs reference `auth.users.id` directly
- `profiles` contains `name`, `onboarding_completed`, and all preferences

### Row Level Security

All tables enforce RLS: `auth.uid() = user_id`. Supabase Auth JWT verified on every request.

---

## API Architecture

### Endpoint Design

```
AUTH (Supabase client-side, no custom endpoints needed for MVP)

GET    /api/profile
PUT    /api/profile
POST   /api/profile                 (create on first login)

POST   /api/schedule/upload         (image/screenshot → AI extraction)
GET    /api/schedule
GET    /api/schedule/free-slots
DELETE /api/schedule/:id

POST   /api/events
GET    /api/events
GET    /api/events/upcoming
PUT    /api/events/:id
DELETE /api/events/:id

POST   /api/savings-goals
GET    /api/savings-goals
PUT    /api/savings-goals/:id
DELETE /api/savings-goals/:id

POST   /api/expenses
GET    /api/expenses
GET    /api/expenses/summary
DELETE /api/expenses/:id

POST   /api/wellness/check-in
GET    /api/wellness/history
GET    /api/wellness/score

GET    /api/recommendations/today   (generates dynamically, with fallback)

POST   /api/chat/message
GET    /api/chat/history
GET    /api/chat/suggestions

POST   /api/demo/load               ← NEW (Change 2.0-2)
```

### Auth Note

Authentication is handled entirely by Supabase client SDK on the frontend. The backend receives the JWT in the Authorization header and verifies it. No custom auth endpoints needed for MVP.

### Request Flow

```
Client Request
    │
    ▼
FastAPI Router (api/)
    │
    ▼
JWT Verification Middleware (extracts user_id from Supabase token)
    │
    ▼
Pydantic Schema Validation (schemas/)
    │
    ▼
Service Layer (services/)
    │
    ├──► Database (Supabase client)
    │
    └──► Context Service (services/context_service.py)
            │
            ▼
        Aggregated User Context
            │
            ▼
        AI Service (Amazon Bedrock)
            │   │
            │   └──► ON FAILURE: Fallback Rules Engine
            │
            ▼
        Structured + Validated Output
    │
    ▼
Response (Pydantic model)
```

---

## Context Service Architecture

### Purpose

Single source of truth for all user context. Every AI interaction (recommendations, chat) calls Context Service to get a normalized context object.

### Location

`backend/app/services/context_service.py`

### Input Sources

| Source        | Data Retrieved                              |
|---------------|---------------------------------------------|
| Profile       | Name, university, year, budget, currency, timezone |
| Schedule      | Today's classes, free slots, weekly load     |
| Events        | Upcoming deadlines within 7 days             |
| Expenses      | This month's spending, remaining budget      |
| Wellness      | Latest check-in, recent trend                |
| Savings Goals | All active goals with progress               |
| Weather       | Current conditions (OPTIONAL, graceful fail) |

### Output Shape

```json
{
  "current_time": "2026-06-13T14:30:00",
  "day_of_week": "saturday",
  "free_slots": [
    {"start": "14:00", "end": "16:00"},
    {"start": "18:00", "end": "21:00"}
  ],
  "budget_status": {
    "monthly_budget": 15000,
    "spent_this_month": 8200,
    "remaining": 6800,
    "daily_safe_spend": 378
  },
  "energy_status": {
    "latest_feeling": "good",
    "sleep_hours": 7,
    "trend": "stable"
  },
  "upcoming_events": [
    {"title": "Math Exam", "type": "exam", "due_date": "2026-06-16", "priority": "high"},
    {"title": "CS Assignment", "type": "assignment", "due_date": "2026-06-14", "priority": "medium"}
  ],
  "savings_goals": [
    {"goal_name": "Goa Trip", "target_amount": 12000, "current_progress": 4500, "target_date": "2026-08-01"},
    {"goal_name": "New Laptop", "target_amount": 50000, "current_progress": 15000, "target_date": "2026-12-01"}
  ],
  "weather": {
    "condition": "sunny",
    "temperature": 32,
    "available": true
  },
  "summary": {
    "academic_load": "medium",
    "financial_health": "on_track",
    "energy_level": "good",
    "nearest_deadline": "CS Assignment (tomorrow)"
  }
}
```

### Weather Handling

```python
# Weather is NEVER required. Graceful degradation:
try:
    weather = await fetch_weather(user_timezone)
except Exception:
    weather = {"available": False}

# Recommendation generation proceeds regardless.
# Prompts include: "Weather data may or may not be available."
```

---

## AI Architecture

### Timetable Extraction Pipeline (Change 2.0-4)

**Primary supported formats: Image, Screenshot**
**PDF: Optional, not required for MVP**

```
Image/Screenshot Upload
    │
    ▼
Base64 Encoding
    │
    ▼
Claude Sonnet (multimodal)
    │
    Prompt: Extract structured schedule from this timetable image.
    │
    ▼
Structured JSON Output
    │
    ▼
Pydantic Validation
    │
    ▼
Store in schedules table
```

### Recommendation Engine Pipeline

```
GET /api/recommendations/today
    │
    ▼
Context Service → Aggregated Context
    │
    ▼
┌─────────────────────────────────┐
│  TRY: Amazon Bedrock (Claude)   │
│                                 │
│  Prompt Construction            │
│  System: Student life advisor   │
│  Context: {context output}      │
│  Instruction: Respond in JSON   │
│  Include: Cross-domain insights │
│                                 │
│  ▼                              │
│  Structured Output              │
└────────────┬────────────────────┘
             │
             │ ON FAILURE
             ▼
┌─────────────────────────────────┐
│  FALLBACK: Deterministic Rules  │  ← NEW (Change 2.0-3)
│                                 │
│  Rule engine evaluates context  │
│  Returns structured output      │
│  Same schema as AI response     │
└─────────────────────────────────┘
             │
             ▼
Pydantic Validation → Response
```

### Recommendation Output Schema

```json
{
  "summary": "You have a CS assignment due tomorrow and 2 free hours this afternoon.",
  "recommendation": "Use your 2pm-4pm free slot to finish the CS assignment. Start with the hardest section while your energy is good.",
  "money_tip": "You've spent ₹1200 on food delivery this week. Cooking today saves ₹300 and moves you closer to your Goa Trip goal.",
  "energy_tip": "Your energy has been stable. A 20-min walk after studying will help maintain focus for the evening.",
  "cross_domain_insight": "Your transport spending is high but tomorrow's classes are nearby. Walking saves money and supports your activity goals.",
  "priority": "high"
}
```

**Fields:**
- `summary` — factual snapshot of current state (always present)
- `recommendation` — primary action suggestion (always present)
- `money_tip` — financial insight tied to savings goals (can be null)
- `energy_tip` — wellness suggestion based on energy data (can be null)
- `cross_domain_insight` — insight combining 2+ context domains (can be null) ← NEW
- `priority` — enum: `high`, `medium`, `low`

### Cross-Domain Insights (Change 2.0-6)

This is a **first-class recommendation type** and a core innovation feature.

Cross-domain insights combine multiple context sources to generate non-obvious suggestions that single-domain analysis would miss.

**Defined Combinations:**

| Domain A | Domain B | Domain C (opt) | Example |
|----------|----------|----------------|---------|
| Schedule | Budget | — | "Tomorrow's classes are nearby. Walking saves transport money." |
| Budget | Savings Goal | — | "Skipping 2 food deliveries this week moves you ₹600 closer to Goa Trip." |
| Wellness | Academic Load | — | "Exam in 2 days + feeling stressed. Prioritize rest tonight." |
| Weather | Wellness | Budget | "Pleasant weather today. Walking to class supports activity goals and reduces spending." |
| Schedule | Wellness | — | "Heavy class day tomorrow. Lighter evening tonight will help." |
| Events | Schedule | — | "Assignment due Friday. Your Thursday afternoon is free — use it." |

**Prompt Instruction:**

The AI is explicitly instructed: "Generate at least one cross-domain insight that combines information from 2 or more context areas. These insights should reveal non-obvious connections between the student's schedule, finances, wellness, and goals."

**Fallback Rules also generate cross-domain insights** using predefined templates when AI is unavailable.

### Recommendation Fallback Rules Engine (Change 2.0-3)

Location: `backend/app/services/fallback_recommendation_service.py`

```python
# Deterministic rules evaluated against context:

RULES:
1. IF event.due_date within 24 hours AND event.priority == "high"
   → recommendation: "Focus on {event.title}. It's due tomorrow."
   → priority: "high"

2. IF budget_status.remaining < (monthly_budget * 0.2)
   → money_tip: "Budget is running low. Consider reducing discretionary spending."
   → priority: "medium"

3. IF energy_status.latest_feeling == "stressed"
   → energy_tip: "You reported feeling stressed. Take a break or do light activity."
   → priority: "medium"

4. IF free_slots exist AND no upcoming_events within 24h
   → recommendation: "You have free time and no deadlines. Good time for a productive activity or self-care."
   → priority: "low"

5. IF event.type == "exam" AND event.due_date within 3 days AND energy_status.latest_feeling in ["tired", "stressed"]
   → cross_domain_insight: "Exam coming up but you're feeling {feeling}. Prioritize rest to perform better."
   → priority: "high"

6. IF budget_status.spent_category("transport") > threshold AND schedule has nearby classes
   → cross_domain_insight: "Transport spending is high. Tomorrow's classes are close — consider walking."
   → priority: "medium"
```

The fallback engine produces the **same output schema** as the AI engine. The frontend cannot distinguish between AI and fallback responses.

### Recommendation Storage

For MVP, recommendations are generated dynamically. Optional lightweight persistence:

```json
// Stored in recommendations table (content column, jsonb)
{
  "summary": "...",
  "recommendation": "...",
  "money_tip": "...",
  "energy_tip": "...",
  "cross_domain_insight": "...",
  "priority": "high",
  "source": "ai" | "fallback"
}
```

No history tracking, no expiry. Regenerate fresh on every Today screen load.

### Buddy Chat Pipeline

```
User Message
    │
    ▼
Context Service → Aggregated Context
    │
    ▼
Prompt Construction
    │
    System: You are PocketBuddy. Use only the provided context.
    Context: {context_service output}
    History: {recent 10 messages}
    User: {message}
    │
    ▼
Claude Sonnet (no fallback for chat — show unavailable message)
    │
    ▼
Store + Return to client
```

---

## Demo Data Service (Change 2.0-2)

### Purpose

Generate realistic sample data for hackathon presentations and judging. Ensures the app looks populated and functional during demos.

### Location

`backend/app/services/demo_data_service.py`

### Endpoint

```
POST /api/demo/load
```

### Behavior

1. Receives authenticated user's JWT
2. Clears existing data for that user (idempotent)
3. Populates all tables with realistic sample data
4. Returns success confirmation

### Demo Data Includes

| Table | Sample Data |
|-------|-------------|
| profiles | Complete student profile (IIT Delhi, 2nd year, ₹15000/month budget) |
| schedules | 5-day class schedule (Data Structures, Linear Algebra, Physics, etc.) |
| events | 3 upcoming: Math Exam (3 days), CS Assignment (tomorrow), Project (next week) |
| savings_goals | 2 goals: Goa Trip (₹12000, 38% done), New Laptop (₹50000, 30% done) |
| expenses | 10 recent transactions across categories |
| energy_logs | 5 days of check-ins (mixed feelings, realistic pattern) |

### Safety

- Only populates the authenticated user's data
- Idempotent (can be called multiple times safely)
- Does NOT affect other users
- Should be disabled or auth-gated in production

---

## Frontend Architecture

### Navigation (Change 2.0-5)

```
Primary Navigation (Bottom Bar):

- Today        (home, recommendations)
- Schedule     (timetable, free slots, events)
- Money        (budget, expenses, savings goals)
- Wellness     (energy check-in, insights)
- Buddy        (chat interface)

Secondary (accessible from header/profile):
- Profile      (settings, account)
```

### Page Structure

```
App
├── AuthLayout (Supabase Auth UI or custom)
│   ├── LoginPage
│   └── SignupPage
├── OnboardingLayout
│   ├── ProfileSetup
│   ├── TimetableUpload (image/screenshot)
│   ├── BudgetSetup
│   └── SavingsGoalSetup
└── MainLayout (with bottom navigation)
    ├── TodayPage
    ├── SchedulePage          ← RENAMED from PlanPage
    ├── MoneyPage
    ├── WellnessPage          ← RENAMED from EnergyPage
    ├── BuddyPage
    └── ProfilePage
```

### Service Layer (frontend)

```
services/
├── api.ts                    (fetch wrapper, auth headers from Supabase session)
├── auth.service.ts           (Supabase Auth client wrapper)
├── profile.service.ts
├── schedule.service.ts
├── event.service.ts
├── expense.service.ts
├── wellness.service.ts       ← RENAMED from energy.service.ts
├── savings-goal.service.ts
├── recommendation.service.ts
├── chat.service.ts
└── demo.service.ts           ← NEW
```

### State Management

No Redux. Use:
- React Context for auth state (Supabase session) and user profile
- TanStack Query for server state, caching, and refetching
- Local component state for UI interactions

### Component Organization

```
components/
├── ui/              (shadcn/ui primitives)
├── cards/           (RecommendationCard, BudgetCard, WellnessCard, EventCard, GoalCard, CrossDomainCard)
├── charts/          (Recharts wrappers, one chart per component)
├── forms/           (ExpenseForm, CheckInForm, EventForm, GoalForm)
└── shared/          (Header, BottomNav, Loading, EmptyState)
```

### Recommendation Card (Frontend)

```typescript
interface Recommendation {
  summary: string;
  recommendation: string;
  money_tip: string | null;
  energy_tip: string | null;
  cross_domain_insight: string | null;
  priority: "high" | "medium" | "low";
}
```

### Wellness Check-In Form

Feeling options presented to student:

```typescript
type Feeling = "great" | "good" | "neutral" | "tired" | "stressed";
```

Labels:
- great → "Feeling great"
- good → "Feeling good"
- neutral → "Just okay"
- tired → "Tired"
- stressed → "Stressed"

---

## Authentication Flow

```
1. User opens app
2. Supabase client checks session (JWT in localStorage)
3. If valid → MainLayout
4. If expired → Supabase auto-refreshes token
5. If no session → AuthLayout

Login/Signup:
    Supabase Auth SDK (email/password)
    → JWT issued automatically
    → Stored by Supabase client
    → Sent as Bearer token to FastAPI backend

FastAPI Middleware:
    → Verify JWT with Supabase (using service key)
    → Extract user_id from token
    → Attach to request context
    → No custom users table lookup needed
```

---

## Backend Service Architecture

### Directory Structure

```
backend/app/
├── main.py
├── middleware/
│   └── auth.py                 (JWT verification, user_id extraction)
├── api/
│   ├── profile.py
│   ├── schedule.py
│   ├── events.py
│   ├── expenses.py
│   ├── wellness.py             ← RENAMED from energy.py
│   ├── savings_goals.py
│   ├── recommendations.py
│   ├── chat.py
│   └── demo.py                 ← NEW
├── services/
│   ├── profile_service.py
│   ├── schedule_service.py
│   ├── event_service.py
│   ├── expense_service.py
│   ├── wellness_service.py     ← RENAMED from energy_service.py
│   ├── savings_goal_service.py
│   ├── context_service.py
│   ├── recommendation_service.py
│   ├── fallback_recommendation_service.py  ← NEW
│   ├── chat_service.py
│   ├── weather_service.py
│   └── demo_data_service.py    ← NEW
├── schemas/
│   ├── profile.py
│   ├── schedule.py
│   ├── event.py
│   ├── expense.py
│   ├── wellness.py             ← RENAMED from energy.py
│   ├── savings_goal.py
│   ├── recommendation.py
│   ├── chat.py
│   └── context.py
├── models/
│   └── enums.py
├── utils/
│   ├── supabase.py
│   ├── bedrock.py
│   └── exceptions.py
└── prompts/
    ├── timetable_extraction.py
    ├── recommendation.py       (includes cross-domain instruction)
    └── buddy_chat.py
```

### Service Dependencies

```
recommendation_service.py
    ├── depends on: context_service.py
    │                   ├── profile_service.py
    │                   ├── schedule_service.py
    │                   ├── event_service.py
    │                   ├── expense_service.py
    │                   ├── wellness_service.py
    │                   ├── savings_goal_service.py
    │                   └── weather_service.py (optional)
    │
    └── falls back to: fallback_recommendation_service.py
                           └── depends on: context_service.py (same context)

chat_service.py
    └── depends on: context_service.py

demo_data_service.py
    └── writes to: all tables (profiles, schedules, events, expenses, energy_logs, savings_goals)
```

---

## Deployment Architecture

```
┌────────────┐       ┌────────────┐       ┌────────────┐
│   Vercel   │       │  Railway   │       │  Supabase  │
│            │       │            │       │            │
│  Frontend  │──────►│  Backend   │──────►│  Database  │
│  (React)   │       │  (FastAPI) │       │  (Postgres)│
│            │       │            │       │  Auth      │
│  CDN +     │       │  Auto-     │       │  Storage   │
│  Edge      │       │  scaling   │       │  RLS       │
└────────────┘       └─────┬──────┘       └────────────┘
                           │
                           ▼
                    ┌────────────┐
                    │  Amazon    │
                    │  Bedrock   │
                    │  (Claude)  │
                    └────────────┘
```

### Environment Variables

**Frontend (.env)**
```
VITE_API_URL=
VITE_SUPABASE_URL=
VITE_SUPABASE_ANON_KEY=
```

**Backend (.env)**
```
SUPABASE_URL=
SUPABASE_SERVICE_KEY=
AWS_ACCESS_KEY_ID=
AWS_SECRET_ACCESS_KEY=
AWS_REGION=
BEDROCK_MODEL_ID=
WEATHER_API_KEY= (optional, system works without it)
```

---

## Security Considerations

- Supabase RLS on all tables (`auth.uid() = user_id`)
- No custom users table reduces attack surface
- JWT verification on every backend request via middleware
- Service key never exposed to frontend
- Input validation via Pydantic on all endpoints
- Rate limiting on AI endpoints (prevent abuse)
- File upload size limits for timetable extraction (images only for MVP)
- No sensitive data in frontend state or logs
- Demo endpoint should be disabled/gated in production

---

## Performance Strategy

- TanStack Query caching for repeated data fetches
- Recommendations generated dynamically (no stale cache issues)
- Context Service result can be briefly cached (30s TTL) for same-session requests
- Fallback recommendations are instant (no network latency)
- Lazy loading for non-critical pages
- Image optimization for timetable uploads before sending to AI
- Minimal bundle size (tree-shaking, code splitting via Vite)

---

## Error Handling Strategy

**Backend:**
- Custom exception classes per module
- Global exception handler returns consistent error shape
- Weather failures silently degrade (never block recommendations)
- Bedrock failures trigger fallback rules (never show empty Today screen)
- Structured logging for debugging

**Frontend:**
- Toast notifications for user-facing errors
- Retry logic in TanStack Query for transient failures
- App always shows recommendations (AI or fallback — indistinguishable to user)
- Buddy chat shows "unavailable" message if Bedrock is down (no fallback for chat)

---

## Development Workflow

```
Local Development:
    Frontend: npm run dev (Vite, port 5173)
    Backend: uvicorn app.main:app --reload (port 8000)
    Database: Supabase project (remote, free tier)
    Demo Data: POST /api/demo/load (populate for testing)

API Contract:
    Pydantic schemas define request/response shapes
    Frontend TypeScript types mirror backend schemas (shared/types/)
```

---

## Design Decisions Log

| Decision | Rationale |
|----------|-----------|
| No users table | Supabase Auth handles identity; avoids sync issues and duplication |
| Demo data service | Hackathon reliability — judges see populated, functional app |
| Fallback recommendations | App must always work; AI availability should not block core UX |
| Image-only timetable upload (MVP) | Simpler implementation; screenshots are the common student format |
| Schedule/Wellness naming | Clearer for students and judges than Plan/Energy |
| Cross-domain insights as first-class type | Core innovation differentiator; shows AI reasoning across contexts |
| Events separate from schedules | Schedules are recurring weekly; events are one-time deadlines |
| Savings goals as dedicated table | Enables multiple concurrent goals, progress tracking, goal-aware recs |
| Context Service as single aggregator | Prevents scattered context logic, ensures consistent AI input |
| Structured recommendation output | Frontend renders predictably; includes cross-domain field |
| Weather optional | MVP must not depend on external weather API availability |
| Energy: neutral + stressed | Better maps to student mental models |
| Minimal recommendation storage | MVP generates fresh; avoids complexity of history systems |
