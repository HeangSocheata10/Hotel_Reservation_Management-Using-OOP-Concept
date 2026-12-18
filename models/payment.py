from abc import ABC, abstractmethod
from datetime import date, datetime
from math import isfinite


def _parse_date_str(value):
    if isinstance(value, datetime):
        return value
    if isinstance(value, date):
        return datetime(value.year, value.month, value.day)
    return datetime.strptime(str(value).strip(), "%Y-%m-%d")


class Payment(ABC):
    """Abstract base class for hotel reservation payments."""

    def __init__(
        self,
        payment_id,
        reservation_id,
        customer_name,
        room_number,
        check_in,
        check_out,
        price_per_night,
    ):
        self.payment_id = str(payment_id).strip().upper()
        self.reservation_id = str(reservation_id).strip().upper()
        self.customer_name = str(customer_name).strip()
        self.room_number = str(room_number).strip()

        self.check_in = _parse_date_str(check_in)
        self.check_out = _parse_date_str(check_out)

        self.price_per_night = float(price_per_night)

        self.__amount_paid = 0.0
        self.__status = "UNPAID"

        if not self.payment_id:
            raise ValueError("Payment ID cannot be empty!")

        if self.check_out <= self.check_in:
            raise ValueError("Invalid reservation dates!")

        if not isfinite(self.price_per_night) or self.price_per_night <= 0:
            raise ValueError("Invalid room price!")

    @property
    def amount_paid(self):
        return self.__amount_paid

    @property
    def status(self):
        return self.__status

    def calculate_nights(self):
        return (self.check_out - self.check_in).days

    def calculate_cost(self):
        return round(self.calculate_nights() * self.price_per_night, 2)

    def validate_payment(self, amount):
        if self.__status == "PAID":
            raise ValueError("Reservation is already paid!")

        if not isfinite(amount) or amount <= 0:
            raise ValueError("Invalid payment amount!")

        if amount < self.calculate_cost():
            raise ValueError("Insufficient payment!")

    def record_payment(self):
        self.__amount_paid = self.calculate_cost()
        self.__status = "PAID"

    def restore_state(self, amount_paid, status):
        """Restore persisted payment state when loading from storage."""
        self.__amount_paid = float(amount_paid)
        self.__status = str(status).strip().upper()

    @abstractmethod
    def pay(self, amount):
        pass

    @abstractmethod
    def get_payment_method(self):
        pass

    def display_receipt(self):
        if self.status != "PAID":
            print("Payment has not been completed!")
            return

        print("\n========================================")
        print("             HOTEL RECEIPT")
        print("========================================")
        print(f"Payment ID     : {self.payment_id}")
        print(f"Reservation ID : {self.reservation_id}")
        print(f"Customer Name  : {self.customer_name}")
        print(f"Room Number    : {self.room_number}")
        print(f"Check-in       : {self.check_in.date()}")
        print(f"Check-out      : {self.check_out.date()}")
        print(f"Total Nights   : {self.calculate_nights()}")
        print(f"Price per Night: ${self.price_per_night:.2f}")
        print("----------------------------------------")
        print(f"Total Cost     : ${self.calculate_cost():.2f}")
        print(f"Payment Method : {self.get_payment_method()}")
        print(f"Amount Paid    : ${self.amount_paid:.2f}")
        print(f"Status         : {self.status}")
        print("==================================================")
        print("    Thank you for your stay! See you next time.")
        print("==================================================")

    def to_dict(self):
        return {
            "payment_id": self.payment_id,
            "reservation_id": self.reservation_id,
            "customer_name": self.customer_name,
            "room_number": self.room_number,
            "check_in": self.check_in.strftime("%Y-%m-%d"),
            "check_out": self.check_out.strftime("%Y-%m-%d"),
            "total_nights": self.calculate_nights(),
            "price_per_night": self.price_per_night,
            "total_cost": self.calculate_cost(),
            "payment_method": self.get_payment_method(),
            "amount_paid": self.amount_paid,
            "status": self.status,
        }

    @classmethod
    def from_dict(cls, data):
        method = str(data.get("payment_method", "Cash")).strip().lower()
        payment_cls = PAYMENT_METHOD_MAP.get(method)
        if payment_cls is None:
            raise ValueError(f"Unsupported payment method: {data.get('payment_method')}")

        payment = payment_cls(
            payment_id=data["payment_id"],
            reservation_id=data["reservation_id"],
            customer_name=data["customer_name"],
            room_number=str(data["room_number"]),
            check_in=data["check_in"],
            check_out=data["check_out"],
            price_per_night=float(data["price_per_night"]),
        )
        payment.restore_state(
            amount_paid=float(data.get("amount_paid", 0.0)),
            status=data.get("status", "UNPAID"),
        )
        return payment


class CashPayment(Payment):
    def get_payment_method(self):
        return "Cash"

    def pay(self, amount):
        self.validate_payment(amount)
        change = amount - self.calculate_cost()
        self.record_payment()

        print("\nCash payment successful!")
        print(f"Cash received: ${amount:.2f}")
        print(f"Change       : ${change:.2f}")


class CardPayment(Payment):
    def get_payment_method(self):
        return "Card"

    def pay(self, amount):
        self.validate_payment(amount)
        if round(amount, 2) != self.calculate_cost():
            raise ValueError("Card payment must match the total cost!")

        self.record_payment()
        print("\nCard payment successful!")


PAYMENT_METHOD_MAP = {
    "cash": CashPayment,
    "card": CardPayment,
}
