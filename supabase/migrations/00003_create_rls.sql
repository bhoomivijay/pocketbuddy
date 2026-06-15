-- PocketBuddy: Row Level Security Policies
-- Migration: 00003_create_rls
-- Depends on: 00002_create_tables
--
-- Security Model:
-- - Every authenticated user can only access their own rows.
-- - All policies use auth.uid() = user_id as the condition.
-- - No anonymous access, no admin bypass, no service-role policies.
-- - Supabase Auth JWT provides the uid via auth.uid().

-- ============================================================================
-- PROFILES
-- ============================================================================

ALTER TABLE profiles ENABLE ROW LEVEL SECURITY;

CREATE POLICY select_profiles ON profiles
  FOR SELECT
  TO authenticated
  USING (auth.uid() = user_id);

CREATE POLICY insert_profiles ON profiles
  FOR INSERT
  TO authenticated
  WITH CHECK (auth.uid() = user_id);

CREATE POLICY update_profiles ON profiles
  FOR UPDATE
  TO authenticated
  USING (auth.uid() = user_id)
  WITH CHECK (auth.uid() = user_id);

CREATE POLICY delete_profiles ON profiles
  FOR DELETE
  TO authenticated
  USING (auth.uid() = user_id);

-- ============================================================================
-- SCHEDULES
-- ============================================================================

ALTER TABLE schedules ENABLE ROW LEVEL SECURITY;

CREATE POLICY select_schedules ON schedules
  FOR SELECT
  TO authenticated
  USING (auth.uid() = user_id);

CREATE POLICY insert_schedules ON schedules
  FOR INSERT
  TO authenticated
  WITH CHECK (auth.uid() = user_id);

CREATE POLICY update_schedules ON schedules
  FOR UPDATE
  TO authenticated
  USING (auth.uid() = user_id)
  WITH CHECK (auth.uid() = user_id);

CREATE POLICY delete_schedules ON schedules
  FOR DELETE
  TO authenticated
  USING (auth.uid() = user_id);

-- ============================================================================
-- EVENTS
-- ============================================================================

ALTER TABLE events ENABLE ROW LEVEL SECURITY;

CREATE POLICY select_events ON events
  FOR SELECT
  TO authenticated
  USING (auth.uid() = user_id);

CREATE POLICY insert_events ON events
  FOR INSERT
  TO authenticated
  WITH CHECK (auth.uid() = user_id);

CREATE POLICY update_events ON events
  FOR UPDATE
  TO authenticated
  USING (auth.uid() = user_id)
  WITH CHECK (auth.uid() = user_id);

CREATE POLICY delete_events ON events
  FOR DELETE
  TO authenticated
  USING (auth.uid() = user_id);

-- ============================================================================
-- SAVINGS_GOALS
-- ============================================================================

ALTER TABLE savings_goals ENABLE ROW LEVEL SECURITY;

CREATE POLICY select_savings_goals ON savings_goals
  FOR SELECT
  TO authenticated
  USING (auth.uid() = user_id);

CREATE POLICY insert_savings_goals ON savings_goals
  FOR INSERT
  TO authenticated
  WITH CHECK (auth.uid() = user_id);

CREATE POLICY update_savings_goals ON savings_goals
  FOR UPDATE
  TO authenticated
  USING (auth.uid() = user_id)
  WITH CHECK (auth.uid() = user_id);

CREATE POLICY delete_savings_goals ON savings_goals
  FOR DELETE
  TO authenticated
  USING (auth.uid() = user_id);

-- ============================================================================
-- EXPENSES
-- ============================================================================

ALTER TABLE expenses ENABLE ROW LEVEL SECURITY;

CREATE POLICY select_expenses ON expenses
  FOR SELECT
  TO authenticated
  USING (auth.uid() = user_id);

CREATE POLICY insert_expenses ON expenses
  FOR INSERT
  TO authenticated
  WITH CHECK (auth.uid() = user_id);

CREATE POLICY update_expenses ON expenses
  FOR UPDATE
  TO authenticated
  USING (auth.uid() = user_id)
  WITH CHECK (auth.uid() = user_id);

CREATE POLICY delete_expenses ON expenses
  FOR DELETE
  TO authenticated
  USING (auth.uid() = user_id);

-- ============================================================================
-- ENERGY_LOGS (wellness check-ins)
-- ============================================================================

ALTER TABLE energy_logs ENABLE ROW LEVEL SECURITY;

CREATE POLICY select_energy_logs ON energy_logs
  FOR SELECT
  TO authenticated
  USING (auth.uid() = user_id);

CREATE POLICY insert_energy_logs ON energy_logs
  FOR INSERT
  TO authenticated
  WITH CHECK (auth.uid() = user_id);

CREATE POLICY update_energy_logs ON energy_logs
  FOR UPDATE
  TO authenticated
  USING (auth.uid() = user_id)
  WITH CHECK (auth.uid() = user_id);

CREATE POLICY delete_energy_logs ON energy_logs
  FOR DELETE
  TO authenticated
  USING (auth.uid() = user_id);

-- ============================================================================
-- CHAT_MESSAGES
-- ============================================================================

ALTER TABLE chat_messages ENABLE ROW LEVEL SECURITY;

CREATE POLICY select_chat_messages ON chat_messages
  FOR SELECT
  TO authenticated
  USING (auth.uid() = user_id);

CREATE POLICY insert_chat_messages ON chat_messages
  FOR INSERT
  TO authenticated
  WITH CHECK (auth.uid() = user_id);

CREATE POLICY update_chat_messages ON chat_messages
  FOR UPDATE
  TO authenticated
  USING (auth.uid() = user_id)
  WITH CHECK (auth.uid() = user_id);

CREATE POLICY delete_chat_messages ON chat_messages
  FOR DELETE
  TO authenticated
  USING (auth.uid() = user_id);
