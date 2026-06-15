import { useLocation, useNavigate } from "react-router-dom";
import {
  Home,
  Calendar,
  Wallet,
  Heart,
  MessageCircle,
  User,
} from "lucide-react";

interface NavItem {
  path: string;
  label: string;
  icon: React.ComponentType<{ className?: string }>;
}

const navItems: NavItem[] = [
  { path: "/", label: "Today", icon: Home },
  { path: "/schedule", label: "Schedule", icon: Calendar },
  { path: "/money", label: "Money", icon: Wallet },
  { path: "/wellness", label: "Wellness", icon: Heart },
  { path: "/buddy", label: "Buddy", icon: MessageCircle },
  { path: "/profile", label: "Profile", icon: User },
];

export default function BottomNav() {
  const location = useLocation();
  const navigate = useNavigate();

  return (
    <nav className="fixed bottom-0 left-1/2 z-50 w-full max-w-md -translate-x-1/2 px-3 pb-[calc(env(safe-area-inset-bottom)+10px)] sm:max-w-2xl lg:max-w-5xl">
      <div className="flex items-center justify-between rounded-2xl border-2 border-text-primary bg-white p-1.5 shadow-[4px_4px_0_#292625]">
        {navItems.map((item) => {
          const isActive = location.pathname === item.path;
          const Icon = item.icon;

          return (
            <button
              key={item.path}
              onClick={() => navigate(item.path)}
              className={`flex min-w-0 flex-1 flex-col items-center justify-center rounded-xl px-0.5 py-1.5 transition-all sm:py-2 ${
                isActive
                  ? "bg-yellow text-text-primary shadow-[2px_2px_0_#292625]"
                  : "text-text-secondary hover:bg-gray-50 hover:text-text-primary"
              }`}
              aria-label={item.label}
              aria-current={isActive ? "page" : undefined}
            >
              <Icon className="h-[18px] w-[18px]" />
              <span className="mt-1 max-w-full truncate text-[9px] font-semibold leading-none sm:text-[10px]">
                {item.label}
              </span>
            </button>
          );
        })}
      </div>
    </nav>
  );
}
