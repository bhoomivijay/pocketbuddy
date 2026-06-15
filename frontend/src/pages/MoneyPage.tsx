/**
 * Money Page
 *
 * Purpose: "Can I afford it?"
 *
 * Data sources:
 * - GET /api/expenses/summary
 * - GET /api/savings-goals/progress
 * - GET /api/expenses (recent)
 * - POST /api/expenses (add new)
 */

import { useState } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import {
  Wallet,
  Target,
  TrendingDown,
  Plus,
  X,
  Loader2,
  RefreshCw,
  Utensils,
  Bus,
  Film,
  BookOpen,
  Package,
} from "lucide-react";
import { api } from "@/services/api";
import Loading from "@/components/shared/Loading";
import EmptyState from "@/components/shared/EmptyState";
import type {
  ExpenseSummary,
  SavingsGoalsProgressResponse,
  Expense,
  ExpenseCategory,
} from "@/types";

// ============================================================================
// CONSTANTS
// ============================================================================

const CATEGORIES: { value: ExpenseCategory; label: string; icon: React.ComponentType<{ className?: string }> }[] = [
  { value: "food", label: "Food", icon: Utensils },
  { value: "transport", label: "Transport", icon: Bus },
  { value: "entertainment", label: "Fun", icon: Film },
  { value: "academic", label: "Academic", icon: BookOpen },
  { value: "other", label: "Other", icon: Package },
];

function categoryIcon(cat: string): React.ComponentType<{ className?: string }> {
  return CATEGORIES.find((c) => c.value === cat)?.icon || Package;
}

// ============================================================================
// COMPONENTS
// ============================================================================

function BudgetCard({ data }: { data: ExpenseSummary }) {
  const spentPercent = data.monthly_budget > 0
    ? Math.min(100, (data.total_spent / data.monthly_budget) * 100)
    : 0;

  const barColor =
    spentPercent > 85 ? "bg-red-400" :
    spentPercent > 60 ? "bg-warning" :
    "bg-success";

  return (
    <div className="app-card space-y-4 p-5 sm:p-6">
      <div className="flex items-center justify-between">
        <div className="min-w-0">
          <p className="text-[10px] text-text-secondary font-medium uppercase tracking-wide">
            Remaining This Month
          </p>
          <p className="mt-1 break-words text-2xl font-bold text-text-primary min-[360px]:text-3xl">
            ₹{data.remaining_budget.toLocaleString("en-IN")}
          </p>
        </div>
        <div className="flex h-12 w-12 shrink-0 items-center justify-center rounded-full border border-primary/15 bg-primary-light">
          <Wallet className="w-6 h-6 text-primary" />
        </div>
      </div>

      {/* Progress Bar */}
      <div>
        <div className="flex justify-between text-[10px] text-text-secondary mb-1">
          <span>₹{data.total_spent.toLocaleString("en-IN")} spent</span>
          <span>₹{data.monthly_budget.toLocaleString("en-IN")} budget</span>
        </div>
        <div className="w-full h-2 bg-gray-100 rounded-full overflow-hidden">
          <div
            className={`h-full rounded-full transition-all ${barColor}`}
            style={{ width: `${spentPercent}%` }}
          />
        </div>
      </div>

      {/* Daily Safe Spend */}
      <div className="flex flex-wrap items-center gap-2 rounded-xl bg-primary-light px-3 py-2">
        <TrendingDown className="h-3.5 w-3.5 shrink-0 text-primary" />
        <p className="text-xs font-medium text-primary">
          ₹{Math.round(data.daily_safe_spend)}/day safe to spend
        </p>
        <span className="ml-auto text-[10px] text-text-secondary">
          {data.days_remaining} days left
        </span>
      </div>
    </div>
  );
}

function SavingsGoalsSection({ data }: { data: SavingsGoalsProgressResponse }) {
  if (data.goals.length === 0) {
    return (
      <div className="app-card p-4 text-center">
        <Target className="w-6 h-6 text-text-secondary mx-auto mb-2" />
        <p className="text-sm text-text-secondary">No savings goals yet</p>
      </div>
    );
  }

  return (
    <div className="space-y-3">
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-2">
          <Target className="w-4 h-4 text-text-secondary" />
          <p className="text-xs text-text-secondary font-medium uppercase tracking-wide">
            Savings Goals
          </p>
        </div>
        <span className="text-[10px] text-primary font-medium">
          {data.overall_percentage.toFixed(0)}% overall
        </span>
      </div>

      {data.goals.map((goal) => (
        <div key={goal.id} className="app-card p-4 space-y-2">
          <div className="flex items-center justify-between">
            <p className="text-sm font-medium text-text-primary">{goal.goal_name}</p>
            <span className="text-xs font-semibold text-primary">
              {goal.percentage_complete.toFixed(0)}%
            </span>
          </div>

          {/* Progress Bar */}
          <div className="w-full h-1.5 bg-gray-100 rounded-full overflow-hidden">
            <div
              className="h-full rounded-full bg-primary transition-all"
              style={{ width: `${Math.min(100, goal.percentage_complete)}%` }}
            />
          </div>

          <div className="flex justify-between text-[10px] text-text-secondary">
            <span>
              ₹{goal.current_progress.toLocaleString("en-IN")} / ₹{goal.target_amount.toLocaleString("en-IN")}
            </span>
            <span>
              {goal.days_remaining > 0
                ? `${goal.days_remaining} days left`
                : "Overdue"}
            </span>
          </div>

          {goal.daily_savings_needed !== null && (
            <p className="text-[10px] text-text-secondary">
              Save ₹{Math.round(goal.daily_savings_needed)}/day to reach this goal
            </p>
          )}
        </div>
      ))}
    </div>
  );
}

