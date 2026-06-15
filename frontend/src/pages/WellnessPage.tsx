/**
 * Wellness Page
 *
 * Purpose: "How am I doing?"
 *
 * Data sources:
 * - GET /api/wellness/score
 * - GET /api/wellness/history
 * - POST /api/wellness/check-in
 */

import { useState } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { Heart, Moon, Activity, TrendingUp, TrendingDown, Minus, Loader2, Check, RefreshCw, Smile, ThumbsUp, Meh, BatteryLow, Cloudy } from "lucide-react";
import { api } from "@/services/api";
import Loading from "@/components/shared/Loading";
import EmptyState from "@/components/shared/EmptyState";
import type { WellnessScore, WellnessLog, FeelingType, ActivityLevel } from "@/types";

// ============================================================================
// CONSTANTS
// ============================================================================

const FEELINGS: { value: FeelingType; label: string; icon: React.ComponentType<{ className?: string }> }[] = [
  { value: "great", label: "Great", icon: Smile },
  { value: "good", label: "Good", icon: ThumbsUp },
  { value: "neutral", label: "Okay", icon: Meh },
  { value: "tired", label: "Tired", icon: BatteryLow },
  { value: "stressed", label: "Stressed", icon: Cloudy },
];

const ACTIVITIES: { value: ActivityLevel; label: string }[] = [
  { value: "high", label: "High" },
  { value: "medium", label: "Medium" },
  { value: "low", label: "Low" },
];

function trendIcon(trend: string) {
  switch (trend) {
    case "improving": return <TrendingUp className="w-4 h-4 text-success" />;
    case "declining": return <TrendingDown className="w-4 h-4 text-red-500" />;
    default: return <Minus className="w-4 h-4 text-text-secondary" />;
  }
}

function scoreColor(score: number): string {
  if (score >= 75) return "text-success";
  if (score >= 50) return "text-primary";
  if (score >= 30) return "text-warning";
  return "text-red-500";
}

// ============================================================================
// PAGE
// ============================================================================

