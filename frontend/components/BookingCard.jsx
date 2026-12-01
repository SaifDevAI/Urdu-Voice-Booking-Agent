const STATUS_CLASS = {
  confirmed: "badge badge-confirmed",
  rescheduled: "badge badge-rescheduled",
  cancelled: "badge badge-cancelled",
  completed: "badge",
};

export default function BookingCard({
  booking,
  onCancel,
  onReschedule,
  onDelete,
  busyId = null,
}) {
  const isBusy = busyId === booking.id;

  return (
    <div className="card">
      <div className="space-between">
        <div>
          <strong>{booking.customer_name}</strong>{" "}
          <span className="card-subtitle">({booking.phone})</span>
          <p className="card-subtitle">
            Service: <strong>{booking.service}</strong> | {booking.date} at {booking.time}
          </p>
          {booking.notes && <p className="card-subtitle">Notes: {booking.notes}</p>}
        </div>

        <div className="row">
          <span className={STATUS_CLASS[booking.status] || "badge"}>
            {booking.status}
          </span>
          {onReschedule && booking.status !== "cancelled" && (
            <button
              type="button"
              className="btn btn-secondary btn-sm"
              disabled={isBusy}
              onClick={() => onReschedule(booking)}
            >
              Reschedule
            </button>
          )}
          {onCancel && booking.status !== "cancelled" && (
            <button
              type="button"
              className="btn btn-secondary btn-sm"
              disabled={isBusy}
              onClick={() => onCancel(booking.id)}
            >
              Cancel
            </button>
          )}
          {onDelete && (
            <button
              type="button"
              className="btn btn-danger btn-sm"
              disabled={isBusy}
              onClick={() => onDelete(booking.id)}
            >
              Delete
            </button>
          )}
        </div>
      </div>
    </div>
  );
}
