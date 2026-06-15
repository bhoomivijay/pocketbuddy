/**
 * Profile Page
 *
 * Purpose: Settings, account info, demo data loading.
 *
 * Features:
 * - Display user profile
 * - Load Demo Data button (POST /api/demo/load)
 * - After success: invalidate all queries, show toast, navigate to Today
 */

import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { useQuery, useQueryClient, useMutation } from "@tanstack/react-query";
import {
  User,
  GraduationCap,
  Wallet,
  Globe,
  Check,
  Loader2,
  Database,
  LogOut,
} from "lucide-react";
import { api } from "@/services/api";
import { useAuth } from "@/contexts/AuthContext";
import type { Profile } from "@/types";

// ============================================================================
// TYPES
// ============================================================================

interface DemoLoadResponse {
  message: string;
  summary: Record<string, number>;
}

// ============================================================================
// COMPONENTS
// ============================================================================

function Toast({ message, visible }: { message: string; visible: boolean }) {
  if (!visible) return null;

  return (
    <div className="fixed left-4 right-4 top-4 z-50 animate-in fade-in slide-in-from-top-2 duration-300 sm:left-1/2 sm:right-auto sm:-translate-x-1/2">
      <div className="flex items-center justify-center gap-2 rounded-xl bg-text-primary px-4 py-3 text-white shadow-lg">
        <Check className="w-4 h-4 text-success" />
        <span className="text-sm font-medium">{message}</span>
      </div>
    </div>
  );
}

function ProfileField({
  icon: Icon,
  label,
  value,
}: {
  icon: React.ComponentType<{ className?: string }>;
  label: string;
  value: string | null | undefined;
}) {
  return (
    <div className="flex items-center gap-3 py-2">
      <Icon className="w-4 h-4 text-text-secondary flex-shrink-0" />
      <div className="flex-1 min-w-0">
        <p className="text-[10px] text-text-secondary uppercase tracking-wide font-medium">
          {label}
        </p>
        <p className="text-sm text-text-primary truncate">
          {value || "Not set"}
        </p>
      </div>
    </div>
  );
}

// ============================================================================
// PAGE
// ============================================================================

export default function ProfilePage() {
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const { signOut, user: authUser } = useAuth();
  const [toastVisible, setToastVisible] = useState(false);
  const [toastMessage, setToastMessage] = useState("");

  // Fetch profile
  const { data: profile, isLoading: profileLoading } = useQuery<Profile>({
    queryKey: ["profile"],
    queryFn: () => api.get("/api/profile"),
    retry: false,
  });

  // Demo data mutation
  const demoMutation = useMutation<DemoLoadResponse>({
    mutationFn: () => api.post("/api/demo/load"),
    onSuccess: (data) => {
      // Invalidate ALL cached queries so pages refetch fresh data
      queryClient.invalidateQueries();

      // Show success toast
      showToast(data.message || "Demo data loaded successfully");

      // Navigate to Today after a brief moment
      setTimeout(() => {
        navigate("/");
      }, 1200);
    },
    onError: (error) => {
      showToast(`Failed: ${error instanceof Error ? error.message : "Unknown error"}`);
    },
  });

  function showToast(message: string) {
    setToastMessage(message);
    setToastVisible(true);
    setTimeout(() => setToastVisible(false), 3000);
  }

  return (
    <div className="space-y-5">
      {/* Toast */}
      <Toast message={toastMessage} visible={toastVisible} />
      <div className="space-y-0.5">
        <p className="section-kicker">Account</p>
        <h1 className="text-2xl font-bold tracking-tight text-text-primary">Profile</h1>
      </div>

      {/* Profile Card */}
      <div className="app-card p-6">
        <div className="flex items-center gap-4 mb-4">
          <div className="w-14 h-14 rounded-full bg-primary-light flex items-center justify-center flex-shrink-0">
            <User className="w-7 h-7 text-primary" />
          </div>
          <div className="min-w-0">
            {profileLoading ? (
              <div className="space-y-2">
                <div className="h-5 bg-gray-100 rounded w-32 animate-pulse" />
                <div className="h-3 bg-gray-100 rounded w-24 animate-pulse" />
              </div>
            ) : profile ? (
              <>
                <p className="font-semibold text-text-primary text-lg truncate">
                  {profile.name}
                </p>
                <p className="text-sm text-text-secondary truncate">
                  {profile.university || "University not set"}
                </p>
              </>
            ) : (
              <>
                <p className="font-semibold text-text-primary">No profile yet</p>
                <p className="text-sm text-text-secondary">Load demo data to get started</p>
              </>
            )}
          </div>
        </div>

        {/* Profile Details */}
        {profile && (
          <div className="border-t border-gray-100 pt-3 space-y-1">
            <ProfileField
              icon={GraduationCap}
              label="Year of Study"
              value={profile.year_of_study ? `Year ${profile.year_of_study}` : null}
            />
            <ProfileField
              icon={Wallet}
              label="Monthly Budget"
              value={
                profile.monthly_budget
                  ? `${profile.currency} ${profile.monthly_budget.toLocaleString("en-IN")}`
                  : null
              }
            />
            <ProfileField
              icon={Globe}
              label="Timezone"
              value={profile.timezone}
            />
          </div>
        )}
      </div>

      {/* Demo Data Section */}
      <div className="app-card p-6 space-y-3">
        <div className="flex items-center gap-2">
          <Database className="w-4 h-4 text-text-secondary" />
          <p className="text-xs text-text-secondary font-medium uppercase tracking-wide">
            Demo Mode
          </p>
        </div>

        <p className="text-sm text-text-secondary">
          Load realistic sample data for testing. This will populate your account
          with a schedule, expenses, wellness logs, events, and savings goals.
        </p>

        <button
          onClick={() => demoMutation.mutate()}
          disabled={demoMutation.isPending}
          className="w-full px-4 py-3 rounded-xl bg-primary text-white text-sm font-medium
                     hover:bg-primary/90 disabled:opacity-60 disabled:cursor-not-allowed
                     transition-colors flex items-center justify-center gap-2"
        >
          {demoMutation.isPending ? (
            <>
              <Loader2 className="w-4 h-4 animate-spin" />
              Loading demo data...
            </>
          ) : (
            <>
              <Database className="w-4 h-4" />
              Load Demo Data
            </>
          )}
        </button>

        {/* Summary after successful load */}
        {demoMutation.isSuccess && demoMutation.data && (
          <div className="bg-green-50 rounded-xl p-3 space-y-1">
            <p className="text-xs font-medium text-green-700">Data loaded:</p>
            <div className="flex flex-wrap gap-x-4 gap-y-1">
              {Object.entries(demoMutation.data.summary).map(([key, count]) => (
                <span key={key} className="text-[10px] text-green-600">
                  {key}: {count}
                </span>
              ))}
            </div>
          </div>
        )}
      </div>

      {/* App Info */}
      <div className="text-center py-4">
        <p className="text-[10px] text-text-secondary">
          PocketBuddy v1.0 — Hackathon Build
        </p>
      </div>

      {/* Logout */}
      <button
        onClick={async () => {
          await signOut();
          queryClient.clear();
          navigate("/login", { replace: true });
        }}
        className="w-full flex items-center justify-center gap-2 px-4 py-3 rounded-xl
                   border border-red-200 text-red-600 text-sm font-medium
                   hover:bg-red-50 transition-colors"
      >
        <LogOut className="w-4 h-4" />
        Sign Out
      </button>

      {authUser && (
        <p className="text-[10px] text-text-secondary text-center truncate">
          {authUser.email}
        </p>
      )}
    </div>
  );
}
