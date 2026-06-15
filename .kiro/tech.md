# Technology Standards

Frontend

- React
- TypeScript
- Vite
- TailwindCSS
- shadcn/ui
- Recharts
- Lucide Icons

Backend

- FastAPI
- Python 3.12+
- Pydantic

Database

- Supabase PostgreSQL

Authentication

- Supabase Auth

AI

- Amazon Bedrock

Primary Model

Claude Sonnet

AI Responsibilities

1. Timetable Extraction

Input:
- image
- screenshot
- pdf

Output:
- structured class schedule

2. Recommendation Engine

Input:
- schedule
- expenses
- energy
- goals
- weather

Output:
- recommendation
- insight
- action items

3. Buddy Chat

Uses user context only.

Deployment

Frontend:
- Vercel

Backend:
- Railway

Database:
- Supabase

Standards

- strict TypeScript
- typed APIs
- reusable components
- service-layer architecture
- clean code

Avoid:

- Redux
- microservices
- unnecessary abstractions