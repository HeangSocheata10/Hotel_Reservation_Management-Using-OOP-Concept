import re



class Validator:
    """Static validation rules for customer information."""

    @staticmethod
    def validate_name(name):
        if not isinstance(name, str):
            return False
        name = name.strip()
        # Letters and spaces only, at least 2 characters
        return bool(re.fullmatch(r"[A-Za-z]+(?: [A-Za-z]+)*", name)) and len(name) >= 2

    @staticmethod
    def validate_id_card(id_card):
        if id_card is None or isinstance(id_card, bool):
            return False
        # Digits only, 9 to 12 characters
        return bool(re.fullmatch(r"\d{9,12}", str(id_card).strip()))

    @staticmethod
    def validate_phone(phone):
        if phone is None or isinstance(phone, bool):
            return False
        return bool(re.fullmatch(r"0\d{8,9}", str(phone).strip()))

    @staticmethod
    def validate_gender(gender):
        if not isinstance(gender, str):
            return False
        return gender.strip().lower() in ("male", "female", "m", "f")


class Person:
    """Parent class representing basic personal information."""

    def __init__(self, name, id_card, phone, gender):
        self.name = name
        self.id_card = id_card
        self.phone = phone
        self.gender = gender

    @property
    def name(self):
        return self.__name

    @name.setter
    def name(self, value):
        if not Validator.validate_name(value):
            raise ValueError("Invalid name: use letters and spaces only (min 2 chars).")
        self.__name = value.strip().title()

    @property
    def id_card(self):
        return self.__id_card

    @id_card.setter
    def id_card(self, value):
        if not Validator.validate_id_card(value):
            raise ValueError("Invalid ID card: must be 9-12 digits.")
        self.__id_card = str(value).strip()

    @property
    def phone(self):
        return self.__phone

    @phone.setter
    def phone(self, value):
        if not Validator.validate_phone(value):
            raise ValueError("Invalid phone: must start with 0 and have 9-10 digits.")
        self.__phone = str(value).strip()

    @property
    def gender(self):
        return self.__gender

    @gender.setter
    def gender(self, value):
        if not Validator.validate_gender(value):
            raise ValueError("Invalid gender: use Male or Female.")
        self.__gender = "Male" if str(value).strip().lower() in ("male", "m") else "Female"

    def get_info(self):
        return (
            f"Name: {self.name} | ID Card: {self.id_card} | "
            f"Phone: {self.phone} | Gender: {self.gender}"
        )

    def __str__(self):
        return self.get_info()


class Customer(Person):
    """Child class representing a hotel customer."""

    def __init__(self, customer_id, name, id_card, phone, gender):
        super().__init__(name, id_card, phone, gender)
        cid = str(customer_id).strip().upper()
        if not cid:
            raise ValueError("Customer ID cannot be empty.")
        self.__customer_id = cid

    @property
    def customer_id(self):
        return self.__customer_id

    def get_info(self):
        return f"Customer ID: {self.customer_id} | " + super().get_info()

    def to_dict(self):
        return {
            "customer_id": self.customer_id,
            "name": self.name,
            "id_card": self.id_card,
            "phone": self.phone,
            "gender": self.gender,
        }

    @classmethod
    def from_dict(cls, data):
        return cls(
            customer_id=data["customer_id"],
            name=data["name"],
            id_card=data["id_card"],
            phone=data["phone"],
            gender=data["gender"],
        )
