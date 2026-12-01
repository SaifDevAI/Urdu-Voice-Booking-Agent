"use client";

import { useCallback, useEffect, useState } from "react";
import BookingCard from "../../components/BookingCard";
import Card from "../../components/Card";
import FormInput from "../../components/FormInput";
import Loader from "../../components/Loader";
import { useAuth } from "../../hooks/useAuth";
import { useDebounce } from "../../hooks/useDebounce";

const SERVICES = ["cleaning", "haircut", "facial", "dental_checkup", "consultation"];

export default function BookingsPage() {
  const { token, loading: authLoading, authFetch } = useAuth({
    redirectIfUnauth: true,
  });

  const [bookings, setBookings] = useState([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [busyId, setBusyId] = useState(null);

  const [statusFilter, setStatusFilter] = useState("");
  const [dateFilter, setDateFilter] = useState("");
  const debouncedDate = useDebounce(dateFilter, 300);

  // Create form state
  const [customerName, setCustomerName] = useState("");
  const [phone, setPhone] = useState("");
  const [service, setService] = useState("facial");
  const [date, setDate] = useState("");
  const [time, setTime] = useState("15:00");
  const [notes, setNotes] = useState("");
  const [formErrors, setFormErrors] = useState({});
  const [formMessage, setFormMessage] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const fetchBookings = useCallback(async () => {
    if (!token) return;
    setLoading(true);
    setError("");
    try {
      const params = new URLSearchParams({ limit: "25", skip: "0" });
      if (statusFilter) params.set("status", statusFilter);
      if (debouncedDate) params.set("date", debouncedDate);
      const data = await authFetch(`/bookings?${params.toString()}`);
      setBookings(data.items || []);
      setTotal(data.total || 0);
    } catch (err) {
      setError(err.message || "Failed to load bookings.");
    } finally {
      setLoading(false);
    }
  }, [token, authFetch, statusFilter, debouncedDate]);

  useEffect(() => {
    fetchBookings();
  }, [fetchBookings]);

  function validateForm() {
    const next = {};
    if (customerName.trim().length < 2) next.customerName = "Customer name is required.";
    if (!/^[+\d\s\-()]{7,20}$/.test(phone.trim())) {
      next.phone = "Enter a valid phone number (e.g. 0300-1234567).";
    }
    if (!/^\d{4}-\d{2}-\d{2}$/.test(date)) next.date = "Select a valid date.";
    if (!/^(?:[01]\d|2[0-3]):[0-5]\d$/.test(time)) next.time = "Use HH:MM (24h) format.";
    setFormErrors(next);
    return Object.keys(next).length === 0;
  }

  async function handleCreate(e) {
    e.preventDefault();
    setFormMessage("");
    setError("");
    if (!validateForm()) return;

    setSubmitting(true);
    try {
      await authFetch("/bookings", {
        method: "POST",
        body: JSON.stringify({
          customer_name: customerName.trim(),
          phone: phone.trim(),
          service,
          date,
          time,
          notes: notes.trim(),
        }),
      });
      setCustomerName("");
      setPhone("");
      setNotes("");
      setFormMessage("Booking confirmed.");
      await fetchBookings();
    } catch (err) {
      setError(err.message || "Could not create booking.");
    } finally {
      setSubmitting(false);
    }
  }

  async function handleCancel(bookingId) {
    setBusyId(bookingId);
    setError("");
    try {
      await authFetch(`/bookings/${bookingId}`, {
        method: "PUT",
        body: JSON.stringify({ status: "cancelled" }),
      });
      await fetchBookings();
    } catch (err) {
      setError(err.message || "Failed to cancel booking.");
    } finally {
      setBusyId(null);
    }
  }

  async function handleReschedule(booking) {
    const newTime = window.prompt(
      `Enter new time (HH:MM, 09:00-20:59) for ${booking.customer_name}:`,
      booking.time
    );
    if (!newTime) return;
    setBusyId(booking.id);
    setError("");
    try {
      await authFetch(`/bookings/${booking.id}`, {
        method: "PUT",
        body: JSON.stringify({ time: newTime.trim() }),
      });
      await fetchBookings();
    } catch (err) {
      setError(err.message || "Failed to reschedule booking.");
    } finally {
      setBusyId(null);
    }
  }

  async function handleDelete(bookingId) {
    setBusyId(bookingId);
    setError("");
    try {
      await authFetch(`/bookings/${bookingId}`, { method: "DELETE" });
      await fetchBookings();
    } catch (err) {
      setError(err.message || "Failed to delete booking.");
    } finally {
      setBusyId(null);
    }
  }

  if (authLoading || !token) {
    return <Loader text="Checking authentication..." />;
  }

  return (
    <div className="stack">
      <h1>Appointments &amp; Bookings</h1>

      {error && <div className="alert alert-error">{error}</div>}
      {formMessage && <div className="alert alert-success">{formMessage}</div>}

      <div className="grid-2">
        <Card title="New Appointment" subtitle="Clinic/salon hours: 09:00 – 21:00">
          <form onSubmit={handleCreate} noValidate>
            <FormInput
              id="customerName"
              label="Customer Name"
              value={customerName}
              onChange={(e) => setCustomerName(e.target.value)}
              placeholder="Ayesha Khan"
              error={formErrors.customerName}
              required
            />
            <FormInput
              id="phone"
              label="Phone Number"
              value={phone}
              onChange={(e) => setPhone(e.target.value)}
              placeholder="0300-1234567"
              error={formErrors.phone}
              required
            />
            <div className="form-group">
              <label className="form-label" htmlFor="service">
                Service *
              </label>
              <select
                id="service"
                className="form-select"
                value={service}
                onChange={(e) => setService(e.target.value)}
              >
                {SERVICES.map((svc) => (
                  <option key={svc} value={svc}>
                    {svc}
                  </option>
                ))}
              </select>
            </div>
            <div className="grid-2">
              <FormInput
                id="date"
                label="Date"
                type="date"
                value={date}
                onChange={(e) => setDate(e.target.value)}
                error={formErrors.date}
                required
              />
              <FormInput
                id="time"
                label="Time (24h)"
                type="time"
                value={time}
                onChange={(e) => setTime(e.target.value)}
                error={formErrors.time}
                required
              />
            </div>
            <FormInput
              id="notes"
              label="Notes"
              value={notes}
              onChange={(e) => setNotes(e.target.value)}
              placeholder="Optional instructions"
            />
            <button type="submit" className="btn" disabled={submitting}>
              {submitting ? "Saving..." : "Create Booking"}
            </button>
          </form>
        </Card>

        <Card title={`Bookings (${total})`} subtitle="Filter by status or date">
          <div className="grid-2" style={{ marginBottom: 14 }}>
            <div className="form-group" style={{ marginBottom: 0 }}>
              <label className="form-label" htmlFor="statusFilter">
                Status
              </label>
              <select
                id="statusFilter"
                className="form-select"
                value={statusFilter}
                onChange={(e) => setStatusFilter(e.target.value)}
              >
                <option value="">All statuses</option>
                <option value="confirmed">confirmed</option>
                <option value="rescheduled">rescheduled</option>
                <option value="cancelled">cancelled</option>
                <option value="completed">completed</option>
              </select>
            </div>
            <div className="form-group" style={{ marginBottom: 0 }}>
              <label className="form-label" htmlFor="dateFilter">
                Date
              </label>
              <input
                id="dateFilter"
                type="date"
                className="form-input"
                value={dateFilter}
                onChange={(e) => setDateFilter(e.target.value)}
              />
            </div>
          </div>

          {loading ? (
            <Loader text="Loading bookings..." />
          ) : bookings.length === 0 ? (
            <div className="alert">No bookings match the current filter.</div>
          ) : (
            <div className="stack">
              {bookings.map((booking) => (
                <BookingCard
                  key={booking.id}
                  booking={booking}
                  busyId={busyId}
                  onCancel={handleCancel}
                  onReschedule={handleReschedule}
                  onDelete={handleDelete}
                />
              ))}
            </div>
          )}
        </Card>
      </div>
    </div>
  );
}
