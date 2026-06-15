/**
 * Today Page — The primary experience.
 *
 * Purpose: "What should I do right now?"
 * This is the default landing page. All roads lead back to Today.
 *
 * Fetches:
 * - GET /api/recommendations/today
 * - GET /api/expenses/summary
 * - GET /api/wellness/score
 * - GET /api/events/upcoming
 */

import { useQuery } from "@tanstack/react-query";
import {
  Wallet,
  Heart,
  Calendar,
  Target,
  Sparkles,
  AlertTriangle,
} from "lucide-react";
import { api } from "@/services/api";
import type {
  Recommendation,
  ExpenseSummary,
  WellnessScore,
  Event,
} from "@/types";

// ============================================================================
// HELPERS
// ============================================================================

function getGreeting(): string {
  const hour = new Date().getHours();
  if (hour < 12) return "Good morning";
  if (hour < 17) return "Good afternoon";
  return "Good evening";
}

function formatDate(): string {
  return new Date().toLocaleDateString("en-IN", {
    weekday: "long",
    day: "numeric",
    month: "long",
  });
}

function priorityColor(priority: string): string {
  switch (priority) {
    case "high":
      return "bg-red-50 text-red-600 border-red-200";
    case "medium":
      return "bg-yellow-50 text-yellow-700 border-yellow-200";
    case "low":
      return "bg-green-50 text-green-600 border-green-200";
    default:
      return "bg-gray-50 text-gray-600 border-gray-200";
  }
}

function daysUntil(dateStr: string): string {
  const due = new Date(dateStr);
  const today = new Date();
  today.setHours(0, 0, 0, 0);
  due.setHours(0, 0, 0, 0);
  const diff = Math.ceil((due.getTime() - today.getTime()) / (1000 * 60 * 60 * 24));
  if (diff === 0) return "Today";
  if (diff === 1) return "Tomorrow";
  return `In ${diff} days`;
}

// ============================================================================
// COMPONENTS
// ============================================================================

function LoadingSkeleton() {
  return (
    <div className="space-y-4 animate-pulse">
      <div className="h-3 w-28 rounded bg-primary-light" />
      <div className="h-8 w-44 rounded-lg bg-primary-light" />
      <div className="h-44 rounded-card bg-primary-light" />
      <div className="grid grid-cols-1 gap-3 min-[360px]:grid-cols-2 lg:grid-cols-4">
        <div className="h-24 rounded-card bg-primary-light" />
        <div className="h-24 rounded-card bg-primary-light" />
        <div className="h-24 rounded-card bg-primary-light" />
        <div className="h-24 rounded-card bg-primary-light" />
      </div>
    </div>
  );
}

function ErrorCard({ message }: { message: string }) {
  return (
    <div className="flex items-center gap-3 rounded-card border border-red-100 bg-red-50/90 p-4">
      <AlertTriangle className="w-5 h-5 text-red-500 flex-shrink-0" />
      <p className="text-sm text-red-700">{message}</p>
    </div>
  );
}

function RecommendationHero({ data }: { data: Recommendation }) {
  return (
    <div className="relative overflow-hidden space-y-3 rounded-card border-2 border-text-primary bg-yellow p-6 shadow-[5px_5px_0_#292625]">
      <span className="absolute -right-8 -top-8 h-24 w-24 rounded-full bg-pink/80" aria-hidden="true" />
      <span className="absolute -bottom-10 right-12 h-20 w-20 rounded-full bg-blue/20" aria-hidden="true" />
      <div className="relative space-y-3">
      {/* Priority Badge */}
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-2">
          <Sparkles className="w-4 h-4 text-text-primary" />
          <span className="text-[11px] font-black text-text-primary">Today's Recommendation</span>
        </div>
        <span
          className={`text-[10px] font-semibold px-2 py-0.5 rounded-full border ${priorityColor(data.priority)}`}
        >
          {data.priority.toUpperCase()}
        </span>
      </div>

      {/* Summary */}
      <p className="text-xs text-text-secondary">{data.summary}</p>

      {/* Main Recommendation */}
      <p className="text-sm font-medium leading-relaxed text-text-primary">
        {data.recommendation}
      </p>
      </div>
    </div>
  );
}

function TipCard({
  label,
  content,
  icon: Icon,
  bgColor,
}: {
  label: string;
  content: string;
  icon: React.ComponentType<{ className?: string }>;
  bgColor: string;
}) {
  return (
    <div className={`${bgColor} space-y-2 rounded-card border-2 border-text-primary p-4 shadow-[3px_3px_0_#292625]`}>
      <div className="flex items-center gap-2">
        <Icon className="h-3.5 w-3.5 text-text-secondary" />
        <span className="text-[10px] font-semibold text-text-secondary uppercase tracking-wide">
          {label}
        </span>
      </div>
      <p className="text-sm leading-relaxed text-text-primary">{content}</p>
    </div>
  );
}

