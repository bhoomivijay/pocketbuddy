-- ============================================================================
-- PocketBuddy — Combined Migration (run once in Supabase SQL Editor)
-- Order: enums → tables → RLS policies
-- ============================================================================

-- ----------------------------------------------------------------------------
-- ENUMS
-- ----------------------------------------------------------------------------
CREATE TYPE day_of_week AS ENUM ('mon', 'tue', 'wed', 'thu', 'fri', 'sat', 'sun');
CREATE TYPE schedule_type AS ENUM ('class', 'lab', 'tutorial');
CREATE TYPE event_type AS ENUM ('exam', 'assignment', 'project', 'event');
CREATE TYPE priority_level AS ENUM ('low', 'medium', 'high');
CREATE TYPE expense_category AS ENUM ('food', 'transport', 'entertainment', 'academic', 'other');
CREATE TYPE feeling_type AS ENUM ('great', 'good', 'neutral', 'tired', 'stressed');
CREATE TYPE activity_level AS ENUM ('high', 'medium', 'low');
CREATE TYPE chat_role AS ENUM ('user', 'assistant');

-- ----------------------------------------------------------------------------
-- TABLES
-- ----------------------------------------------------------------------------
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
  CONSTRAINT chk_year_of_study CHECK (year_of_study IS NULL OR (year_of_study >= 1 AND year_of_study <= 6)),
  CONSTRAINT chk_monthly_budget CHECK (monthly_budget >= 0)
);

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
  CONSTRAINT chk_schedule_time CHECK (end_time > start_time)
);
CREATE INDEX idx_schedules_user_id ON schedules(user_id);
CREATE INDEX idx_schedules_day_of_week ON schedules(day_of_week);
CREATE INDEX idx_schedules_user_day ON schedules(user_id, day_of_week);

CREATE TABLE events (
  id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id     UUID NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
  title       TEXT NOT NULL,
  description TEXT,
  type        event_type NOT NULL,
  due_date    DATE NOT NULL,
  priority    priority_level NOT NULL DEFAULT 'medium',
  created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  CONSTRAINT chk_event_title_length CHECK (char_length(title) <= 200)
);
CREATE INDEX idx_events_user_id ON events(user_id);
CREATE INDEX idx_events_due_date ON events(due_date);
CREATE INDEX idx_events_user_due_date ON events(user_id, due_date);

CREATE TABLE savings_goals (
  id               UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id          UUID NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
  goal_name        TEXT NOT NULL,
  target_amount    DECIMAL(10, 2) NOT NULL,
  target_date      DATE NOT NULL,
  current_progress DECIMAL(10, 2) NOT NULL DEFAULT 0,
  created_at       TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  CONSTRAINT chk_target_amount CHECK (target_amount > 0),
  CONSTRAINT chk_current_progress CHECK (current_progress >= 0),
  CONSTRAINT chk_goal_name_length CHECK (char_length(goal_name) <= 100)
);
CREATE INDEX idx_savings_goals_user_id ON savings_goals(user_id);

CREATE TABLE expenses (
  id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id     UUID NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
  amount      DECIMAL(10, 2) NOT NULL,
  category    expense_category NOT NULL,
  description TEXT,
  date        DATE NOT NULL DEFAULT CURRENT_DATE,
  created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  CONSTRAINT chk_expense_amount CHECK (amount > 0)
);
CREATE INDEX idx_expenses_user_id ON expenses(user_id);
CREATE INDEX idx_expenses_date ON expenses(date);
CREATE INDEX idx_expenses_category ON expenses(category);
CREATE INDEX idx_expenses_user_date ON expenses(user_id, date);

CREATE TABLE energy_logs (
  id             UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id        UUID NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
  date           DATE NOT NULL DEFAULT CURRENT_DATE,
  feeling        feeling_type NOT NULL,
  sleep_hours    DECIMAL(3, 1),
  activity_level activity_level,
  notes          TEXT,
  created_at     TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  CONSTRAINT chk_sleep_hours CHECK (sleep_hours IS NULL OR (sleep_hours >= 0 AND sleep_hours <= 24)),
  CONSTRAINT uq_energy_logs_user_date UNIQUE (user_id, date)
);
CREATE INDEX idx_energy_logs_user_id ON energy_logs(user_id);
CREATE INDEX idx_energy_logs_date ON energy_logs(date);

CREATE TABLE chat_messages (
  id               UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id          UUID NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
  role             chat_role NOT NULL,
  content          TEXT NOT NULL,
  context_snapshot JSONB,
  created_at       TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  CONSTRAINT chk_chat_content CHECK (char_length(content) > 0)
);
CREATE INDEX idx_chat_messages_user_id ON chat_messages(user_id);
CREATE INDEX idx_chat_messages_created_at ON chat_messages(created_at);
CREATE INDEX idx_chat_messages_user_created ON chat_messages(user_id, created_at);

