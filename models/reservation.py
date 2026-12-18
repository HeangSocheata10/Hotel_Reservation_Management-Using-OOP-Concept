from datetime import date, datetime


def _to_datetime(value):
    """Normalize a date, datetime, or YYYY-MM-DD string into a datetime object."""
    if isinstance(value, datetime):
        return value
    if isinstance(value, date):
        return datetime(value.year, value.month, value.day)
    if isinstance(value, str):
        return datetime.strptime(value.strip(), "%Y-%m-%d")
    raise ValueError(f"Invalid date value: {value}")


class Reservation:
    """Represents a hotel room reservation."""

    VALID_STATUSES = ("Booked", "Reserved", "Checked-In", "Checked-Out", "Cancelled")

    def __init__(
        self,
        reservation_id,
        guest_name,
        room,
        check_in,
        check_out,
        status="Reserved",
        payment="Unpaid",
        customer_id="",
    ):
        parsed_in = _to_datetime(check_in)
        parsed_out = _to_datetime(check_out)
        if parsed_out <= parsed_in:
            raise ValueError("Check-out date must be after check-in date.")

        reservation_id = str(reservation_id).strip().upper()
        if not reservation_id:
            raise ValueError("Reservation ID cannot be empty.")

        if status not in self.VALID_STATUSES:
            raise ValueError(f"Status must be one of: {self.VALID_STATUSES}")

        self.number = reservation_id
        self.customer_id = str(customer_id).strip().upper()
        self.guest_name = str(guest_name).strip()
        self.room = room
        self.check_in = parsed_in
        self.check_out = parsed_out
        self.status = status
        self.payment = payment

    @property
    def reservation_id(self):
        return self.number

    def nights(self):
        return (self.check_out - self.check_in).days

    def total_price(self):
        return self.room.calculate_total(self.nights())

    def overlaps(self, new_in, new_out):
        if self.status == "Cancelled":
            return False
        parsed_in = _to_datetime(new_in)
        parsed_out = _to_datetime(new_out)
        return self.check_in < parsed_out and parsed_in < self.check_out

    def to_dict(self):
        return {
            "reservation_id": self.number,
            "customer_id": self.customer_id,
            "guest_name": self.guest_name,
            "room_number": self.room.room_number,
            "check_in": self.check_in.strftime("%Y-%m-%d"),
            "check_out": self.check_out.strftime("%Y-%m-%d"),
            "nights": self.nights(),
            "total_price": self.total_price(),
            "status": self.status,
            "payment": self.payment,
        }

    def __str__(self):
        return (
            f"[{self.number}] {self.guest_name} | Room {self.room.room_number} | "
            f"{self.check_in.strftime('%Y-%m-%d')} to {self.check_out.strftime('%Y-%m-%d')} "
            f"({self.nights()} nights) | Total: ${self.total_price():.2f} | "
            f"Payment: {self.payment} | Status: {self.status}"
        )
