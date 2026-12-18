import re
from pathlib import Path

from models.customer import Customer, Validator
from utils.excel_handler import ExcelHandler
from utils.table_formatter import print_table

DEFAULT_CUSTOMERS_FILE = Path(__file__).resolve().parent.parent / "data" / "customers.xlsx"
CUSTOMER_HEADERS = ["customer_id", "name", "id_card", "phone", "gender"]


class CustomerService:
    """Manages hotel customers with Excel persistence."""

    def __init__(self, data_file=DEFAULT_CUSTOMERS_FILE):
        self.__customers = {}
        self.__next_number = 1
        self.excel = ExcelHandler(data_file, CUSTOMER_HEADERS, sheet_name="Customers")
        self.load()

    def load(self):
        """Load customer records from the Excel file."""
        self.__customers = {}
        max_num = 0
        for row in self.excel.read_rows():
            customer = Customer.from_dict(row)
            self.__customers[customer.customer_id] = customer
            match = re.fullmatch(r"C(\d+)", customer.customer_id)
            if match:
                max_num = max(max_num, int(match.group(1)))
        self.__next_number = max_num + 1

    def save(self):
        """Persist all customer records to the Excel file."""
        records = [customer.to_dict() for customer in self.__customers.values()]
        self.excel.write_rows(records)

    def __generate_id(self):
        while f"C{self.__next_number:03d}" in self.__customers:
            self.__next_number += 1
        cid = f"C{self.__next_number:03d}"
        self.__next_number += 1
        return cid

    def __id_card_exists(self, id_card, ignore_id=None):
        return any(
            c.id_card == id_card and c.customer_id != ignore_id
            for c in self.__customers.values()
        )

    def register_customer(self, name, id_card, phone, gender):
        """Validate and register a new customer, then save to Excel."""
        if self.__id_card_exists(str(id_card).strip()):
            raise ValueError("This ID card is already registered.")
        customer = Customer(self.__generate_id(), name, id_card, phone, gender)
        self.__customers[customer.customer_id] = customer
        self.save()
        return customer

    def display_customers_table(self, customers):
        if not customers:
            print("No customers to display.")
            return
        headers = ["Customer ID", "Name", "ID Card", "Phone", "Gender"]
        rows = [
            [c.customer_id, c.name, c.id_card, c.phone, c.gender]
            for c in customers
        ]
        print_table(headers, rows)

    def display_all_customers(self):
        if not self.__customers:
            print("No customers registered yet.")
            return
        print("\n\t\t=== Customer List ===")
        self.display_customers_table(list(self.__customers.values()))

    def display_customer(self, customer_id):
        customer = self.get_customer(customer_id)
        print(customer if customer else "Customer not found.")

    def get_customer(self, customer_id):
        """Fetch a customer by ID (case-insensitive)."""
        return self.__customers.get(str(customer_id).strip().upper())

    def search_customers(self, keyword):
        """Search by customer ID, name, ID card, or phone."""
        keyword = str(keyword).strip().lower()
        if not keyword:
            return []
        return [
            c for c in self.__customers.values()
            if keyword in c.customer_id.lower()
            or keyword in c.name.lower()
            or keyword in c.id_card
            or keyword in c.phone
        ]

    def update_customer(self, customer_id, name=None, id_card=None, phone=None, gender=None):
        """Update provided customer fields and save to Excel."""
        customer = self.get_customer(customer_id)
        if customer is None:
            raise ValueError("Customer not found.")

        if name is not None and not Validator.validate_name(name):
            raise ValueError("Invalid name.")
        if id_card is not None:
            if not Validator.validate_id_card(id_card):
                raise ValueError("Invalid ID card.")
            if self.__id_card_exists(str(id_card).strip(), ignore_id=customer.customer_id):
                raise ValueError("This ID card is already registered.")
        if phone is not None and not Validator.validate_phone(phone):
            raise ValueError("Invalid phone.")
        if gender is not None and not Validator.validate_gender(gender):
            raise ValueError("Invalid gender.")

        if name is not None:
            customer.name = name
        if id_card is not None:
            customer.id_card = id_card
        if phone is not None:
            customer.phone = phone
        if gender is not None:
            customer.gender = gender

        self.save()
        return customer

    def delete_customer(self, customer_id):
        """Delete a customer by ID and save to Excel."""
        customer = self.get_customer(customer_id)
        if customer is None:
            raise ValueError("Customer not found.")
        del self.__customers[customer.customer_id]
        self.save()
        return customer

    @staticmethod
    def validate_customer_info(name, id_card, phone, gender):
        """Return a list of validation error messages."""
        errors = []
        if not Validator.validate_name(name):
            errors.append("Name must contain letters and spaces only.")
        if not Validator.validate_id_card(id_card):
            errors.append("ID card must be 9-12 digits.")
        if not Validator.validate_phone(phone):
            errors.append("Phone must start with 0 and have 9-10 digits.")
        if not Validator.validate_gender(gender):
            errors.append("Gender must be Male or Female.")
        return errors

    def count(self):
        return len(self.__customers)
