/**
 * Schedule Page
 *
 * Purpose: "When am I free?"
 *
 * Data sources:
 * - GET /api/schedule
 * - GET /api/schedule/free-slots
 * - GET /api/events/upcoming
 * - POST /api/events       (add event)
 * - POST /api/schedule     (add class)
 */

import { useState } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import {
  BookOpen,
  FlaskConical,
  PenTool,
  AlertCircle,
  RefreshCw,
  Plus,
  X,
  Loader2,
  CalendarPlus,
  Upload,
} from "lucide-react";
import { api } from "@/services/api";
import Loading from "@/components/shared/Loading";
import EmptyState from "@/components/shared/EmptyState";
import type {
  ScheduleEntry,
  FreeSlot,
  Event,
  DayOfWeek,
  ScheduleType,
  EventType,
  PriorityLevel,
} from "@/types";

// ============================================================================
// HELPERS
// ============================================================================

const DAY_ORDER: DayOfWeek[] = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"];
const DAY_LABELS: Record<DayOfWeek, string> = {
  mon: "Monday", tue: "Tuesday", wed: "Wednesday", thu: "Thursday",
  fri: "Friday", sat: "Saturday", sun: "Sunday",
};

function getTodayEnum(): DayOfWeek {
  return DAY_ORDER[new Date().getDay() === 0 ? 6 : new Date().getDay() - 1];
}

function typeIcon(type: string) {
  switch (type) {
    case "lab": return <FlaskConical className="w-3 h-3" />;
    case "tutorial": return <PenTool className="w-3 h-3" />;
    default: return <BookOpen className="w-3 h-3" />;
  }
}

function priorityStyle(p: string): string {
  switch (p) {
    case "high": return "bg-red-50 text-red-600 border-red-200";
    case "medium": return "bg-yellow-50 text-yellow-700 border-yellow-200";
    default: return "bg-green-50 text-green-600 border-green-200";
  }
}

function daysLabel(dateStr: string): string {
  const due = new Date(dateStr);
  const today = new Date();
  today.setHours(0, 0, 0, 0); due.setHours(0, 0, 0, 0);
  const diff = Math.ceil((due.getTime() - today.getTime()) / 86400000);
  if (diff === 0) return "Today";
  if (diff === 1) return "Tomorrow";
  return `In ${diff} days`;
}

// ============================================================================
// ADD EVENT FORM
// ============================================================================

const EVENT_TYPES: { value: EventType; label: string }[] = [
  { value: "exam", label: "Exam" },
  { value: "assignment", label: "Assignment" },
  { value: "project", label: "Project" },
  { value: "event", label: "Event" },
];

const PRIORITIES: { value: PriorityLevel; label: string }[] = [
  { value: "low", label: "Low" },
  { value: "medium", label: "Medium" },
  { value: "high", label: "High" },
];

