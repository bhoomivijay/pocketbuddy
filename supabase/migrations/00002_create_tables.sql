-- PocketBuddy: Create Tables
-- Migration: 00002_create_tables
-- Depends on: 00001_create_enums
--
-- Notes:
-- - No custom users table. Supabase Auth (auth.users) is the identity source.
-- - All tables reference auth.users(id) directly.
-- - profiles.user_id is the PK (1:1 with auth user, no surrogate key).
-- - Timestamps use timestamptz for timezone awareness.
-- - RLS policies are applied in a separate migration.


-- ============================================================================
-- 1. PROFILES
-- One profile per authenticated user. Stores all app-specific metadata.
-- ============================================================================


CREATE TABLE profiles (
  user_id     UUID PRIMARY KEY REFERENCES auth.users(id) ON DELETE CASCADE,
  name        TEXT NOT NULL,
  university  TEXT,
  year_of_study INTEGER,
  monthly_budget DECIMAL(10, 2) NOT NULL DEFAULT 0,
  currency    TEXT NOT NULL DEFAULT 'INR',
  timezone    TEXT NOT NULL DEFAULT 'Asia/Kolkata',
  onboarding_completed BOOLEAN NOT NULL DEFAULT FALSE,
  created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at  TIMESTAMPTZ NOT NULL DEFAULT NOW(),


  -- Year of study should be between 1 and 6 (covers UG + PG)
  CONSTRAINT chk_year_of_study CHECK (year_of_study IS NULL OR (year_of_study >= 1 AND year_of_study <= 6)),
  -- Budget cannot be negative
  CONSTRAINT chk_monthly_budget CHECK (monthly_budget >= 0)
);


COMMENT ON TABLE profiles IS 'Student profile metadata. PK is the Supabase Auth user ID (no separate users table).';


-- profiles.user_id is already the PK so it has an implicit unique index.
-- No additional index needed.


-- ============================================================================
-- 2. SCHEDULES
-- Recurring weekly class schedule entries extracted from timetable uploads.
-- ============================================================================


CREATE TABLE schedules (
  id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id     UUID NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
  day_of_week day_of_week NOT NULL,
  start_time  TIME NOT NULL,
  end_time    TIME NOT NULL,
  title       TEXT NOT NULL,
  location    TEXT,
  type        schedule_type NOT NULL DEFAULT 'class',
  semester    TEXT,
  created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW(),


  -- End time must be after start time
  CONSTRAINT chk_schedule_time CHECK (end_time > start_time)
);


COMMENT ON TABLE schedules IS 'Recurring weekly class schedule. Each row is one class slot on a specific day.';


-- Index: filter by user
CREATE INDEX idx_schedules_user_id ON schedules(user_id);


-- Index: filter by day (for "today''s classes" queries)
CREATE INDEX idx_schedules_day_of_week ON schedules(day_of_week);


-- Composite: user + day (most common query pattern: "what classes does this user have today?")
CREATE INDEX idx_schedules_user_day ON schedules(user_id, day_of_week);


-- ============================================================================
-- 3. EVENTS
-- One-time deadlines: exams, assignments, projects, misc events.
-- ============================================================================


CREATE TABLE events (
  id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id     UUID NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
  title       TEXT NOT NULL,
  description TEXT,
  type        event_type NOT NULL,
  due_date    DATE NOT NULL,
  priority    priority_level NOT NULL DEFAULT 'medium',
  created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW(),


  --  Event title length limit
  CONSTRAINT chk_event_title_length CHECK (char_length(title) <= 200)
);


COMMENT ON TABLE events IS 'One-time academic deadlines and events. Feeds into the recommendation engine for deadline-aware suggestions.';


-- Index: filter by user
CREATE INDEX idx_events_user_id ON events(user_id);


-- Index: sort/filter by due date (upcoming events query)
CREATE INDEX idx_events_due_date ON events(due_date);


-- Composite: user + due_date (most common: "what are this user''s upcoming deadlines?")
CREATE INDEX idx_events_user_due_date ON events(user_id, due_date);


-- ============================================================================
-- 4. SAVINGS_GOALS
-- Goal-based savings tracking. Multiple concurrent goals per user.
-- ============================================================================


CREATE TABLE savings_goals (
  id               UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id          UUID NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
  goal_name        TEXT NOT NULL,
  target_amount    DECIMAL(10, 2) NOT NULL,
  target_date      DATE NOT NULL,
  current_progress DECIMAL(10, 2) NOT NULL DEFAULT 0,
  created_at       TIMESTAMPTZ NOT NULL DEFAULT NOW(),


  -- Target amount must be positive
  CONSTRAINT chk_target_amount CHECK (target_amount > 0),
  -- Progress cannot be negative
  CONSTRAINT chk_current_progress CHECK (current_progress >= 0),
  -- Progress should not exceed target (soft limit, allow slight over)
  CONSTRAINT chk_goal_name_length CHECK (char_length(goal_name) <= 100)
);


