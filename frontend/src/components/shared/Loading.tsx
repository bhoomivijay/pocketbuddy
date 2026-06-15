import { Loader2 } from "lucide-react";
/**
 * Loading spinner component.
 */
export default function Loading() {
  return (
    <div className="app-card flex items-center justify-center gap-2 border-2 border-text-primary py-10 shadow-[4px_4px_0_#292625]">
      <Loader2 className="h-5 w-5 animate-spin text-primary" />
      <p className="text-sm font-bold text-text-primary">Loading...</p>
    </div>
  );
}
