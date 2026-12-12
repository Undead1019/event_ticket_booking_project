import type { AuthResponse, BookingItem, EventItem, User } from "./types";

const API_BASE = import.meta.env.VITE_API_URL ?? "";

async function request<T>(path: string, options: RequestInit = {}, token?: string | null): Promise<T> {
  const headers = new Headers(options.headers);
  if (!headers.has("Content-Type") && options.body) {
    headers.set("Content-Type", "application/json");
  }
  if (token) {
    headers.set("Authorization", `Bearer ${token}`);
  }

  const res = await fetch(`${API_BASE}${path}`, { ...options, headers });
  if (!res.ok) {
    let message = `Request failed (${res.status})`;
    try {
      const data = await res.json();
      if (data?.detail) {
        message = typeof data.detail === "string" ? data.detail : JSON.stringify(data.detail);
      }
    } catch {
      // ignore non-json error body
    }
    throw new Error(message);
  }
  return res.json() as Promise<T>;
}

export const api = {
  register(payload: { name: string; email: string; password: string; admin_secret?: string }) {
    return request<AuthResponse>("/api/auth/register", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  login(payload: { email: string; password: string }) {
    return request<AuthResponse>("/api/auth/login", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  me(token: string) {
    return request<User>("/api/auth/me", {}, token);
  },

  listEvents(token: string, includePast = false) {
    return request<EventItem[]>(`/api/events?include_past=${includePast}`, {}, token);
  },

  searchEvents(
    token: string,
    params: {
      q?: string;
      category?: string;
      start_date?: string;
      end_date?: string;
      min_price?: string;
      max_price?: string;
    }
  ) {
    const query = new URLSearchParams();
    if (params.q?.trim()) query.set("q", params.q.trim());
    if (params.category && params.category !== "all") query.set("category", params.category);
    if (params.start_date) query.set("start_date", params.start_date);
    if (params.end_date) query.set("end_date", params.end_date);
    if (params.min_price) query.set("min_price", params.min_price);
    if (params.max_price) query.set("max_price", params.max_price);
    return request<EventItem[]>(`/api/events/search?${query.toString()}`, {}, token);
  },

  createEvent(
    token: string,
    payload: {
      event_code: string;
      name: string;
      venue: string;
      category: string;
      event_datetime: string;
      ticket_price: number;
      seats_available: number;
    }
  ) {
    return request<EventItem>(
      "/api/events",
      { method: "POST", body: JSON.stringify(payload) },
      token
    );
  },

  updateEvent(
    token: string,
    eventId: number,
    payload: Partial<{
      event_code: string;
      name: string;
      venue: string;
      category: string;
      event_datetime: string;
      ticket_price: number;
      seats_available: number;
    }>
  ) {
    return request<EventItem>(
      `/api/events/${eventId}`,
      { method: "PUT", body: JSON.stringify(payload) },
      token
    );
  },

  deleteEvent(token: string, eventId: number) {
    return request<{ deleted: boolean; id: number }>(
      `/api/events/${eventId}`,
      { method: "DELETE" },
      token
    );
  },

  bookTickets(token: string, eventId: number, tickets: number) {
    return request<BookingItem>(
      `/api/events/${eventId}/book`,
      { method: "POST", body: JSON.stringify({ tickets }) },
      token
    );
  },

  addSeats(token: string, eventId: number, seats: number) {
    return request<EventItem>(
      `/api/events/${eventId}/add-seats`,
      { method: "POST", body: JSON.stringify({ seats }) },
      token
    );
  },

  myBookings(token: string) {
    return request<BookingItem[]>("/api/bookings/me", {}, token);
  },

  cancelBooking(token: string, bookingId: number) {
    return request<BookingItem>(
      `/api/bookings/${bookingId}/cancel`,
      { method: "POST" },
      token
    );
  },
};