function AddEventForm() {
  const queryClient = useQueryClient();
  const [isOpen, setIsOpen] = useState(false);
  const [title, setTitle] = useState("");
  const [type, setType] = useState<EventType>("assignment");
  const [dueDate, setDueDate] = useState("");
  const [priority, setPriority] = useState<PriorityLevel>("medium");

  const mutation = useMutation({
    mutationFn: (data: { title: string; type: string; due_date: string; priority: string }) =>
      api.post("/api/events", data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["events"] });
      queryClient.invalidateQueries({ queryKey: ["recommendation"] });
      setTitle("");
      setDueDate("");
      setIsOpen(false);
    },
  });

  if (!isOpen) {
    return (
      <button
        onClick={() => setIsOpen(true)}
        className="w-full flex items-center justify-center gap-2 px-4 py-3 rounded-xl
                   bg-primary text-white text-sm font-medium hover:bg-primary/90 transition-colors"
      >
        <CalendarPlus className="w-4 h-4" />
        Add Deadline / Event
      </button>
    );
  }

  return (
    <div className="app-card p-4 space-y-3">
      <div className="flex items-center justify-between">
        <p className="text-xs text-text-secondary font-medium uppercase tracking-wide">Add Event</p>
        <button onClick={() => setIsOpen(false)} className="p-1 rounded-lg hover:bg-gray-100" aria-label="Close">
          <X className="w-4 h-4 text-text-secondary" />
        </button>
      </div>

      <div>
        <label className="text-[10px] text-text-secondary font-medium">Title</label>
        <input
          type="text"
          value={title}
          onChange={(e) => setTitle(e.target.value)}
          placeholder="Math Mid-Sem Exam"
          maxLength={200}
          className="w-full mt-1 px-3 py-2.5 rounded-xl bg-white border border-gray-200 text-sm focus:outline-none focus:border-primary"
        />
      </div>

      <div>
        <label className="text-[10px] text-text-secondary font-medium">Type</label>
        <div className="flex gap-2 mt-1 flex-wrap">
          {EVENT_TYPES.map((t) => (
            <button
              key={t.value}
              onClick={() => setType(t.value)}
              className={`px-3 py-1.5 rounded-full text-xs font-medium border transition-colors ${
                type === t.value
                  ? "bg-primary text-white border-primary"
                  : "bg-white text-text-secondary border-gray-200 hover:border-primary"
              }`}
            >
              {t.label}
            </button>
          ))}
        </div>
      </div>

      <div>
        <label className="text-[10px] text-text-secondary font-medium">Due Date</label>
        <input
          type="date"
          value={dueDate}
          onChange={(e) => setDueDate(e.target.value)}
          className="w-full mt-1 px-3 py-2.5 rounded-xl bg-white border border-gray-200 text-sm focus:outline-none focus:border-primary"
        />
      </div>

      <div>
        <label className="text-[10px] text-text-secondary font-medium">Priority</label>
        <div className="flex gap-2 mt-1">
          {PRIORITIES.map((p) => (
            <button
              key={p.value}
              onClick={() => setPriority(p.value)}
              className={`flex-1 py-2 rounded-xl text-xs font-medium border transition-colors ${
                priority === p.value
                  ? "bg-primary text-white border-primary"
                  : "bg-white text-text-secondary border-gray-200 hover:border-primary"
              }`}
            >
              {p.label}
            </button>
          ))}
        </div>
      </div>

      <button
        onClick={() => {
          if (!title.trim() || !dueDate) return;
          mutation.mutate({ title: title.trim(), type, due_date: dueDate, priority });
        }}
        disabled={mutation.isPending || !title.trim() || !dueDate}
        className="w-full px-4 py-3 rounded-xl bg-primary text-white text-sm font-medium
                   hover:bg-primary/90 disabled:opacity-60 disabled:cursor-not-allowed
                   transition-colors flex items-center justify-center gap-2"
      >
        {mutation.isPending ? (<><Loader2 className="w-4 h-4 animate-spin" /> Saving...</>) : "Save Event"}
      </button>

      {mutation.isError && <p className="text-xs text-red-500 text-center">Failed to save. Try again.</p>}
    </div>
  );
}

// ============================================================================
// UPLOAD TIMETABLE (AI extraction via Gemini)
// ============================================================================

function UploadTimetable() {
  const queryClient = useQueryClient();
  const [error, setError] = useState<string | null>(null);
  const [count, setCount] = useState<number | null>(null);

  const mutation = useMutation<ScheduleEntry[], Error, File>({
    mutationFn: (file: File) => {
      const form = new FormData();
      form.append("file", file);
      return api.upload<ScheduleEntry[]>("/api/schedule/upload", form);
    },
    onSuccess: (data) => {
      queryClient.invalidateQueries({ queryKey: ["schedule"] });
      queryClient.invalidateQueries({ queryKey: ["recommendation"] });
      setError(null);
      setCount(data.length);
    },
    onError: (e) => {
      setCount(null);
      setError(e instanceof Error ? e.message : "Upload failed");
    },
  });

  return (
    <div className="app-card p-4 space-y-2">
      <div className="flex items-center gap-2">
        <Upload className="w-3.5 h-3.5 text-text-secondary" />
        <p className="text-xs text-text-secondary font-medium uppercase tracking-wide">
          Upload Timetable
        </p>
      </div>
      <p className="text-[11px] text-text-secondary">
        Upload a screenshot of your timetable and AI will extract your classes.
      </p>

      <label
        className={`w-full flex items-center justify-center gap-2 px-4 py-3 rounded-xl text-sm font-medium cursor-pointer transition-colors ${
          mutation.isPending
            ? "bg-gray-100 text-text-secondary cursor-not-allowed"
            : "border border-primary text-primary hover:bg-primary-light"
        }`}
      >
        {mutation.isPending ? (
          <><Loader2 className="w-4 h-4 animate-spin" /> Reading timetable...</>
        ) : (
          <><Upload className="w-4 h-4" /> Choose Image</>
        )}
        <input
          type="file"
          accept="image/png,image/jpeg,image/webp"
          className="hidden"
          disabled={mutation.isPending}
          onChange={(e) => {
            const f = e.target.files?.[0];
            if (f) mutation.mutate(f);
            e.target.value = ""; // allow re-uploading same file
          }}
        />
      </label>

      {count !== null && (
        <p className="text-[11px] text-success text-center">
          Added {count} class{count !== 1 ? "es" : ""} from your timetable.
        </p>
      )}
      {error && (
        <p className="text-[11px] text-red-500 text-center">{error}</p>
      )}
    </div>
  );
}

