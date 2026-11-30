import enum

class UserRole(enum.StrEnum):
    admin = "admin"
    customer = "customer"


class OrderStatus(enum.StrEnum):
    PENDING = "Pending"
    COMPLETED = "Completed"
    CANCELLED = "Cancelled"

class MenuCategory(enum.StrEnum):
    RICE = "Rice"
    SWALLOW = "Swallow"
    SOUP = "Soup"
    GRILLS = "Grills"
    DRINKS = "Drinks"
    SNACKS = "Snacks"
    OTHERS = "Others"