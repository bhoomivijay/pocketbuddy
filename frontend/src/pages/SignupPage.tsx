/**
 * Signup Page
 */

import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { Loader2, UserPlus } from "lucide-react";
import { useAuth } from "@/contexts/AuthContext";
import PlayfulBackdrop from "@/components/shared/PlayfulBackdrop";

export default function SignupPage() {
  const { signUp, user } = useAuth();
  const navigate = useNavigate();

  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  // Redirect if already logged in
  if (user) {
    navigate("/", { replace: true });
    return null;
  }

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError("");

    if (password !== confirmPassword) {
      setError("Passwords don't match");
      return;
    }

    if (password.length < 6) {
      setError("Password must be at least 6 characters");
      return;
    }

    setLoading(true);

    const { error: authError } = await signUp(email, password);

    if (authError) {
      setError(authError);
      setLoading(false);
    } else {
      navigate("/", { replace: true });
    }
  }

  return (
    <div className="relative flex min-h-screen flex-col items-center justify-center overflow-hidden px-4 py-8 sm:px-6 sm:py-10">
      <PlayfulBackdrop variant="auth" />
      <div className="relative z-10 w-full max-w-sm space-y-6 sm:max-w-md">
        {/* Header */}
        <div className="text-center space-y-2">
          <div className="mx-auto flex h-14 w-14 items-center justify-center rounded-2xl border-2 border-text-primary bg-pink shadow-[5px_5px_0_#292625]">
            <UserPlus className="h-6 w-6 text-text-primary" />
          </div>
          <h1 className="text-4xl font-black text-text-primary">PocketBuddy</h1>
          <p className="text-sm text-text-secondary">
            Create your account
          </p>
        </div>

        {/* Form */}
        <form onSubmit={handleSubmit} className="app-card space-y-4 border-2 border-text-primary p-5 shadow-[6px_6px_0_#292625]">
          <div>
            <label className="text-[10px] text-text-secondary font-medium uppercase tracking-wide">
              Email
            </label>
            <input
              type="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="student@university.edu"
              required
              className="mt-1 w-full rounded-xl border border-gray-200 bg-white px-4 py-3
                         text-sm transition-colors
                         focus:border-primary focus:outline-none focus:ring-2 focus:ring-primary/10"
            />
          </div>

          <div>
            <label className="text-[10px] text-text-secondary font-medium uppercase tracking-wide">
              Password
            </label>
            <input
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="••••••••"
              required
              minLength={6}
              className="mt-1 w-full rounded-xl border border-gray-200 bg-white px-4 py-3
                         text-sm transition-colors
                         focus:border-primary focus:outline-none focus:ring-2 focus:ring-primary/10"
            />
          </div>

          <div>
            <label className="text-[10px] text-text-secondary font-medium uppercase tracking-wide">
              Confirm Password
            </label>
            <input
              type="password"
              value={confirmPassword}
              onChange={(e) => setConfirmPassword(e.target.value)}
              placeholder="••••••••"
              required
              minLength={6}
              className="w-full mt-1 px-4 py-3 rounded-xl bg-surface border border-gray-200
                         text-sm focus:outline-none focus:border-primary"
            />
          </div>

          {error && (
            <p className="text-xs text-red-500 text-center">{error}</p>
          )}

          <button
            type="submit"
            disabled={loading}
            className="w-full px-4 py-3 rounded-xl bg-blue text-white text-sm font-black
                       hover:bg-blue/90 disabled:opacity-60 disabled:cursor-not-allowed
                       transition-colors flex items-center justify-center gap-2"
          >
            {loading ? (
              <><Loader2 className="w-4 h-4 animate-spin" /> Creating account...</>
            ) : (
              "Sign Up"
            )}
          </button>
        </form>

        {/* Link to login */}
        <p className="text-center text-sm text-text-secondary">
          Already have an account?{" "}
          <Link to="/login" className="text-primary font-medium hover:underline">
            Sign in
          </Link>
        </p>
      </div>
    </div>
  );
}