// ============================================================================
// ADD CLASS FORM
// ============================================================================

const SCHEDULE_TYPES: { value: ScheduleType; label: string }[] = [
  { value: "class", label: "Class" },
  { value: "lab", label: "Lab" },
  { value: "tutorial", label: "Tutorial" },
];

function AddClassForm() {
  const queryClient = useQueryClient();
  const [isOpen, setIsOpen] = useState(false);
  const [title, setTitle] = useState("");
  const [day, setDay] = useState<DayOfWeek>("mon");
  const [startTime, setStartTime] = useState("");
  const [endTime, setEndTime] = useState("");
  const [location, setLocation] = useState("");
  const [type, setType] = useState<ScheduleType>("class");

  const mutation = useMutation({
    mutationFn: (data: Record<string, string>) => api.post("/api/schedule", data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["schedule"] });
      queryClient.invalidateQueries({ queryKey: ["recommendation"] });
      setTitle("");
      setStartTime("");
      setEndTime("");
      setLocation("");
      setIsOpen(false);
    },
  });

  if (!isOpen) {
    return (
      <button
        onClick={() => setIsOpen(true)}
        className="w-full flex items-center justify-center gap-2 px-4 py-3 rounded-xl
                   border border-primary text-primary text-sm font-medium hover:bg-primary-light transition-colors"
      >
        <Plus className="w-4 h-4" />
        Add Class
      </button>
    );
  }

  return (
    <div className="app-card p-4 space-y-3">
      <div className="flex items-center justify-between">
        <p className="text-xs text-text-secondary font-medium uppercase tracking-wide">Add Class</p>
        <button onClick={() => setIsOpen(false)} className="p-1 rounded-lg hover:bg-gray-100" aria-label="Close">
          <X className="w-4 h-4 text-text-secondary" />
        </button>
      </div>

      <div>
        <label className="text-[10px] text-text-secondary font-medium">Class Name</label>
        <input
          type="text"
          value={title}
          onChange={(e) => setTitle(e.target.value)}
          placeholder="Data Structures"
          maxLength={200}
          className="w-full mt-1 px-3 py-2.5 rounded-xl bg-white border border-gray-200 text-sm focus:outline-none focus:border-primary"
        />
      </div>

      <div>
        <label className="text-[10px] text-text-secondary font-medium">Day</label>
        <div className="flex gap-1 mt-1 flex-wrap">
          {DAY_ORDER.map((d) => (
            <button
              key={d}
              onClick={() => setDay(d)}
              className={`px-2.5 py-1.5 rounded-full text-[10px] font-medium border transition-colors uppercase ${
                day === d
                  ? "bg-primary text-white border-primary"
                  : "bg-white text-text-secondary border-gray-200 hover:border-primary"
              }`}
            >
              {d}
            </button>
          ))}
        </div>
      </div>

      <div className="grid grid-cols-1 gap-2 min-[360px]:grid-cols-2">
        <div className="flex-1">
          <label className="text-[10px] text-text-secondary font-medium">Start</label>
          <input
            type="time"
            value={startTime}
            onChange={(e) => setStartTime(e.target.value)}
            className="w-full mt-1 px-3 py-2.5 rounded-xl bg-white border border-gray-200 text-sm focus:outline-none focus:border-primary"
          />
        </div>
        <div className="flex-1">
          <label className="text-[10px] text-text-secondary font-medium">End</label>
          <input
            type="time"
            value={endTime}
            onChange={(e) => setEndTime(e.target.value)}
            className="w-full mt-1 px-3 py-2.5 rounded-xl bg-white border border-gray-200 text-sm focus:outline-none focus:border-primary"
          />
        </div>
      </div>

      <div>
        <label className="text-[10px] text-text-secondary font-medium">Location (optional)</label>
        <input
          type="text"
          value={location}
          onChange={(e) => setLocation(e.target.value)}
          placeholder="LHC 101"
          className="w-full mt-1 px-3 py-2.5 rounded-xl bg-white border border-gray-200 text-sm focus:outline-none focus:border-primary"
        />
      </div>

      <div>
        <label className="text-[10px] text-text-secondary font-medium">Type</label>
        <div className="flex gap-2 mt-1">
          {SCHEDULE_TYPES.map((t) => (
            <button
              key={t.value}
              onClick={() => setType(t.value)}
              className={`flex-1 py-2 rounded-xl text-xs font-medium border transition-colors ${
                type === t.value
                  ? "bg-primary text-white border-primary"
                  : "bg-white text-text-secondary border-gray-200 hover:border-primary"
              }`}
            >
              {t.label}
            </button>
          ))}
        </div>
      </div>

      <button
        onClick={() => {
          if (!title.trim() || !startTime || !endTime) return;
          if (endTime <= startTime) return;
          mutation.mutate({
            title: title.trim(),
            day_of_week: day,
            start_time: startTime,
            end_time: endTime,
            location: location.trim() || "",
            type,
          });
        }}
        disabled={mutation.isPending || !title.trim() || !startTime || !endTime}
        className="w-full px-4 py-3 rounded-xl bg-primary text-white text-sm font-medium
                   hover:bg-primary/90 disabled:opacity-60 disabled:cursor-not-allowed
                   transition-colors flex items-center justify-center gap-2"
      >
        {mutation.isPending ? (<><Loader2 className="w-4 h-4 animate-spin" /> Saving...</>) : "Save Class"}
      </button>

      {endTime !== "" && startTime !== "" && endTime <= startTime && (
        <p className="text-xs text-red-500 text-center">End time must be after start time.</p>
      )}
      {mutation.isError && <p className="text-xs text-red-500 text-center">Failed to save. Try again.</p>}
    </div>
  );
}