export default function WellnessPage() {
  const queryClient = useQueryClient();

  const [feeling, setFeeling] = useState<FeelingType | null>(null);
  const [sleepHours, setSleepHours] = useState("");
  const [activityLevel, setActivityLevel] = useState<ActivityLevel | null>(null);
  const [submitted, setSubmitted] = useState(false);

  // Fetch wellness score
  const { data: score, isLoading: scoreLoading, error: scoreError, refetch: refetchScore } = useQuery<WellnessScore>({
    queryKey: ["wellness", "score"],
    queryFn: () => api.get("/api/wellness/score"),
  });

  // Fetch history
  const { data: history } = useQuery<WellnessLog[]>({
    queryKey: ["wellness", "history"],
    queryFn: () => api.get("/api/wellness/history?limit=7"),
  });

  // Check-in mutation
  const checkInMutation = useMutation({
    mutationFn: (data: { feeling: string; sleep_hours?: number; activity_level?: string }) =>
      api.post("/api/wellness/check-in", data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["wellness"] });
      queryClient.invalidateQueries({ queryKey: ["recommendation"] });
      setSubmitted(true);
      setTimeout(() => setSubmitted(false), 3000);
    },
  });

  function handleSubmit() {
    if (!feeling) return;
    checkInMutation.mutate({
      feeling,
      sleep_hours: sleepHours ? parseFloat(sleepHours) : undefined,
      activity_level: activityLevel || undefined,
    });
  }

  if (scoreLoading) {
    return <Loading />;
  }

  if (scoreError) {
    return (
      <div className="space-y-4">
        <div className="space-y-0.5">
          <p className="section-kicker">Health</p>
          <h1 className="text-2xl font-bold tracking-tight text-text-primary">Wellness</h1>
        </div>
        <div className="rounded-card border border-red-100 bg-red-50/90 p-4 text-center space-y-2">
          <p className="text-sm text-red-700">Couldn't load wellness data</p>
          <button
            onClick={() => refetchScore()}
            className="inline-flex items-center gap-1 text-xs text-primary font-medium"
          >
            <RefreshCw className="w-3 h-3" /> Retry
          </button>
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-5">
      <div className="space-y-0.5">
        <p className="section-kicker">Health</p>
        <h1 className="text-2xl font-bold tracking-tight text-text-primary">Wellness</h1>
        <p className="text-text-secondary text-sm">How you're feeling</p>
      </div>

      {/* Section 1: Score Card */}
      {score && (
        <div className="border border-primary/20 bg-primary-light rounded-card p-6 text-center space-y-2">
          <p className="text-[10px] text-primary font-semibold uppercase tracking-wide">
            Wellness Score
          </p>
          <p className={`text-5xl font-bold ${scoreColor(score.score)}`}>
            {score.score}
          </p>
          <div className="flex items-center justify-center gap-2">
            {trendIcon(score.trend)}
            <span className="text-xs text-text-secondary capitalize">{score.trend}</span>
          </div>
          {score.score_breakdown && (
            <div className="grid grid-cols-3 gap-2 border-t border-primary/10 pt-2 mt-3">
              <div className="text-center">
                <Moon className="w-3.5 h-3.5 text-text-secondary mx-auto" />
                <p className="text-[10px] text-text-secondary mt-0.5">Sleep</p>
                <p className="text-xs font-semibold">{score.score_breakdown.sleep_points}/40</p>
              </div>
              <div className="text-center">
                <Heart className="w-3.5 h-3.5 text-text-secondary mx-auto" />
                <p className="text-[10px] text-text-secondary mt-0.5">Feeling</p>
                <p className="text-xs font-semibold">{score.score_breakdown.feeling_points}/40</p>
              </div>
              <div className="text-center">
                <Activity className="w-3.5 h-3.5 text-text-secondary mx-auto" />
                <p className="text-[10px] text-text-secondary mt-0.5">Activity</p>
                <p className="text-xs font-semibold">{score.score_breakdown.activity_points}/20</p>
              </div>
            </div>
          )}
        </div>
      )}

      {/* Section 2: Check-In Form */}
      <div className="app-card p-4 space-y-4">
        <p className="text-xs text-text-secondary font-medium uppercase tracking-wide">
          Today's Check-In
        </p>

        {/* Feeling */}
        <div>
          <p className="text-[10px] text-text-secondary font-medium mb-2">How are you feeling?</p>
          <div className="flex gap-2 flex-wrap">
            {FEELINGS.map((f) => (
              (() => {
                const Icon = f.icon;
                return (
                  <button
                    key={f.value}
                    onClick={() => setFeeling(f.value)}
                    className={`px-3 py-2 rounded-full text-xs font-medium border transition-colors ${
                      feeling === f.value
                        ? "bg-primary text-white border-primary"
                        : "bg-white text-text-secondary border-gray-200 hover:border-primary"
                    }`}
                  >
                    <span className="inline-flex items-center gap-1.5">
                      <Icon className="h-3 w-3" />
                      {f.label}
                    </span>
                  </button>
                );
              })()
            ))}
          </div>
        </div>

        {/* Sleep */}
        <div>
          <p className="text-[10px] text-text-secondary font-medium mb-1">Hours of sleep</p>
          <input
            type="number"
            value={sleepHours}
            onChange={(e) => setSleepHours(e.target.value)}
            placeholder="7"
            min="0"
            max="24"
            step="0.5"
            className="w-full px-3 py-2.5 rounded-xl bg-white border border-gray-200 text-sm focus:outline-none focus:border-primary"
          />
        </div>

        {/* Activity */}
        <div>
          <p className="text-[10px] text-text-secondary font-medium mb-2">Activity level</p>
          <div className="flex gap-2">
            {ACTIVITIES.map((a) => (
              <button
                key={a.value}
                onClick={() => setActivityLevel(a.value)}
                className={`flex-1 py-2 rounded-xl text-xs font-medium border transition-colors ${
                  activityLevel === a.value
                    ? "bg-primary text-white border-primary"
                    : "bg-white text-text-secondary border-gray-200 hover:border-primary"
                }`}
              >
                {a.label}
              </button>
            ))}
          </div>
        </div>

        {/* Submit */}
        <button
          onClick={handleSubmit}
          disabled={!feeling || checkInMutation.isPending}
          className="w-full px-4 py-3 rounded-xl bg-primary text-white text-sm font-medium
                     hover:bg-primary/90 disabled:opacity-60 disabled:cursor-not-allowed
                     transition-colors flex items-center justify-center gap-2"
        >
          {checkInMutation.isPending ? (
            <><Loader2 className="w-4 h-4 animate-spin" /> Saving...</>
          ) : submitted ? (
            <><Check className="w-4 h-4" /> Saved!</>
          ) : (
            "Save Check-In"
          )}
        </button>
      </div>

      {/* Section 3: History */}
      {history && history.length > 0 ? (
        <div className="space-y-2">
          <p className="text-xs text-text-secondary font-medium uppercase tracking-wide">
            Recent History
          </p>
          <div className="app-card divide-y divide-gray-50">
            {history.map((log) => (
              <div key={log.id} className="flex items-center gap-3 px-4 py-3">
                <span className="flex h-8 w-8 items-center justify-center rounded-full border border-primary/15 bg-primary-light">
                  {(() => {
                    const Icon = FEELINGS.find((f) => f.value === log.feeling)?.icon || Meh;
                    return <Icon className="h-4 w-4 text-primary" />;
                  })()}
                </span>
                <div className="flex-1 min-w-0">
                  <p className="text-sm text-text-primary capitalize">{log.feeling}</p>
                  <p className="text-[10px] text-text-secondary">{log.date}</p>
                </div>
                {log.sleep_hours !== null && (
                <span className="shrink-0 text-[10px] text-text-secondary">
                  {log.sleep_hours}h sleep
                </span>
                )}
              </div>
            ))}
          </div>
        </div>
      ) : (
        <EmptyState
          title="No history yet"
          description="Complete your first check-in above"
        />
      )}
    </div>
  );
}