function RecentTransactions({ expenses }: { expenses: Expense[] }) {
  if (expenses.length === 0) {
    return (
      <div className="app-card p-4 text-center">
        <p className="text-sm text-text-secondary">No expenses yet</p>
      </div>
    );
  }

  return (
    <div className="space-y-2">
      <p className="text-xs text-text-secondary font-medium uppercase tracking-wide">
        Recent Transactions
      </p>

      <div className="app-card divide-y divide-gray-50">
        {expenses.slice(0, 10).map((expense) => (
          <div key={expense.id} className="flex items-center gap-3 px-4 py-3">
            <span className="flex h-8 w-8 items-center justify-center rounded-full border border-primary/15 bg-primary-light">
              {(() => {
                const Icon = categoryIcon(expense.category);
                return <Icon className="h-4 w-4 text-primary" />;
              })()}
            </span>
            <div className="flex-1 min-w-0">
              <p className="text-sm text-text-primary truncate">
                {expense.description || expense.category}
              </p>
              <p className="text-[10px] text-text-secondary">{expense.date}</p>
            </div>
            <p className="shrink-0 text-sm font-semibold text-text-primary">
              ₹{expense.amount.toLocaleString("en-IN")}
            </p>
          </div>
        ))}
      </div>
    </div>
  );
}

function QuickAddExpense({ onSuccess }: { onSuccess: () => void }) {
  const [isOpen, setIsOpen] = useState(false);
  const [amount, setAmount] = useState("");
  const [category, setCategory] = useState<ExpenseCategory>("food");
  const [description, setDescription] = useState("");

  const queryClient = useQueryClient();

  const mutation = useMutation({
    mutationFn: (data: { amount: number; category: string; description: string }) =>
      api.post("/api/expenses", data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["expenses"] });
      queryClient.invalidateQueries({ queryKey: ["recommendation"] });
      setAmount("");
      setDescription("");
      setIsOpen(false);
      onSuccess();
    },
  });

  if (!isOpen) {
    return (
      <button
        onClick={() => setIsOpen(true)}
        className="w-full flex items-center justify-center gap-2 px-4 py-3 rounded-xl
                   bg-primary text-white text-sm font-medium hover:bg-primary/90 transition-colors"
      >
        <Plus className="w-4 h-4" />
        Add Expense
      </button>
    );
  }

  return (
    <div className="app-card p-4 space-y-3">
      <div className="flex items-center justify-between">
        <p className="text-xs text-text-secondary font-medium uppercase tracking-wide">
          Add Expense
        </p>
        <button
          onClick={() => setIsOpen(false)}
          className="p-1 rounded-lg hover:bg-gray-100"
          aria-label="Close"
        >
          <X className="w-4 h-4 text-text-secondary" />
        </button>
      </div>

      {/* Amount */}
      <div>
        <label className="text-[10px] text-text-secondary font-medium">Amount (₹)</label>
        <input
          type="number"
          value={amount}
          onChange={(e) => setAmount(e.target.value)}
          placeholder="250"
          min="1"
          className="w-full mt-1 px-3 py-2.5 rounded-xl bg-white border border-gray-200
                     text-sm focus:outline-none focus:border-primary"
        />
      </div>

      {/* Category */}
      <div>
        <label className="text-[10px] text-text-secondary font-medium">Category</label>
        <div className="flex gap-2 mt-1 flex-wrap">
          {CATEGORIES.map((cat) => (
            (() => {
              const Icon = cat.icon;
              return (
            <button
              key={cat.value}
              onClick={() => setCategory(cat.value)}
              className={`px-3 py-1.5 rounded-full text-xs font-medium border transition-colors ${
                category === cat.value
                  ? "bg-primary text-white border-primary"
                  : "bg-white text-text-secondary border-gray-200 hover:border-primary"
              }`}
            >
              <span className="inline-flex items-center gap-1.5">
                <Icon className="h-3 w-3" />
                {cat.label}
              </span>
            </button>
              );
            })()
          ))}
        </div>
      </div>

      {/* Description */}
      <div>
        <label className="text-[10px] text-text-secondary font-medium">Description</label>
        <input
          type="text"
          value={description}
          onChange={(e) => setDescription(e.target.value)}
          placeholder="Swiggy — Pizza"
          maxLength={300}
          className="w-full mt-1 px-3 py-2.5 rounded-xl bg-white border border-gray-200
                     text-sm focus:outline-none focus:border-primary"
        />
      </div>

      {/* Submit */}
      <button
        onClick={() => {
          const parsedAmount = parseFloat(amount);
          if (!parsedAmount || parsedAmount <= 0) return;
          mutation.mutate({ amount: parsedAmount, category, description });
        }}
        disabled={mutation.isPending || !amount || parseFloat(amount) <= 0}
        className="w-full px-4 py-3 rounded-xl bg-primary text-white text-sm font-medium
                   hover:bg-primary/90 disabled:opacity-60 disabled:cursor-not-allowed
                   transition-colors flex items-center justify-center gap-2"
      >
        {mutation.isPending ? (
          <>
            <Loader2 className="w-4 h-4 animate-spin" />
            Saving...
          </>
        ) : (
          "Save Expense"
        )}
      </button>

      {mutation.isError && (
        <p className="text-xs text-red-500 text-center">
          Failed to save. Try again.
        </p>
      )}
    </div>
  );
}