// ============================================================================
// PAGE
// ============================================================================

export default function SchedulePage() {
  const today = getTodayEnum();

  const { data: schedule, isLoading: schedLoading, error: schedError, refetch } = useQuery<ScheduleEntry[]>({
    queryKey: ["schedule"],
    queryFn: () => api.get("/api/schedule"),
  });

  const { data: freeSlots } = useQuery<FreeSlot[]>({
    queryKey: ["schedule", "free-slots"],
    queryFn: () => api.get("/api/schedule/free-slots"),
  });

  const { data: upcoming } = useQuery<Event[]>({
    queryKey: ["events", "upcoming"],
    queryFn: () => api.get("/api/events/upcoming"),
  });

  const todayClasses = (schedule || [])
    .filter((s) => s.day_of_week === today)
    .sort((a, b) => a.start_time.localeCompare(b.start_time));

  const weeklyGrouped = DAY_ORDER.reduce<Record<DayOfWeek, ScheduleEntry[]>>((acc, day) => {
    acc[day] = (schedule || []).filter((s) => s.day_of_week === day).sort((a, b) => a.start_time.localeCompare(b.start_time));
    return acc;
  }, {} as Record<DayOfWeek, ScheduleEntry[]>);

  if (schedLoading) {
    return <Loading />;
  }

  if (schedError) {
    return (
      <div className="space-y-4">
        <div className="space-y-0.5">
          <p className="section-kicker">Planner</p>
          <h1 className="text-2xl font-bold tracking-tight text-text-primary">Schedule</h1>
        </div>
        <div className="rounded-card border border-red-100 bg-red-50/90 p-4 text-center space-y-2">
          <p className="text-sm text-red-700">Couldn't load your schedule</p>
          <button onClick={() => refetch()} className="inline-flex items-center gap-1 text-xs text-primary font-medium">
            <RefreshCw className="w-3 h-3" /> Retry
          </button>
        </div>
        {/* Still allow adding even on error */}
        <AddClassForm />
        <AddEventForm />
      </div>
    );
  }

  const hasSchedule = schedule && schedule.length > 0;

  return (
    <div className="space-y-5">
      <div className="space-y-0.5">
        <p className="section-kicker">Planner</p>
        <h1 className="text-2xl font-bold tracking-tight text-text-primary">Schedule</h1>
        <p className="text-text-secondary text-sm">{DAY_LABELS[today]}'s overview</p>
      </div>

      {/* Add forms — always available */}
      <UploadTimetable />
      <AddClassForm />
      <AddEventForm />

      {!hasSchedule && (
        <EmptyState
          title="No classes yet"
          description="Add a class above or load demo data"
        />
      )}

      {/* Section 1: Today's Classes */}
      {hasSchedule && (
        <div className="space-y-2">
          <p className="text-xs text-text-secondary font-medium uppercase tracking-wide">Today's Classes</p>
          {todayClasses.length === 0 ? (
            <div className="app-card p-4 text-center">
          <p className="text-sm text-text-secondary">No classes today</p>
            </div>
          ) : (
            <div className="app-card divide-y divide-gray-50">
              {todayClasses.map((cls) => (
                <div key={cls.id} className="flex flex-wrap items-center gap-3 px-4 py-3 sm:flex-nowrap">
                  <div className="text-center min-w-[52px]">
                    <p className="text-xs font-semibold text-text-primary">{cls.start_time.slice(0, 5)}</p>
                    <p className="text-[10px] text-text-secondary">{cls.end_time.slice(0, 5)}</p>
                  </div>
                  <div className="flex-1 min-w-0">
                    <p className="text-sm font-medium text-text-primary truncate">{cls.title}</p>
                    {cls.location && <p className="text-[10px] text-text-secondary">{cls.location}</p>}
                  </div>
                  <span className="flex shrink-0 items-center gap-1 rounded-full bg-primary-light px-2 py-0.5 text-[10px] font-medium text-primary">
                    {typeIcon(cls.type)} {cls.type}
                  </span>
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {/* Section 2: Free Slots */}
      {freeSlots && freeSlots.length > 0 && (
        <div className="space-y-2">
          <p className="text-xs text-text-secondary font-medium uppercase tracking-wide">Free Time Today</p>
          <div className="grid grid-flow-col auto-cols-[minmax(100px,1fr)] gap-2 overflow-x-auto pb-1 lg:grid-flow-row lg:grid-cols-4 lg:overflow-visible">
            {freeSlots.map((slot, i) => (
              <div key={i} className="rounded-xl bg-primary-light px-4 py-3 text-center">
                <p className="text-xs font-semibold text-primary">{slot.start.slice(0, 5)}–{slot.end.slice(0, 5)}</p>
                <p className="text-[10px] text-text-secondary mt-0.5">{slot.duration_minutes} min</p>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Section 3: Upcoming Deadlines */}
      {upcoming && upcoming.length > 0 && (
        <div className="space-y-2">
          <div className="flex items-center gap-2">
            <AlertCircle className="w-3.5 h-3.5 text-text-secondary" />
            <p className="text-xs text-text-secondary font-medium uppercase tracking-wide">Upcoming Deadlines</p>
          </div>
          <div className="app-card divide-y divide-gray-50">
            {upcoming.map((event) => (
              <div key={event.id} className="flex flex-wrap items-center gap-3 px-4 py-3 sm:flex-nowrap">
                <div className="flex-1 min-w-0">
                  <p className="text-sm font-medium text-text-primary truncate">{event.title}</p>
                  <p className="text-[10px] text-text-secondary">{event.type} · {daysLabel(event.due_date)}</p>
                </div>
                <span className={`shrink-0 rounded-full border px-2 py-0.5 text-[10px] font-semibold ${priorityStyle(event.priority)}`}>
                  {event.priority}
                </span>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Section 4: Weekly Schedule */}
      {hasSchedule && (
        <div className="space-y-2">
          <p className="text-xs text-text-secondary font-medium uppercase tracking-wide">Weekly Overview</p>
          <div className="grid gap-2 lg:grid-cols-2">
            {DAY_ORDER.filter((d) => weeklyGrouped[d].length > 0).map((day) => (
              <div key={day} className="app-card px-4 py-3">
                <p className="text-[10px] font-semibold text-text-secondary uppercase mb-1.5">
                  {DAY_LABELS[day]} <span className="text-text-secondary font-normal">({weeklyGrouped[day].length})</span>
                </p>
                <div className="space-y-1">
                  {weeklyGrouped[day].map((cls) => (
                    <div key={cls.id} className="flex items-center gap-2">
                      <span className="text-[10px] text-text-secondary w-[80px]">
                        {cls.start_time.slice(0, 5)}–{cls.end_time.slice(0, 5)}
                      </span>
                      <span className="text-xs text-text-primary truncate">{cls.title}</span>
                    </div>
                  ))}
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
