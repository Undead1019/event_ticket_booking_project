import React, { useState } from "react";
import { Calendar, CheckCircle2, MapPin, Ticket, XCircle } from "lucide-react";
import type { BookingItem } from "../types";

interface Props {
  bookings: BookingItem[];
  loading: boolean;
  onCancel: (bookingId: number) => Promise<void>;
}

export function MyBookingsView({ bookings, loading, onCancel }: Props) {
  const [cancellingId, setCancellingId] = useState<number | null>(null);
  const [error, setError] = useState<string | null>(null);

  const handleCancel = async (id: number) => {
    setCancellingId(id);
    setError(null);
    try {
      await onCancel(id);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Cancellation failed.");
    } finally {
      setCancellingId(null);
    }
  };

  const nowMs = Date.now();

  if (loading) {
    return (
      <div className="space-y-3">
        {[1, 2].map((i) => (
          <div key={i} className="h-28 animate-pulse rounded-2xl border border-slate-800 bg-slate-900/50" />
        ))}
      </div>
    );
  }

  return (
    <div className="space-y-4">
      {error && (
        <div className="rounded-xl border border-rose-500/40 bg-rose-500/10 px-4 py-3 text-xs text-rose-200">
          {error}
        </div>
      )}

      {bookings.length === 0 ? (
        <div className="rounded-2xl border border-slate-800 bg-slate-900/40 p-12 text-center">
          <Ticket className="mx-auto mb-2 h-8 w-8 text-slate-500" />
          <h3 className="text-sm font-semibold text-slate-200">No bookings yet</h3>
          <p className="mt-1 text-xs text-slate-400">Browse upcoming events to reserve your first tickets.</p>
        </div>
      ) : (
        <div className="space-y-3">
          {bookings.map((b) => {
            const eventStart = b.event_datetime ? new Date(b.event_datetime).getTime() : Infinity;
            const canCancel = b.status === "confirmed" && eventStart > nowMs;

            return (
              <div
                key={b.id}
                className="flex flex-wrap items-center justify-between gap-4 rounded-2xl border border-slate-800 bg-slate-900/80 p-5 shadow"
              >
                <div className="space-y-1.5">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="font-mono text-xs text-indigo-300">{b.event_code ?? `#${b.event_id}`}</span>
                    <h3 className="text-base font-bold text-white">{b.event_name ?? `Event #${b.event_id}`}</h3>
                    <span
                      className={`inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 text-[11px] font-semibold uppercase ${
                        b.status === "confirmed"
                          ? "bg-emerald-500/15 text-emerald-300"
                          : "bg-rose-500/15 text-rose-300"
                      }`}
                    >
                      {b.status === "confirmed" ? (
                        <CheckCircle2 className="h-3 w-3" />
                      ) : (
                        <XCircle className="h-3 w-3" />
                      )}
                      {b.status}
                    </span>
                  </div>

                  <div className="flex flex-wrap items-center gap-4 text-xs text-slate-400">
                    {b.venue && (
                      <span className="inline-flex items-center gap-1">
                        <MapPin className="h-3.5 w-3.5 text-slate-500" />
                        {b.venue}
                      </span>
                    )}
                    {b.event_datetime && (
                      <span className="inline-flex items-center gap-1">
                        <Calendar className="h-3.5 w-3.5 text-slate-500" />
                        Event: {new Date(b.event_datetime).toLocaleString()}
                      </span>
                    )}
                    <span>Booked: {new Date(b.booked_at).toLocaleString()}</span>
                  </div>
                </div>

                <div className="flex items-center gap-5">
                  <div className="text-right">
                    <div className="text-sm font-bold tabular-nums text-white">
                      {b.tickets} {b.tickets === 1 ? "ticket" : "tickets"}
                    </div>
                    <div className="text-xs font-semibold tabular-nums text-emerald-300">
                      ${b.total_price.toFixed(2)}
                    </div>
                  </div>

                  <button
                    type="button"
                    disabled={!canCancel || cancellingId === b.id}
                    onClick={() => handleCancel(b.id)}
                    className={`rounded-xl px-4 py-2 text-xs font-semibold transition ${
                      canCancel
                        ? "border border-rose-500/40 bg-rose-500/15 text-rose-200 hover:bg-rose-500/25"
                        : "cursor-not-allowed border border-slate-800 bg-slate-800/40 text-slate-500"
                    }`}
                  >
                    {cancellingId === b.id
                      ? "Cancelling..."
                      : b.status === "cancelled"
                      ? "Cancelled"
                      : eventStart <= nowMs
                      ? "Started"
                      : "Cancel"}
                  </button>
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
