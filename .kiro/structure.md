# Project Structure

PocketBuddy is a hackathon project.

Keep architecture simple.

Repository:

frontend/
backend/
shared/

Frontend:

- React
- TypeScript
- Vite
- TailwindCSS
- shadcn/ui

Backend:

- FastAPI
- Python

Database:

- Supabase

Modules:

auth
profile
schedule
expenses
energy
recommendations
chat

Folder Structure:

frontend/src

components/
pages/
layouts/
hooks/
services/
types/

backend/app

api/
services/
schemas/
models/
utils/
prompts/

shared/

types/

Guidelines:

- Business logic stays in backend
- Frontend remains presentation-focused
- AI interactions go through recommendation services
- Modular architecture
- Avoid over-engineering