COMMENT ON TABLE savings_goals IS 'Student savings goals (e.g., Goa Trip, New Laptop). Used by recommendation engine for goal-aware money tips.';


-- Index: filter by user
CREATE INDEX idx_savings_goals_user_id ON savings_goals(user_id);


-- ============================================================================
-- 5. EXPENSES
-- Individual expense transactions logged by the student.
-- ============================================================================


CREATE TABLE expenses (
  id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id     UUID NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
  amount      DECIMAL(10, 2) NOT NULL,
  category    expense_category NOT NULL,
  description TEXT,
  date        DATE NOT NULL DEFAULT CURRENT_DATE,
  created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW(),


  -- Amount must be positive
  CONSTRAINT chk_expense_amount CHECK (amount > 0)
);


COMMENT ON TABLE expenses IS 'Individual expense transactions. Aggregated by context service for budget status calculations.';


-- Index: filter by user
CREATE INDEX idx_expenses_user_id ON expenses(user_id);


-- Index: filter/sort by date (recent transactions)
CREATE INDEX idx_expenses_date ON expenses(date);


-- Index: filter by category (spending breakdown)
CREATE INDEX idx_expenses_category ON expenses(category);


-- Composite: user + date (most common: "this user''s expenses this month")
CREATE INDEX idx_expenses_user_date ON expenses(user_id, date);


-- ============================================================================
-- 6. ENERGY_LOGS
-- Daily wellness check-ins. One per day per user (latest wins if multiple).
-- ============================================================================


CREATE TABLE energy_logs (
  id             UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id        UUID NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
  date           DATE NOT NULL DEFAULT CURRENT_DATE,
  feeling        feeling_type NOT NULL,
  sleep_hours    DECIMAL(3, 1),
  activity_level activity_level,
  notes          TEXT,
  created_at     TIMESTAMPTZ NOT NULL DEFAULT NOW(),


  -- Sleep hours should be reasonable (0-24)
  CONSTRAINT chk_sleep_hours CHECK (sleep_hours IS NULL OR (sleep_hours >= 0 AND sleep_hours <= 24)),
  -- One check-in per user per day (can be updated via upsert)
  CONSTRAINT uq_energy_logs_user_date UNIQUE (user_id, date)
);


COMMENT ON TABLE energy_logs IS 'Daily wellness check-ins. Unique per user+date. Feeds energy status into context service.';


-- Index: filter by user
CREATE INDEX idx_energy_logs_user_id ON energy_logs(user_id);


-- Index: filter/sort by date (trend queries)
CREATE INDEX idx_energy_logs_date ON energy_logs(date);


-- Composite: user + date (covered by unique constraint, but explicit for clarity)
-- The UNIQUE constraint on (user_id, date) already creates an index, so no additional composite needed.


-- ============================================================================
-- 7. CHAT_MESSAGES
-- Buddy chat conversation history.
-- ============================================================================


CREATE TABLE chat_messages (
  id               UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id          UUID NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
  role             chat_role NOT NULL,
  content          TEXT NOT NULL,
  context_snapshot JSONB,
  created_at       TIMESTAMPTZ NOT NULL DEFAULT NOW(),


  -- Content should not be empty
  CONSTRAINT chk_chat_content CHECK (char_length(content) > 0)
);


COMMENT ON TABLE chat_messages IS 'Buddy chat history. context_snapshot stores the aggregated context at time of response generation.';


-- Index: filter by user (load conversation)
CREATE INDEX idx_chat_messages_user_id ON chat_messages(user_id);


-- Index: sort by created_at (chronological order, pagination)
CREATE INDEX idx_chat_messages_created_at ON chat_messages(created_at);


-- Composite: user + created_at (most common: "load this user''s recent messages")
CREATE INDEX idx_chat_messages_user_created ON chat_messages(user_id, created_at);


-- ============================================================================
-- HELPER: Auto-update updated_at timestamp
-- Used by profiles (and any future tables needing updated_at)
-- ============================================================================


CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
  NEW.updated_at = NOW();
  RETURN NEW;
END;
$$ LANGUAGE plpgsql;


-- Apply auto-update trigger to profiles
CREATE TRIGGER trg_profiles_updated_at
  BEFORE UPDATE ON profiles
  FOR EACH ROW
  EXECUTE FUNCTION update_updated_at_column();