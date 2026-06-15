/**
 * Shared TypeScript types matching backend Pydantic schemas.
 */

// ============================================================================
// PROFILE
// ============================================================================

export interface Profile {
  user_id: string;
  name: string;
  university: string | null;
  year_of_study: number | null;
  monthly_budget: number;
  currency: string;
  timezone: string;
  onboarding_completed: boolean;
  created_at: string;
  updated_at: string;
}

// ============================================================================
// SCHEDULE
// ============================================================================

export type DayOfWeek = "mon" | "tue" | "wed" | "thu" | "fri" | "sat" | "sun";
export type ScheduleType = "class" | "lab" | "tutorial";

export interface ScheduleEntry {
  id: string;
  user_id: string;
  day_of_week: DayOfWeek;
  start_time: string;
  end_time: string;
  title: string;
  location: string | null;
  type: ScheduleType;
  semester: string | null;
  created_at: string;
}

export interface FreeSlot {
  start: string;
  end: string;
  duration_minutes: number;
}

// ============================================================================
// EVENTS
// ============================================================================

export type EventType = "exam" | "assignment" | "project" | "event";
export type PriorityLevel = "low" | "medium" | "high";

export interface Event {
  id: string;
  user_id: string;
  title: string;
  description: string | null;
  type: EventType;
  due_date: string;
  priority: PriorityLevel;
  created_at: string;
}

// ============================================================================
// EXPENSES
// ============================================================================

export type ExpenseCategory =
  | "food"
  | "transport"
  | "entertainment"
  | "academic"
  | "other";

export interface Expense {
  id: string;
  user_id: string;
  amount: number;
  category: ExpenseCategory;
  description: string | null;
  date: string;
  created_at: string;
}

export interface CategorySpending {
  category: ExpenseCategory;
  total: number;
  count: number;
  percentage: number;
}

export interface ExpenseSummary {
  monthly_budget: number;
  total_spent: number;
  remaining_budget: number;
  daily_safe_spend: number;
  spending_by_category: CategorySpending[];
  recent_transactions: Expense[];
  month: string;
  days_remaining: number;
}

// ============================================================================
// WELLNESS
// ============================================================================

export type FeelingType = "great" | "good" | "neutral" | "tired" | "stressed";
export type ActivityLevel = "high" | "medium" | "low";

export interface WellnessLog {
  id: string;
  user_id: string;
  date: string;
  feeling: FeelingType;
  sleep_hours: number | null;
  activity_level: ActivityLevel | null;
  notes: string | null;
  created_at: string;
}

export interface ScoreBreakdown {
  sleep_points: number;
  feeling_points: number;
  activity_points: number;
}

export interface WellnessScore {
  score: number;
  trend: "improving" | "stable" | "declining";
  latest_checkin: WellnessLog | null;
  score_breakdown: ScoreBreakdown | null;
}

// ============================================================================
// SAVINGS GOALS
// ============================================================================

export interface SavingsGoal {
  id: string;
  user_id: string;
  goal_name: string;
  target_amount: number;
  target_date: string;
  current_progress: number;
  created_at: string;
}

export interface SavingsGoalProgress {
  id: string;
  goal_name: string;
  target_amount: number;
  current_progress: number;
  percentage_complete: number;
  remaining_amount: number;
  target_date: string;
  days_remaining: number;
  daily_savings_needed: number | null;
}

export interface SavingsGoalsProgressResponse {
  goals: SavingsGoalProgress[];
  total_saved: number;
  total_target: number;
  overall_percentage: number;
}

// ============================================================================
// RECOMMENDATIONS
// ============================================================================

export type RecommendationPriority = "high" | "medium" | "low";

export interface Recommendation {
  summary: string;
  recommendation: string;
  money_tip: string | null;
  energy_tip: string | null;
  cross_domain_insight: string | null;
  priority: RecommendationPriority;
}

// ============================================================================
// CHAT
// ============================================================================

export type ChatRole = "user" | "assistant";

export interface ChatMessage {
  id: string;
  user_id: string;
  role: ChatRole;
  content: string;
  created_at: string;
}

export interface ChatSuggestion {
  text: string;
}
