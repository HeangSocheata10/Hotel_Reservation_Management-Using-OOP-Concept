from pathlib import Path

from models.payment import Payment
from utils.excel_handler import ExcelHandler
from utils.table_formatter import print_table

DEFAULT_PAYMENTS_FILE = Path(__file__).resolve().parent.parent / "data" / "payments.xlsx"
PAYMENT_HEADERS = [
    "payment_id",
    "reservation_id",
    "customer_name",
    "room_number",
    "check_in",
    "check_out",
    "total_nights",
    "price_per_night",
    "total_cost",
    "payment_method",
    "amount_paid",
    "status",
]


class PaymentService:
    """Manages hotel reservation payments with Excel persistence."""

    def __init__(self, data_file=DEFAULT_PAYMENTS_FILE):
        self.__payments = []
        self.excel = ExcelHandler(data_file, PAYMENT_HEADERS, sheet_name="Payments")
        self.load()

    def load(self):
        """Load payment records from the Excel file."""
        self.__payments = [Payment.from_dict(row) for row in self.excel.read_rows()]

    def save(self):
        """Persist all payment records to the Excel file."""
        self.excel.write_rows(self.get_payment_records())

    def make_payment(self, payment, amount):
        for existing in self.__payments:
            if existing.reservation_id == payment.reservation_id:
                raise ValueError("Reservation is already paid!")
            if existing.payment_id == payment.payment_id:
                raise ValueError("Duplicate payment ID!")

        payment.pay(amount)
        self.__payments.append(payment)
        self.save()

    def display_payments_table(self, payments):
        if not payments:
            print("No payment records found!")
            return
        headers = [
            "Payment ID",
            "Reservation ID",
            "Customer Name",
            "Room",
            "Check-In",
            "Check-Out",
            "Nights",
            "Price / Night",
            "Total Cost",
            "Method",
            "Amount Paid",
            "Status",
        ]
        rows = [
            [
                p.payment_id,
                p.reservation_id,
                p.customer_name,
                p.room_number,
                p.check_in.strftime("%Y-%m-%d"),
                p.check_out.strftime("%Y-%m-%d"),
                str(p.calculate_nights()),
                f"${p.price_per_night:.2f}",
                f"${p.calculate_cost():.2f}",
                p.get_payment_method(),
                f"${p.amount_paid:.2f}",
                p.status,
            ]
            for p in payments
        ]
        print_table(headers, rows, right_align=(6, 7, 8, 10))

    def display_payments(self):
        if not self.__payments:
            print("No payment records found!")
            return
        self.display_payments_table(self.__payments)

    def search_payment(self, payment_id):
        target = str(payment_id).strip().upper()
        for payment in self.__payments:
            if payment.payment_id == target or payment.reservation_id == target:
                return payment
        return None

    def find_by_reservation(self, reservation_id):
        target = str(reservation_id).strip().upper()
        for payment in self.__payments:
            if payment.reservation_id == target:
                return payment
        return None

    def update_payment_dates(self, reservation_id, check_in, check_out, additional_paid=0.0):
        """Sync payment dates and total paid after a reservation date change."""
        payment = self.find_by_reservation(reservation_id)
        if payment is None:
            return None
        payment.check_in = check_in
        payment.check_out = check_out
        new_paid = round(payment.amount_paid + float(additional_paid), 2)
        payment.restore_state(new_paid, "PAID")
        self.save()
        return payment

    def is_paid(self, reservation_id):
        target = str(reservation_id).strip().upper()
        for payment in self.__payments:
            if payment.reservation_id == target:
                return True
        return False

    def get_payment_records(self):
        return [payment.to_dict() for payment in self.__payments]
