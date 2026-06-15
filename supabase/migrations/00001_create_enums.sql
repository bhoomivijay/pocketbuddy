-- PocketBuddy: Enum Types
-- Migration: 00001_create_enums

-- Day of week for recurring schedules
CREATE TYPE day_of_week AS ENUM (
  'mon', 'tue', 'wed', 'thu', 'fri', 'sat', 'sun'
);

-- Schedule entry type
CREATE TYPE schedule_type AS ENUM (
  'class', 'lab', 'tutorial'
);

-- Event type (one-time deadlines)
CREATE TYPE event_type AS ENUM (
  'exam', 'assignment', 'project', 'event'
);

-- Priority levels
CREATE TYPE priority_level AS ENUM (
  'low', 'medium', 'high'
);

-- Expense categories
CREATE TYPE expense_category AS ENUM (
  'food', 'transport', 'entertainment', 'academic', 'other'
);

-- Wellness feeling (energy check-in)
CREATE TYPE feeling_type AS ENUM (
  'great', 'good', 'neutral', 'tired', 'stressed'
);

-- Activity level
CREATE TYPE activity_level AS ENUM (
  'high', 'medium', 'low'
);

-- Chat message role
CREATE TYPE chat_role AS ENUM (
  'user', 'assistant'
);
