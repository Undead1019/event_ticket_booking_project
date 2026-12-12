import React, { useCallback, useEffect, useState } from "react";
import { CalendarDays, LogOut, Shield, Ticket, User as UserIcon } from "lucide-react";
import { api } from "./api";
import { AdminPanel } from "./components/AdminPanel";
import { AuthView } from "./components/AuthView";
import { EventsDashboard } from "./components/EventsDashboard";
import { MyBookingsView } from "./components/MyBookingsView";
import type { AuthResponse, BookingItem, EventItem, User } from "./types";

type Tab = "events" | "bookings" | "admin";

const TOKEN_STORAGE_KEY = "stagepass_jwt_token";

export default function App() {
  const [token, setToken] = useState<string | null>(() => localStorage.getItem(TOKEN_STORAGE_KEY));
  const [user, setUser] = useState<User | null>(null);
  const [tab, setTab] = useState<Tab>("events");
  const [events, setEvents] = useState<EventItem[]>([]);
  const [adminEvents, setAdminEvents] = useState<EventItem[]>([]);
  const [bookings, setBookings] = useState<BookingItem[]>([]);
  const [loadingEvents, setLoadingEvents] = useState(false);
  const [loadingBookings, setLoadingBookings] = useState(false);
  const [toast, setToast] = useState<string | null>(null);

  const loadAll = useCallback(async (jwt: string, currentUser: User) => {
    setLoadingEvents(true);
    setLoadingBookings(true);
    try {
      const [evts, bks] = await Promise.all([api.listEvents(jwt, false), api.myBookings(jwt)]);
      setEvents(evts);
      setBookings(bks);
      if (currentUser.role === "admin") {
        const allEvts = await api.listEvents(jwt, true);
        setAdminEvents(allEvts);
      }
    } finally {
      setLoadingEvents(false);
      setLoadingBookings(false);
    }
  }, []);

  useEffect(() => {
    if (!token) {
      setUser(null);
      return;
    }
    let cancelled = false;
    api
      .me(token)
      .then((u) => {
        if (cancelled) return;
        setUser(u);
        return loadAll(token, u);
      })
      .catch(() => {
        if (cancelled) return;
        localStorage.removeItem(TOKEN_STORAGE_KEY);
        setToken(null);
        setUser(null);
      });
    return () => {
      cancelled = true;
    };
  }, [token, loadAll]);

  const handleAuthenticated = (auth: AuthResponse) => {
    localStorage.setItem(TOKEN_STORAGE_KEY, auth.access_token);
    setToken(auth.access_token);
    setUser(auth.user);
    setTab("events");
  };

  const handleLogout = () => {
    localStorage.removeItem(TOKEN_STORAGE_KEY);
    setToken(null);
    setUser(null);
    setEvents([]);
    setBookings([]);
    setAdminEvents([]);
  };

  const handleSearch = async (filters: {
    q: string;
    category: string;
    start_date: string;
    end_date: string;
    min_price: string;
    max_price: string;
  }) => {
    if (!token) return;
    setLoadingEvents(true);
    try {
      const hasFilters =
        filters.q.trim() ||
        (filters.category && filters.category !== "all") ||
        filters.start_date ||
        filters.end_date ||
        filters.min_price ||
        filters.max_price;
      const res = hasFilters
        ? await api.searchEvents(token, filters)
        : await api.listEvents(token, false);
      setEvents(res);
    } finally {
      setLoadingEvents(false);
    }
  };

  const handleBook = async (eventId: number, tickets: number) => {
    if (!token || !user) return;
    const booking = await api.bookTickets(token, eventId, tickets);
    setToast(`Booked ${booking.tickets} ticket(s) for ${booking.event_name ?? "event"}!`);
    setTimeout(() => setToast(null), 4000);
    await loadAll(token, user);
  };

  const handleCancelBooking = async (bookingId: number) => {
    if (!token || !user) return;
    await api.cancelBooking(token, bookingId);
    setToast("Booking cancelled and seats returned to availability.");
    setTimeout(() => setToast(null), 4000);
    await loadAll(token, user);
  };

  if (!token || !user) {
    return <AuthView onAuthenticated={handleAuthenticated} />;
  }

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100">
      <header className="sticky top-0 z-30 border-b border-slate-800 bg-slate-950/90 backdrop-blur-md">
        <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-3 px-4 py-3">
          <div className="flex items-center gap-2.5">
            <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-indigo-600/20 ring-1 ring-indigo-500/40">
              <Ticket className="h-5 w-5 text-indigo-400" />
            </div>
            <div>
              <h1 className="text-sm font-bold tracking-tight text-white">StagePass</h1>
              <p className="text-[11px] text-slate-400">Event Ticket Booking System</p>
            </div>
          </div>

          <nav className="flex items-center gap-1 rounded-xl border border-slate-800 bg-slate-900 p-1">
            <button
              type="button"
              onClick={() => setTab("events")}
              className={`inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-semibold transition ${
                tab === "events" ? "bg-indigo-600 text-white" : "text-slate-400 hover:text-white"
              }`}
            >
              <CalendarDays className="h-3.5 w-3.5" />
              Upcoming Events
            </button>
            <button
              type="button"
              onClick={() => setTab("bookings")}
              className={`inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-semibold transition ${
                tab === "bookings" ? "bg-indigo-600 text-white" : "text-slate-400 hover:text-white"
              }`}
            >
              <Ticket className="h-3.5 w-3.5" />
              My Bookings ({bookings.length})
            </button>
            {user.role === "admin" && (
              <button
                type="button"
                onClick={() => setTab("admin")}
                className={`inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-semibold transition ${
                  tab === "admin" ? "bg-indigo-600 text-white" : "text-slate-400 hover:text-white"
                }`}
              >
                <Shield className="h-3.5 w-3.5" />
                Admin Panel
              </button>
            )}
          </nav>

          <div className="flex items-center gap-3">
            <div className="flex items-center gap-2 rounded-xl border border-slate-800 bg-slate-900 px-3 py-1.5 text-xs">
              <UserIcon className="h-3.5 w-3.5 text-indigo-400" />
              <span className="font-medium text-slate-200">{user.name}</span>
              <span className="rounded bg-indigo-500/20 px-1.5 py-0.5 text-[10px] font-semibold uppercase text-indigo-300">
                {user.role}
              </span>
            </div>
            <button
              type="button"
              onClick={handleLogout}
              className="inline-flex items-center gap-1.5 rounded-xl border border-slate-700 bg-slate-900 px-3 py-1.5 text-xs text-slate-300 hover:border-rose-500/40 hover:text-rose-300"
            >
              <LogOut className="h-3.5 w-3.5" />
              Logout
            </button>
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-6xl px-4 py-6">
        {toast && (
          <div className="mb-4 rounded-xl border border-emerald-500/40 bg-emerald-500/15 px-4 py-2.5 text-xs font-medium text-emerald-200">
            {toast}
          </div>
        )}

        {tab === "events" && (
          <EventsDashboard
            events={events}
            loading={loadingEvents}
            onSearch={handleSearch}
            onBook={handleBook}
          />
        )}

        {tab === "bookings" && (
          <MyBookingsView
            bookings={bookings}
            loading={loadingBookings}
            onCancel={handleCancelBooking}
          />
        )}

        {tab === "admin" && user.role === "admin" && (
          <AdminPanel
            token={token}
            events={adminEvents}
            onRefresh={() => loadAll(token, user)}
          />
        )}
      </main>
    </div>
  );
}
