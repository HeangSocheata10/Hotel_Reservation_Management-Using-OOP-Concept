from pathlib import Path

from models.room import Room
from utils.excel_handler import ExcelHandler
from utils.table_formatter import print_table

DEFAULT_ROOMS_FILE = Path(__file__).resolve().parent.parent / "data" / "rooms.xlsx"
ROOM_HEADERS = ["room_number", "room_type", "beds", "price", "status", "amenities"]


class RoomService:
    """Manages hotel rooms with Excel persistence."""

    def __init__(self, data_file=DEFAULT_ROOMS_FILE):
        self.rooms = []
        self.excel = ExcelHandler(data_file, ROOM_HEADERS, sheet_name="Rooms")
        self.load()

    def load(self):
        """Load room records from the Excel file."""
        self.rooms = [Room.from_dict(row) for row in self.excel.read_rows()]

    def save(self):
        """Persist all room records to the Excel file."""
        records = [room.to_dict() for room in self.rooms]
        self.excel.write_rows(records)

    def find_room(self, room_number):
        target = str(room_number).strip().lower()
        for room in self.rooms:
            if room.room_number.lower() == target:
                return room
        return None

    def is_duplicate_room(self, room_number):
        """Check whether a room number already exists."""
        return self.find_room(room_number) is not None

    def add_room(self, room):
        if not isinstance(room, Room):
            print("Invalid object. Must be a Room.")
            return False
        if self.is_duplicate_room(room.room_number):
            existing = self.find_room(room.room_number)
            print(
                f"Room {room.room_number} already exists ({existing.get_room_type()}). "
                "Duplicate room ID is not allowed."
            )
            return False
        self.rooms.append(room)
        self.save()
        print(f"Room {room.room_number} added successfully.")
        return True

    def display_rooms_table(self, rooms, reserved_rooms=None):
        if not rooms:
            print("No rooms to display.")
            return

        reserved_set = {r.lower() for r in reserved_rooms} if reserved_rooms else set()
        headers = ["Room ID", "Type", "Beds", "Price / Night", "Status", "Amenities"]
        rows = []
        for room in rooms:
            if not room.is_available:
                status = "Occupied"
            elif room.room_number.lower() in reserved_set:
                status = "Reserved"
            else:
                status = "Available"
            amenities = ", ".join(room.get_amenities())
            rows.append([
                room.room_number,
                room.get_room_type(),
                str(room.beds),
                f"${room.price:.2f}",
                status,
                amenities,
            ])

        print_table(headers, rows, right_align=(2, 3))

    def display_all_rooms(self, reserved_rooms=None):
        if not self.rooms:
            print("No rooms in the system.")
            return
        self.display_rooms_table(self.rooms, reserved_rooms=reserved_rooms)

    def update_room(self, room_number, new_price=None, new_available=None, new_beds=None):
        room = self.find_room(room_number)
        if room is None:
            print(f"Room {room_number} not found.")
            return False

        if new_price is not None:
            if new_price <= 0:
                print("Price must be greater than 0.")
                return False
            room.price = float(new_price)

        if new_available is not None:
            room.is_available = bool(new_available)

        if new_beds is not None:
            if new_beds < 1:
                print("Beds must be at least 1.")
                return False
            room.beds = int(new_beds)

        self.save()
        print(f"Room {room.room_number} updated.")
        return True

    def delete_room(self, room_number):
        room = self.find_room(room_number)
        if room is None:
            print(f"Room {room_number} not found.")
            return False
        self.rooms.remove(room)
        self.save()
        print(f"Room {room.room_number} deleted.")
        return True

    def check_availability(self, room_number=None, reserved_rooms=None):
        reserved_set = {r.lower() for r in reserved_rooms} if reserved_rooms else set()
        if room_number is not None:
            room = self.find_room(room_number)
            if room is None:
                print(f"Room {room_number} not found.")
                return None
            return room.is_available and room.room_number.lower() not in reserved_set

        return [
            room for room in self.rooms
            if room.is_available and room.room_number.lower() not in reserved_set
        ]

    def sort_rooms_by_price(self, descending=False):
        return sorted(self.rooms, key=lambda room: room.price, reverse=descending)
