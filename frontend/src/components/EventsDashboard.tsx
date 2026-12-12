import React, { useState } from "react";
import { Calendar, MapPin, Search, SlidersHorizontal, Ticket, X } from "lucide-react";
import type { EventItem } from "../types";

interface Props {
  events: EventItem[];
  loading: boolean;
  onSearch: (filters: {
    q: string;
    category: string;
    start_date: string;
    end_date: string;
    min_price: string;
    max_price: string;
  }) => void;
  onBook: (eventId: number, tickets: number) => Promise<void>;
}

const CATEGORY_BADGES: Record<string, string> = {
  concert: "bg-fuchsia-500/15 text-fuchsia-300 border-fuchsia-500/30",
  conference: "bg-sky-500/15 text-sky-300 border-sky-500/30",
  sports: "bg-emerald-500/15 text-emerald-300 border-emerald-500/30",
  theatre: "bg-amber-500/15 text-amber-300 border-amber-500/30",
};

export function EventsDashboard({ events, loading, onSearch, onBook }: Props) {
  const [q, setQ] = useState("");
  const [category, setCategory] = useState("all");
  const [startDate, setStartDate] = useState("");
  const [endDate, setEndDate] = useState("");
  const [minPrice, setMinPrice] = useState("");
  const [maxPrice, setMaxPrice] = useState("");
  const [showAdvanced, setShowAdvanced] = useState(false);

  // Booking Modal state
  const [selectedEvent, setSelectedEvent] = useState<EventItem | null>(null);
  const [ticketCount, setTicketCount] = useState(1);
  const [bookingBusy, setBookingBusy] = useState(false);
  const [bookingError, setBookingError] = useState<string | null>(null);

  const triggerSearch = (e?: React.FormEvent) => {
    e?.preventDefault();
    onSearch({
      q,
      category,
      start_date: startDate,
      end_date: endDate,
      min_price: minPrice,
      max_price: maxPrice,
    });
  };

  const resetFilters = () => {
    setQ("");
    setCategory("all");
    setStartDate("");
    setEndDate("");
    setMinPrice("");
    setMaxPrice("");
    onSearch({ q: "", category: "all", start_date: "", end_date: "", min_price: "", max_price: "" });
  };

  const handleConfirmBooking = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedEvent) return;
    setBookingBusy(true);
    setBookingError(null);
    try {
      await onBook(selectedEvent.id, ticketCount);
      setSelectedEvent(null);
      setTicketCount(1);
    } catch (err) {
      setBookingError(err instanceof Error ? err.message : "Booking failed.");
    } finally {
      setBookingBusy(false);
    }
  };

  const nowMs = Date.now();

  return (
    <div className="space-y-6">
      {/* Search & Filter Panel */}
      <form
        onSubmit={triggerSearch}
        className="rounded-2xl border border-slate-800 bg-slate-900/70 p-4 shadow-lg"
      >
        <div className="flex flex-wrap items-center gap-3">
          <div className="relative flex-1 min-w-[220px]">
            <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
            <input
              type="text"
              value={q}
              onChange={(e) => setQ(e.target.value)}
              placeholder="Search by event name, venue, or code..."
              className="w-full rounded-xl border border-slate-700 bg-slate-950 py-2 pl-9 pr-3 text-sm text-white placeholder-slate-500 focus:border-indigo-500 focus:outline-none"
            />
          </div>

          <select
            value={category}
            onChange={(e) => setCategory(e.target.value)}
            className="rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-200 focus:border-indigo-500 focus:outline-none"
          >
            <option value="all">All Categories</option>
            <option value="concert">Concert</option>
            <option value="conference">Conference</option>
            <option value="sports">Sports</option>
            <option value="theatre">Theatre</option>
          </select>

          <button
            type="button"
            onClick={() => setShowAdvanced((v) => !v)}
            className={`inline-flex items-center gap-1.5 rounded-xl border px-3 py-2 text-xs font-medium transition ${
              showAdvanced
                ? "border-indigo-500/50 bg-indigo-500/15 text-indigo-200"
                : "border-slate-700 bg-slate-950 text-slate-300 hover:border-slate-600"
            }`}
          >
            <SlidersHorizontal className="h-3.5 w-3.5" />
            Date & Price
          </button>

          <button
            type="submit"
            className="rounded-xl bg-indigo-600 px-4 py-2 text-sm font-semibold text-white transition hover:bg-indigo-500"
          >
            Search
          </button>
          <button
            type="button"
            onClick={resetFilters}
            className="rounded-xl border border-slate-700 px-3 py-2 text-xs font-medium text-slate-300 hover:bg-slate-800"
          >
            Reset
          </button>
        </div>

        {showAdvanced && (
          <div className="mt-3 grid grid-cols-1 gap-3 border-t border-slate-800 pt-3 sm:grid-cols-4">
            <div>
              <label className="mb-1 block text-xs text-slate-400">From Date</label>
              <input
                type="date"
                value={startDate}
                onChange={(e) => setStartDate(e.target.value)}
                className="w-full rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-xs text-slate-200"
              />
            </div>
            <div>
              <label className="mb-1 block text-xs text-slate-400">To Date</label>
              <input
                type="date"
                value={endDate}
                onChange={(e) => setEndDate(e.target.value)}
                className="w-full rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-xs text-slate-200"
              />
            </div>
            <div>
              <label className="mb-1 block text-xs text-slate-400">Min Price ($)</label>
              <input
                type="number"
                min={0}
                value={minPrice}
                onChange={(e) => setMinPrice(e.target.value)}
                placeholder="0"
                className="w-full rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-xs text-slate-200"
              />
            </div>
            <div>
              <label className="mb-1 block text-xs text-slate-400">Max Price ($)</label>
              <input
                type="number"
                min={0}
                value={maxPrice}
                onChange={(e) => setMaxPrice(e.target.value)}
                placeholder="500"
                className="w-full rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-xs text-slate-200"
              />
            </div>
          </div>
        )}
      </form>

      {/* Event Grid */}
      {loading ? (
        <div className="grid grid-cols-1 gap-4 md:grid-cols-2 lg:grid-cols-3">
          {[1, 2, 3].map((i) => (
            <div key={i} className="h-56 animate-pulse rounded-2xl border border-slate-800 bg-slate-900/50" />
          ))}
        </div>
      ) : events.length === 0 ? (
        <div className="rounded-2xl border border-slate-800 bg-slate-900/40 p-12 text-center">
          <Ticket className="mx-auto mb-2 h-8 w-8 text-slate-500" />
          <h3 className="text-sm font-semibold text-slate-200">No upcoming events match your filters</h3>
          <p className="mt-1 text-xs text-slate-400">Try clearing search filters or ask an Admin to add events.</p>
        </div>
      ) : (
        <div className="grid grid-cols-1 gap-4 md:grid-cols-2 lg:grid-cols-3">
          {events.map((ev) => {
            const eventDate = new Date(ev.event_datetime);
            const isPast = eventDate.getTime() <= nowMs;
            const isSoldOut = ev.seats_available <= 0;
            const disabled = isPast || isSoldOut;
            const badgeClass =
              CATEGORY_BADGES[ev.category.toLowerCase()] ??
              "bg-slate-800 text-slate-300 border-slate-700";

            return (
              <div
                key={ev.id}
                className="flex flex-col justify-between rounded-2xl border border-slate-800 bg-slate-900/80 p-5 shadow-lg transition hover:border-indigo-500/40"
              >
                <div>
                  <div className="flex items-center justify-between gap-2">
                    <span className={`rounded-full border px-2.5 py-0.5 text-[11px] font-semibold uppercase ${badgeClass}`}>
                      {ev.category}
                    </span>
                    <span className="font-mono text-xs text-slate-400">{ev.event_code}</span>
                  </div>

                  <h3 className="mt-3 text-lg font-bold text-white">{ev.name}</h3>

                  <div className="mt-3 space-y-1.5 text-xs text-slate-300">
                    <div className="flex items-center gap-2">
                      <MapPin className="h-3.5 w-3.5 shrink-0 text-indigo-400" />
                      <span>{ev.venue}</span>
                    </div>
                    <div className="flex items-center gap-2">
                      <Calendar className="h-3.5 w-3.5 shrink-0 text-indigo-400" />
                      <span>{eventDate.toLocaleString()}</span>
                    </div>
                  </div>
                </div>

                <div className="mt-5 flex items-center justify-between border-t border-slate-800 pt-4">
                  <div>
                    <div className="text-lg font-bold tabular-nums text-white">
                      ${ev.ticket_price.toFixed(2)}
                    </div>
                    <div
                      className={`text-xs font-medium tabular-nums ${
                        isSoldOut
                          ? "text-rose-400"
                          : ev.seats_available < 15
                          ? "text-amber-300"
                          : "text-emerald-400"
                      }`}
                    >
                      {isSoldOut ? "Sold Out" : `${ev.seats_available} seats left`}
                    </div>
                  </div>

                  <button
                    type="button"
                    disabled={disabled}
                    onClick={() => {
                      setSelectedEvent(ev);
                      setTicketCount(1);
                      setBookingError(null);
                    }}
                    className={`rounded-xl px-4 py-2 text-xs font-semibold transition ${
                      disabled
                        ? "cursor-not-allowed border border-slate-700 bg-slate-800/60 text-slate-500"
                        : "bg-indigo-600 text-white hover:bg-indigo-500"
                    }`}
                  >
                    {isPast ? "Started" : isSoldOut ? "Sold Out" : "Book"}
                  </button>
                </div>
              </div>
            );
          })}
        </div>
      )}

      {/* Book Ticket Modal */}
      {selectedEvent && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 p-4 backdrop-blur-xs">
          <div className="w-full max-w-md rounded-2xl border border-slate-700 bg-slate-900 p-6 shadow-2xl">
            <div className="flex items-start justify-between">
              <div>
                <span className="text-xs font-mono text-indigo-300">{selectedEvent.event_code}</span>
                <h3 className="text-lg font-bold text-white">{selectedEvent.name}</h3>
                <p className="text-xs text-slate-400">{selectedEvent.venue}</p>
              </div>
              <button
                type="button"
                onClick={() => setSelectedEvent(null)}
                className="rounded-lg p-1 text-slate-400 hover:bg-slate-800 hover:text-white"
              >
                <X className="h-4 w-4" />
              </button>
            </div>

            <form onSubmit={handleConfirmBooking} className="mt-5 space-y-4">
              <div>
                <label className="mb-1 flex justify-between text-xs text-slate-300">
                  <span>Number of Tickets</span>
                  <span className="text-slate-400">{selectedEvent.seats_available} available</span>
                </label>
                <input
                  type="number"
                  min={1}
                  max={selectedEvent.seats_available}
                  step={1}
                  required
                  value={ticketCount}
                  onChange={(e) => setTicketCount(Math.max(1, parseInt(e.target.value, 10) || 1))}
                  className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-sm tabular-nums text-white focus:border-indigo-500 focus:outline-none"
                />
              </div>

              <div className="flex items-center justify-between rounded-xl border border-slate-800 bg-slate-950 p-3 text-sm">
                <span className="text-slate-400">Total Price</span>
                <span className="text-lg font-bold tabular-nums text-emerald-300">
                  ${(selectedEvent.ticket_price * ticketCount).toFixed(2)}
                </span>
              </div>

              {bookingError && (
                <div className="rounded-lg border border-rose-500/40 bg-rose-500/10 px-3 py-2 text-xs text-rose-200">
                  {bookingError}
                </div>
              )}

              <div className="flex justify-end gap-2">
                <button
                  type="button"
                  onClick={() => setSelectedEvent(null)}
                  className="rounded-xl border border-slate-700 px-4 py-2 text-xs font-medium text-slate-300 hover:bg-slate-800"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={bookingBusy}
                  className="rounded-xl bg-indigo-600 px-5 py-2 text-xs font-semibold text-white hover:bg-indigo-500 disabled:opacity-50"
                >
                  {bookingBusy ? "Booking..." : "Confirm Booking"}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
