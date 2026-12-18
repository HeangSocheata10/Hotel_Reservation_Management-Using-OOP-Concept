from abc import ABC, abstractmethod


class Room(ABC):
    """Abstract base class for all hotel rooms."""

    def __init__(self, room_number, price, is_available=True, beds=1):
        price = float(price)
        beds = int(beds)
        if price <= 0:
            raise ValueError("Price must be greater than 0.")
        if beds < 1:
            raise ValueError("Beds must be at least 1.")
        room_number = str(room_number).strip()
        if not room_number:
            raise ValueError("Room number cannot be empty.")
        self.room_number = room_number
        self.price = price
        self.is_available = bool(is_available)
        self.beds = beds

    @abstractmethod
    def get_room_type(self):
        pass

    @abstractmethod
    def get_amenities(self):
        pass

    def calculate_total(self, nights):
        """Calculate total room price for the given number of nights."""
        if nights < 1:
            raise ValueError("Nights must be at least 1.")
        return round(self.price * nights, 2)

    def to_dict(self):
        return {
            "room_number": self.room_number,
            "room_type": self.get_room_type(),
            "beds": self.beds,
            "price": self.price,
            "status": "Available" if self.is_available else "Occupied",
            "amenities": ", ".join(self.get_amenities()),
        }

    @classmethod
    def from_dict(cls, data):
        room_type = str(data.get("room_type", "Standard")).strip().lower()
        room_cls = ROOM_TYPE_MAP.get(room_type)
        if room_cls is None:
            raise ValueError(f"Unsupported room type: {data.get('room_type')}")

        status_raw = data.get("status", "Available")
        if isinstance(status_raw, bool):
            is_available = status_raw
        else:
            is_available = str(status_raw).strip().lower() in ("available", "true", "yes", "1")

        return room_cls(
            room_number=str(data["room_number"]).strip(),
            price=float(data["price"]),
            is_available=is_available,
            beds=int(data["beds"]),
        )

    def __str__(self):
        status = "Available" if self.is_available else "Occupied"
        bed_label = "1 Bed" if self.beds == 1 else f"{self.beds} Beds"
        amenities = ", ".join(self.get_amenities())
        return (
            f"Room {self.room_number} ({self.get_room_type()}) | {bed_label} | "
            f"${self.price:.2f}/night | {status} | Amenities: {amenities}"
        )


class StandardRoom(Room):
    def __init__(self, room_number, price, is_available=True, beds=1):
        super().__init__(room_number, price, is_available, beds)

    def get_room_type(self):
        return "Standard"

    def get_amenities(self):
        return ["Wi-Fi", "TV", "Air Conditioning"]


class DeluxeRoom(Room):
    def __init__(self, room_number, price, is_available=True, beds=2):
        super().__init__(room_number, price, is_available, beds)

    def get_room_type(self):
        return "Deluxe"

    def get_amenities(self):
        return ["Wi-Fi", "TV", "Air Conditioning", "Mini-Bar"]


class SuiteRoom(Room):
    def __init__(self, room_number, price, is_available=True, beds=3):
        super().__init__(room_number, price, is_available, beds)

    def get_room_type(self):
        return "Suite"

    def get_amenities(self):
        return ["Wi-Fi", "TV", "Air Conditioning", "Living Area"]


ROOM_TYPE_MAP = {
    "standard": StandardRoom,
    "deluxe": DeluxeRoom,
    "suite": SuiteRoom,
}