// ============================================================================
// PAGE
// ============================================================================

export default function MoneyPage() {
  const queryClient = useQueryClient();

  // Fetch expense summary
  const {
    data: summary,
    isLoading: summaryLoading,
    error: summaryError,
    refetch: refetchSummary,
  } = useQuery<ExpenseSummary>({
    queryKey: ["expenses", "summary"],
    queryFn: () => api.get("/api/expenses/summary"),
  });

  // Fetch savings goals progress
  const { data: goalsProgress } = useQuery<SavingsGoalsProgressResponse>({
    queryKey: ["savings-goals", "progress"],
    queryFn: () => api.get("/api/savings-goals/progress"),
  });

  // Fetch recent expenses
  const { data: recentExpenses } = useQuery<Expense[]>({
    queryKey: ["expenses", "recent"],
    queryFn: () => api.get("/api/expenses?limit=10"),
  });

  // Loading skeleton
  if (summaryLoading) {
    return <Loading />;
  }

  if (summaryError) {
    return (
      <div className="space-y-4">
        <div className="space-y-0.5">
          <p className="section-kicker">Finance</p>
          <h1 className="text-2xl font-bold tracking-tight text-text-primary">Money</h1>
        </div>
        <div className="rounded-card border border-red-100 bg-red-50/90 p-4 text-center space-y-2">
          <p className="text-sm text-red-700">Couldn't load budget data</p>
          <button
            onClick={() => refetchSummary()}
            className="inline-flex items-center gap-1 text-xs text-primary font-medium"
          >
            <RefreshCw className="w-3 h-3" /> Retry
          </button>
        </div>
      </div>
    );
  }

  if (!summary) {
    return (
      <div className="space-y-4">
        <div className="space-y-0.5">
          <p className="section-kicker">Finance</p>
          <h1 className="text-2xl font-bold tracking-tight text-text-primary">Money</h1>
        </div>
        <EmptyState
          title="No budget data"
          description="Set up your profile or load demo data to get started"
        />
      </div>
    );
  }

  return (
    <div className="space-y-5">
      <div className="space-y-0.5">
        <p className="section-kicker">Finance</p>
        <h1 className="text-2xl font-bold tracking-tight text-text-primary">Money</h1>
        <p className="text-text-secondary text-sm">Budget and savings</p>
      </div>

      {/* Section 1: Monthly Budget Card */}
      {summary && <BudgetCard data={summary} />}

      {/* Quick Add Expense */}
      <QuickAddExpense
        onSuccess={() => {
          queryClient.invalidateQueries({ queryKey: ["expenses"] });
        }}
      />

      {/* Section 2: Savings Goals */}
      {goalsProgress ? (
        <SavingsGoalsSection data={goalsProgress} />
      ) : (
        <div className="app-card p-4 text-center">
          <Target className="w-6 h-6 text-text-secondary mx-auto mb-2" />
          <p className="text-sm text-text-secondary">No savings goals yet</p>
        </div>
      )}

      {/* Section 3: Recent Transactions */}
      <RecentTransactions expenses={recentExpenses || []} />
    </div>
  );
}