-- updated_at trigger
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
  NEW.updated_at = NOW();
  RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_profiles_updated_at
  BEFORE UPDATE ON profiles
  FOR EACH ROW
  EXECUTE FUNCTION update_updated_at_column();

-- ----------------------------------------------------------------------------
-- ROW LEVEL SECURITY
-- ----------------------------------------------------------------------------
ALTER TABLE profiles ENABLE ROW LEVEL SECURITY;
CREATE POLICY select_profiles ON profiles FOR SELECT TO authenticated USING (auth.uid() = user_id);
CREATE POLICY insert_profiles ON profiles FOR INSERT TO authenticated WITH CHECK (auth.uid() = user_id);
CREATE POLICY update_profiles ON profiles FOR UPDATE TO authenticated USING (auth.uid() = user_id) WITH CHECK (auth.uid() = user_id);
CREATE POLICY delete_profiles ON profiles FOR DELETE TO authenticated USING (auth.uid() = user_id);

ALTER TABLE schedules ENABLE ROW LEVEL SECURITY;
CREATE POLICY select_schedules ON schedules FOR SELECT TO authenticated USING (auth.uid() = user_id);
CREATE POLICY insert_schedules ON schedules FOR INSERT TO authenticated WITH CHECK (auth.uid() = user_id);
CREATE POLICY update_schedules ON schedules FOR UPDATE TO authenticated USING (auth.uid() = user_id) WITH CHECK (auth.uid() = user_id);
CREATE POLICY delete_schedules ON schedules FOR DELETE TO authenticated USING (auth.uid() = user_id);

ALTER TABLE events ENABLE ROW LEVEL SECURITY;
CREATE POLICY select_events ON events FOR SELECT TO authenticated USING (auth.uid() = user_id);
CREATE POLICY insert_events ON events FOR INSERT TO authenticated WITH CHECK (auth.uid() = user_id);
CREATE POLICY update_events ON events FOR UPDATE TO authenticated USING (auth.uid() = user_id) WITH CHECK (auth.uid() = user_id);
CREATE POLICY delete_events ON events FOR DELETE TO authenticated USING (auth.uid() = user_id);

ALTER TABLE savings_goals ENABLE ROW LEVEL SECURITY;
CREATE POLICY select_savings_goals ON savings_goals FOR SELECT TO authenticated USING (auth.uid() = user_id);
CREATE POLICY insert_savings_goals ON savings_goals FOR INSERT TO authenticated WITH CHECK (auth.uid() = user_id);
CREATE POLICY update_savings_goals ON savings_goals FOR UPDATE TO authenticated USING (auth.uid() = user_id) WITH CHECK (auth.uid() = user_id);
CREATE POLICY delete_savings_goals ON savings_goals FOR DELETE TO authenticated USING (auth.uid() = user_id);

ALTER TABLE expenses ENABLE ROW LEVEL SECURITY;
CREATE POLICY select_expenses ON expenses FOR SELECT TO authenticated USING (auth.uid() = user_id);
CREATE POLICY insert_expenses ON expenses FOR INSERT TO authenticated WITH CHECK (auth.uid() = user_id);
CREATE POLICY update_expenses ON expenses FOR UPDATE TO authenticated USING (auth.uid() = user_id) WITH CHECK (auth.uid() = user_id);
CREATE POLICY delete_expenses ON expenses FOR DELETE TO authenticated USING (auth.uid() = user_id);

ALTER TABLE energy_logs ENABLE ROW LEVEL SECURITY;
CREATE POLICY select_energy_logs ON energy_logs FOR SELECT TO authenticated USING (auth.uid() = user_id);
CREATE POLICY insert_energy_logs ON energy_logs FOR INSERT TO authenticated WITH CHECK (auth.uid() = user_id);
CREATE POLICY update_energy_logs ON energy_logs FOR UPDATE TO authenticated USING (auth.uid() = user_id) WITH CHECK (auth.uid() = user_id);
CREATE POLICY delete_energy_logs ON energy_logs FOR DELETE TO authenticated USING (auth.uid() = user_id);

ALTER TABLE chat_messages ENABLE ROW LEVEL SECURITY;
CREATE POLICY select_chat_messages ON chat_messages FOR SELECT TO authenticated USING (auth.uid() = user_id);
CREATE POLICY insert_chat_messages ON chat_messages FOR INSERT TO authenticated WITH CHECK (auth.uid() = user_id);
CREATE POLICY update_chat_messages ON chat_messages FOR UPDATE TO authenticated USING (auth.uid() = user_id) WITH CHECK (auth.uid() = user_id);
CREATE POLICY delete_chat_messages ON chat_messages FOR DELETE TO authenticated USING (auth.uid() = user_id);
