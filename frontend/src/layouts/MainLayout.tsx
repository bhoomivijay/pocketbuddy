import { Outlet } from "react-router-dom";
import BottomNav from "@/components/shared/BottomNav";
import PlayfulBackdrop from "@/components/shared/PlayfulBackdrop";

/**
 * Main application layout with bottom navigation.
 * Mobile-first: content area scrolls, nav stays fixed at bottom.
 */
export default function MainLayout() {
  return (
    <div className="min-h-screen">
      <div className="relative mx-auto flex min-h-screen w-full max-w-md flex-col overflow-hidden bg-[#FFFDF9]/92 sm:my-4 sm:min-h-[calc(100vh-2rem)] sm:max-w-2xl sm:rounded-[18px] sm:border-2 sm:border-text-primary sm:shadow-[8px_8px_0_#292625] lg:max-w-5xl">
        <PlayfulBackdrop variant="app" />
        {/* Scrollable content area */}
        <main className="relative z-10 flex-1 overflow-y-auto pb-safe px-4 pt-5 sm:px-6 sm:pt-6 lg:px-8">
          <Outlet />
        </main>

        {/* Fixed bottom navigation */}
        <BottomNav />
      </div>
    </div>
  );
}