function SummaryCard({
  label,
  value,
  subtitle,
  icon: Icon,
}: {
  label: string;
  value: string;
  subtitle?: string;
  icon: React.ComponentType<{ className?: string }>;
}) {
  return (
    <div className="app-card p-4">
      <div className="mb-3 flex items-center justify-between">
        <p className="text-[10px] text-text-secondary font-medium uppercase tracking-wide">
          {label}
        </p>
        <span className="flex h-7 w-7 items-center justify-center rounded-lg border-2 border-text-primary bg-primary-light">
          <Icon className="h-3.5 w-3.5 text-text-primary" />
        </span>
      </div>
      <p className="text-lg font-bold text-text-primary">{value}</p>
      {subtitle && (
        <p className="mt-0.5 text-[11px] text-text-secondary">{subtitle}</p>
      )}
    </div>
  );
}

// ============================================================================
// PAGE
// ============================================================================

export default function TodayPage() {
  // Fetch recommendation
  const {
    data: recommendation,
    isLoading: recLoading,
    error: recError,
  } = useQuery<Recommendation>({
    queryKey: ["recommendation", "today"],
    queryFn: () => api.get("/api/recommendations/today"),
  });

  // Fetch expense summary
  const { data: expenseSummary } = useQuery<ExpenseSummary>({
    queryKey: ["expenses", "summary"],
    queryFn: () => api.get("/api/expenses/summary"),
  });

  // Fetch wellness score
  const { data: wellnessScore } = useQuery<WellnessScore>({
    queryKey: ["wellness", "score"],
    queryFn: () => api.get("/api/wellness/score"),
  });

  // Fetch upcoming events
  const { data: upcomingEvents } = useQuery<Event[]>({
    queryKey: ["events", "upcoming"],
    queryFn: () => api.get("/api/events/upcoming"),
  });

  // Loading state
  if (recLoading) {
    return <LoadingSkeleton />;
  }

  return (
    <div className="space-y-5">
      {/* Greeting + Date */}
      <div className="space-y-0.5">
        <p className="section-kicker">{formatDate()}</p>
        <h1 className="text-2xl font-bold tracking-tight text-text-primary">{getGreeting()}</h1>
        <p className="text-sm text-text-secondary">
          Let&apos;s keep your day balanced and productive.
        </p>
      </div>

      {/* Recommendation Hero Card */}
      {recError ? (
        <ErrorCard message="Couldn't load recommendations. Pull to refresh." />
      ) : recommendation ? (
        <RecommendationHero data={recommendation} />
      ) : null}

      {/* Tip Sections */}
      <div className="grid gap-3 lg:grid-cols-3">
        {recommendation?.money_tip && (
          <TipCard
            label="Money Tip"
            content={recommendation.money_tip}
            icon={Wallet}
            bgColor="bg-[#FFFDF9]"
          />
        )}

        {recommendation?.energy_tip && (
          <TipCard
            label="Wellness Tip"
            content={recommendation.energy_tip}
            icon={Heart}
            bgColor="bg-[#FFF2F8]"
          />
        )}

        {recommendation?.cross_domain_insight && (
          <TipCard
            label="Insight"
            content={recommendation.cross_domain_insight}
            icon={Sparkles}
            bgColor="bg-[#EEF8FF]"
          />
        )}
      </div>

      {/* Summary Cards Grid */}
      <div className="grid grid-cols-1 gap-3 min-[360px]:grid-cols-2 lg:grid-cols-4">
        {/* Budget Remaining */}
        <SummaryCard
          label="Budget Left"
          value={
            expenseSummary
              ? `₹${expenseSummary.remaining_budget.toLocaleString("en-IN")}`
              : "—"
          }
          subtitle={
            expenseSummary
              ? `₹${Math.round(expenseSummary.daily_safe_spend)}/day safe`
              : undefined
          }
          icon={Wallet}
        />

        {/* Wellness Score */}
        <SummaryCard
          label="Wellness"
          value={wellnessScore ? `${wellnessScore.score}/100` : "—"}
          subtitle={
            wellnessScore
              ? `Trend: ${wellnessScore.trend}`
              : undefined
          }
          icon={Heart}
        />

        {/* Upcoming Deadlines */}
        <SummaryCard
          label="Next Deadline"
          value={
            upcomingEvents && upcomingEvents.length > 0
              ? daysUntil(upcomingEvents[0].due_date)
              : "None"
          }
          subtitle={
            upcomingEvents && upcomingEvents.length > 0
              ? upcomingEvents[0].title
              : "No deadlines this week"
          }
          icon={Calendar}
        />

        {/* Savings / Events Count */}
        <SummaryCard
          label="This Week"
          value={
            upcomingEvents
              ? `${upcomingEvents.length} event${upcomingEvents.length !== 1 ? "s" : ""}`
              : "—"
          }
          subtitle="Deadlines ahead"
          icon={Target}
        />
      </div>
    </div>
  );
}
