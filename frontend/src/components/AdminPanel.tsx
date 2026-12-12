import React, { useState } from "react";
import { Pencil, Plus, PlusCircle, Trash2, X } from "lucide-react";
import { api } from "../api";
import type { EventItem } from "../types";

interface Props {
  token: string;
  events: EventItem[];
  onRefresh: () => Promise<void>;
}

const emptyForm = {
  event_code: "",
  name: "",
  venue: "",
  category: "concert",
  event_datetime: "",
  ticket_price: "75",
  seats_available: "100",
};

function toLocalInputValue(iso: string): string {
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return "";
  const pad = (n: number) => String(n).padStart(2, "0");
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}T${pad(d.getHours())}:${pad(
    d.getMinutes()
  )}`;
}

export function AdminPanel({ token, events, onRefresh }: Props) {
  const [form, setForm] = useState(emptyForm);
  const [editingId, setEditingId] = useState<number | null>(null);
  const [seatInputs, setSeatInputs] = useState<Record<number, string>>({});
  const [busy, setBusy] = useState(false);
  const [feedback, setFeedback] = useState<{ type: "ok" | "err"; msg: string } | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setBusy(true);
    setFeedback(null);
    try {
      const isoDt = new Date(form.event_datetime).toISOString();
      const payload = {
        event_code: form.event_code.trim().toUpperCase(),
        name: form.name.trim(),
        venue: form.venue.trim(),
        category: form.category,
        event_datetime: isoDt,
        ticket_price: Number(form.ticket_price),
        seats_available: parseInt(form.seats_available, 10),
      };

      if (editingId !== null) {
        await api.updateEvent(token, editingId, payload);
        setFeedback({ type: "ok", msg: `Updated event ${payload.event_code}.` });
      } else {
        await api.createEvent(token, payload);
        setFeedback({ type: "ok", msg: `Created event ${payload.event_code}.` });
      }
      setForm(emptyForm);
      setEditingId(null);
      await onRefresh();
    } catch (err) {
      setFeedback({ type: "err", msg: err instanceof Error ? err.message : "Operation failed." });
    } finally {
      setBusy(false);
    }
  };

  const handleEdit = (ev: EventItem) => {
    setEditingId(ev.id);
    setForm({
      event_code: ev.event_code,
      name: ev.name,
      venue: ev.venue,
      category: ev.category,
      event_datetime: toLocalInputValue(ev.event_datetime),
      ticket_price: String(ev.ticket_price),
      seats_available: String(ev.seats_available),
    });
    setFeedback(null);
  };

  const handleDelete = async (ev: EventItem) => {
    setBusy(true);
    setFeedback(null);
    try {
      await api.deleteEvent(token, ev.id);
      setFeedback({ type: "ok", msg: `Deleted event ${ev.event_code}.` });
      if (editingId === ev.id) {
        setEditingId(null);
        setForm(emptyForm);
      }
      await onRefresh();
    } catch (err) {
      setFeedback({ type: "err", msg: err instanceof Error ? err.message : "Delete failed." });
    } finally {
      setBusy(false);
    }
  };

  const handleAddSeats = async (eventId: number) => {
    const raw = seatInputs[eventId] ?? "25";
    const seats = parseInt(raw, 10);
    if (!Number.isInteger(seats) || seats < 1) {
      setFeedback({ type: "err", msg: "Seats to add must be a whole number >= 1." });
      return;
    }
    setBusy(true);
    setFeedback(null);
    try {
      const updated = await api.addSeats(token, eventId, seats);
      setFeedback({
        type: "ok",
        msg: `Added ${seats} seats to ${updated.event_code} (now ${updated.seats_available} available).`,
      });
      await onRefresh();
    } catch (err) {
      setFeedback({ type: "err", msg: err instanceof Error ? err.message : "Failed to add seats." });
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="space-y-6">
      {/* Create / Edit Event Form */}
      <form
        onSubmit={handleSubmit}
        className="rounded-2xl border border-slate-800 bg-slate-900/80 p-5 shadow-lg"
      >
        <div className="mb-4 flex items-center justify-between">
          <div className="flex items-center gap-2">
            <PlusCircle className="h-4 w-4 text-indigo-400" />
            <h2 className="text-sm font-bold text-white">
              {editingId !== null ? `Edit Event #${editingId}` : "Create New Event"}
            </h2>
          </div>
          {editingId !== null && (
            <button
              type="button"
              onClick={() => {
                setEditingId(null);
                setForm(emptyForm);
              }}
              className="inline-flex items-center gap-1 rounded-lg border border-slate-700 px-2.5 py-1 text-xs text-slate-300 hover:bg-slate-800"
            >
              <X className="h-3.5 w-3.5" /> Cancel Edit
            </button>
          )}
        </div>

        <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-4">
          <div>
            <label className="mb-1 block text-xs text-slate-400">Event Code</label>
            <input
              required
              value={form.event_code}
              onChange={(e) => setForm({ ...form, event_code: e.target.value })}
              placeholder="CON-2026-99"
              className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-xs font-mono text-white"
            />
          </div>
          <div>
            <label className="mb-1 block text-xs text-slate-400">Event Name</label>
            <input
              required
              value={form.name}
              onChange={(e) => setForm({ ...form, name: e.target.value })}
              placeholder="Symphony Gala"
              className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-xs text-white"
            />
          </div>
          <div>
            <label className="mb-1 block text-xs text-slate-400">Venue</label>
            <input
              required
              value={form.venue}
              onChange={(e) => setForm({ ...form, venue: e.target.value })}
              placeholder="Opera House"
              className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-xs text-white"
            />
          </div>
          <div>
            <label className="mb-1 block text-xs text-slate-400">Category</label>
            <select
              value={form.category}
              onChange={(e) => setForm({ ...form, category: e.target.value })}
              className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-xs text-white"
            >
              <option value="concert">Concert</option>
              <option value="conference">Conference</option>
              <option value="sports">Sports</option>
              <option value="theatre">Theatre</option>
            </select>
          </div>
          <div>
            <label className="mb-1 block text-xs text-slate-400">Date & Time</label>
            <input
              type="datetime-local"
              required
              value={form.event_datetime}
              onChange={(e) => setForm({ ...form, event_datetime: e.target.value })}
              className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-xs text-white"
            />
          </div>
          <div>
            <label className="mb-1 block text-xs text-slate-400">Ticket Price ($)</label>
            <input
              type="number"
              required
              min={0}
              step="0.01"
              value={form.ticket_price}
              onChange={(e) => setForm({ ...form, ticket_price: e.target.value })}
              className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-xs tabular-nums text-white"
            />
          </div>
          <div>
            <label className="mb-1 block text-xs text-slate-400">Seats Available</label>
            <input
              type="number"
              required
              min={0}
              step={1}
              value={form.seats_available}
              onChange={(e) => setForm({ ...form, seats_available: e.target.value })}
              className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-xs tabular-nums text-white"
            />
          </div>
          <div className="flex items-end">
            <button
              type="submit"
              disabled={busy}
              className="w-full rounded-xl bg-indigo-600 px-4 py-2 text-xs font-semibold text-white transition hover:bg-indigo-500 disabled:opacity-50"
            >
              {busy ? "Saving..." : editingId !== null ? "Update Event" : "Create Event"}
            </button>
          </div>
        </div>

        {feedback && (
          <div
            className={`mt-3 rounded-xl border px-3 py-2 text-xs ${
              feedback.type === "ok"
                ? "border-emerald-500/40 bg-emerald-500/10 text-emerald-200"
                : "border-rose-500/40 bg-rose-500/10 text-rose-200"
            }`}
          >
            {feedback.msg}
          </div>
        )}
      </form>

      {/* Events Inventory Management Table */}
      <div className="rounded-2xl border border-slate-800 bg-slate-900/80 p-5 shadow-lg">
        <h3 className="mb-3 text-sm font-bold text-white">Event Inventory & Seat Management</h3>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-slate-800 text-[11px] uppercase tracking-wider text-slate-400">
                <th className="py-2 pr-3">Code</th>
                <th className="py-2 px-3">Event</th>
                <th className="py-2 px-3">Date & Time</th>
                <th className="py-2 px-3">Price</th>
                <th className="py-2 px-3">Seats</th>
                <th className="py-2 px-3">Add Seats</th>
                <th className="py-2 pl-3 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/70">
              {events.map((ev) => (
                <tr key={ev.id} className="hover:bg-slate-800/30">
                  <td className="py-2.5 pr-3 font-mono text-indigo-300">{ev.event_code}</td>
                  <td className="py-2.5 px-3">
                    <div className="font-semibold text-white">{ev.name}</div>
                    <div className="text-[11px] text-slate-400">
                      {ev.venue} · {ev.category}
                    </div>
                  </td>
                  <td className="py-2.5 px-3 text-slate-300">
                    {new Date(ev.event_datetime).toLocaleString()}
                  </td>
                  <td className="py-2.5 px-3 tabular-nums text-slate-200">
                    ${ev.ticket_price.toFixed(2)}
                  </td>
                  <td className="py-2.5 px-3 font-semibold tabular-nums text-emerald-300">
                    {ev.seats_available}
                  </td>
                  <td className="py-2.5 px-3">
                    <div className="flex items-center gap-1">
                      <input
                        type="number"
                        min={1}
                        step={1}
                        value={seatInputs[ev.id] ?? "25"}
                        onChange={(e) =>
                          setSeatInputs({ ...seatInputs, [ev.id]: e.target.value })
                        }
                        className="w-16 rounded-lg border border-slate-700 bg-slate-950 px-2 py-1 text-xs tabular-nums text-white"
                      />
                      <button
                        type="button"
                        disabled={busy}
                        onClick={() => handleAddSeats(ev.id)}
                        className="inline-flex items-center gap-1 rounded-lg border border-emerald-500/40 bg-emerald-500/15 px-2 py-1 text-[11px] font-medium text-emerald-200 hover:bg-emerald-500/25"
                      >
                        <Plus className="h-3 w-3" /> Add
                      </button>
                    </div>
                  </td>
                  <td className="py-2.5 pl-3 text-right">
                    <div className="inline-flex items-center gap-1.5">
                      <button
                        type="button"
                        onClick={() => handleEdit(ev)}
                        className="rounded-lg border border-slate-700 p-1.5 text-slate-300 hover:border-indigo-500/50 hover:text-indigo-200"
                        title="Edit event"
                      >
                        <Pencil className="h-3.5 w-3.5" />
                      </button>
                      <button
                        type="button"
                        onClick={() => handleDelete(ev)}
                        className="rounded-lg border border-slate-700 p-1.5 text-slate-300 hover:border-rose-500/50 hover:text-rose-300"
                        title="Delete event"
                      >
                        <Trash2 className="h-3.5 w-3.5" />
                      </button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
