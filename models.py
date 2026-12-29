"""Моделі предметної області: перелічення, сутності товарів, кошик і замовлення."""
import itertools
from dataclasses import dataclass
from datetime import date, datetime
from enum import Enum

from exceptions import InsufficientStockError


class ProductCategory(Enum):
    """Категорія товару."""

    ELECTRONICS = "Електроніка"
    CLOTHING = "Одяг"
    FOOD = "Продукти харчування"
    OTHER = "Інше"


class ClothingSize(Enum):
    """Допустимі розміри одягу."""

    XS = "XS"
    S = "S"
    M = "M"
    L = "L"
    XL = "XL"


class OrderStatus(Enum):
    """Статус замовлення."""

    NEW = "Нове"
    PAID = "Оплачене"
    SHIPPED = "Відправлене"
    CANCELLED = "Скасоване"
    EXPIRED = "Прострочене"

    def can_change_to(self, new_status: "OrderStatus") -> bool:
        """Перевіряє, чи дозволений перехід від поточного статусу до нового."""
        transitions = {
            OrderStatus.NEW: (OrderStatus.PAID, OrderStatus.CANCELLED),
            OrderStatus.PAID: (OrderStatus.SHIPPED, OrderStatus.CANCELLED),
        }
        return new_status in transitions.get(self, ())


class EditableField(Enum):
    """Поля товару, які дозволено змінювати після створення."""

    SKU = ("sku", "Артикул")
    NAME = ("name", "Назву")
    PRICE = ("price", "Ціну")
    STOCK = ("stock", "Залишок")

    def __init__(self, attribute: str, label: str):
        self.attribute = attribute
        self.label = label


@dataclass
class Customer:
    """Покупець інтернет-магазину."""

    username: str
    email: str
    city: str


class Product:
    """Базовий товар із захищеним станом та валідацією даних."""

    MAX_PRICE = 1_000_000

    def __init__(self, sku: str, name: str, price: float, stock: int,
                 category: ProductCategory = ProductCategory.OTHER):
        self.sku = sku
        self.name = name
        self.price = price
        self.stock = stock
        self.category = category

    @property
    def sku(self) -> str:
        return self._sku

    @sku.setter
    def sku(self, value: str):
        if not isinstance(value, str) or len(value.strip()) < 3:
            raise ValueError("Артикул має містити щонайменше 3 символи!")
        self._sku = value.strip()

    @property
    def name(self) -> str:
        return self._name

    @name.setter
    def name(self, value: str):
        if not isinstance(value, str) or len(value.strip()) < 3:
            raise ValueError("Назва товару має містити щонайменше 3 символи!")
        self._name = value.strip()

    @property
    def price(self) -> float:
        return self._price

    @price.setter
    def price(self, value: float):
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ValueError("Ціна товару має бути числом!")
        if not 0 < value <= self.MAX_PRICE:
            limit = f"{self.MAX_PRICE:_.0f}".replace("_", " ")
            raise ValueError(f"Ціна товару має бути в межах від 0 (не включно) до {limit} грн!")
        self._price = float(value)

    @property
    def stock(self) -> int:
        return self._stock

    @stock.setter
    def stock(self, value: int):
        if isinstance(value, bool) or not isinstance(value, int):
            raise ValueError("Кількість на складі має бути цілим числом!")
        if value < 0:
            raise ValueError("Кількість на складі не може бути від'ємною!")
        self._stock = value

    @property
    def category(self) -> ProductCategory:
        return self._category

    @category.setter
    def category(self, value: ProductCategory):
        if not isinstance(value, ProductCategory):
            raise ValueError("Категорія має бути елементом ProductCategory!")
        self._category = value

    def discount_rate(self) -> float:
        """Повертає частку знижки; нащадки перевизначають її за власними правилами."""
        return 0.0

    def final_price(self) -> float:
        """Повертає ціну з урахуванням поліморфної знижки."""
        return round(self.price * (1 - self.discount_rate()), 2)

    def details(self) -> str:
        """Повертає текст зі специфічними полями нащадка."""
        return ""

    def get_info(self) -> str:
        """Формує рядок з основною інформацією про товар."""
        info = (
            f"[{self.sku}] {self.name} | {self.category.value} | "
            f"{self.price:.2f} -> {self.final_price():.2f} грн | Залишок: {self.stock}"
        )
        details = self.details()
        return f"{info} | {details}" if details else info

    def _repr_arguments(self) -> str:
        return f"sku={self.sku!r}, name={self.name!r}, price={self.price!r}, stock={self.stock!r}"

    def __str__(self) -> str:
        return self.get_info()

    def __repr__(self) -> str:
        return f"{type(self).__name__}({self._repr_arguments()})"

    def __eq__(self, other):
        if not isinstance(other, Product):
            return NotImplemented
        return self.sku == other.sku and self.final_price() == other.final_price()

    def __hash__(self) -> int:
        return hash(self.sku)

    def __lt__(self, other):
        if not isinstance(other, Product):
            return NotImplemented
        return self.final_price() < other.final_price()


class Electronics(Product):
    """Електроніка: знижка 10 %, наявна гарантія."""

    MAX_WARRANTY_MONTHS = 60

    def __init__(self, sku: str, name: str, price: float, stock: int, warranty_months: int):
        super().__init__(sku, name, price, stock, ProductCategory.ELECTRONICS)
        self.warranty_months = warranty_months

    @property
    def warranty_months(self) -> int:
        return self._warranty_months

    @warranty_months.setter
    def warranty_months(self, value: int):
        if isinstance(value, bool) or not isinstance(value, int):
            raise ValueError("Гарантійний строк має бути цілим числом місяців!")
        if not 0 <= value <= self.MAX_WARRANTY_MONTHS:
            raise ValueError(f"Гарантійний строк має бути від 0 до {self.MAX_WARRANTY_MONTHS} місяців!")
        self._warranty_months = value

    def discount_rate(self) -> float:
        return 0.10

    def details(self) -> str:
        return f"Гарантія: {self.warranty_months} міс."

    def _repr_arguments(self) -> str:
        return f"{super()._repr_arguments()}, warranty_months={self.warranty_months!r}"


class Clothing(Product):
    """Одяг: знижка 20 %, розмір із переліку ClothingSize."""

    def __init__(self, sku: str, name: str, price: float, stock: int, size: ClothingSize):
        super().__init__(sku, name, price, stock, ProductCategory.CLOTHING)
        self.size = size

    @property
    def size(self) -> ClothingSize:
        return self._size

    @size.setter
    def size(self, value: ClothingSize):
        if not isinstance(value, ClothingSize):
            allowed = ", ".join(item.value for item in ClothingSize)
            raise ValueError(f"Розмір має бути одним із: {allowed}!")
        self._size = value

    def discount_rate(self) -> float:
        return 0.20

    def details(self) -> str:
        return f"Розмір: {self.size.value}"

    def _repr_arguments(self) -> str:
        return f"{super()._repr_arguments()}, size=ClothingSize.{self.size.name}"


class FoodProduct(Product):
    """Харчовий товар: знижка 30 %, якщо до кінця терміну придатності лишилось мало днів."""

    EXPIRING_SOON_DAYS = 3

    def __init__(self, sku: str, name: str, price: float, stock: int, expiry_date: date):
        super().__init__(sku, name, price, stock, ProductCategory.FOOD)
        self.expiry_date = expiry_date

    @property
    def expiry_date(self) -> date:
        return self._expiry_date

    @expiry_date.setter
    def expiry_date(self, value: date):
        if not isinstance(value, date) or value < date.today():
            raise ValueError("Термін придатності не може бути в минулому!")
        self._expiry_date = value

    def days_left(self) -> int:
        """Повертає кількість днів до кінця терміну придатності."""
        return (self.expiry_date - date.today()).days

    def discount_rate(self) -> float:
        return 0.30 if self.days_left() <= self.EXPIRING_SOON_DAYS else 0.0

    def details(self) -> str:
        return f"Придатний до: {self.expiry_date:%Y-%m-%d}"

    def _repr_arguments(self) -> str:
        expiry = self.expiry_date
        return f"{super()._repr_arguments()}, expiry_date=date({expiry.year}, {expiry.month}, {expiry.day})"


class ShoppingCart:
    """Кошик: зберігає посилання на товари та їхню кількість."""

    def __init__(self):
        self._lines: dict[str, tuple[Product, int]] = {}

    def add(self, product: Product, quantity: int):
        """Додає товар до кошика; повторне додавання збільшує кількість."""
        if not isinstance(product, Product):
            raise TypeError("До кошика можна додати лише об'єкти типу Product!")
        if isinstance(quantity, bool) or not isinstance(quantity, int) or quantity < 1:
            raise ValueError("Кількість у кошику має бути цілим числом не менше 1!")
        _, current = self._lines.get(product.sku, (product, 0))
        self._lines[product.sku] = (product, current + quantity)

    def lines(self) -> list[tuple[Product, int]]:
        """Повертає рядки кошика як пари (товар, кількість)."""
        return list(self._lines.values())

    @property
    def total(self) -> float:
        return sum(product.final_price() * quantity for product, quantity in self._lines.values())


class Order:
    """Замовлення одного товару покупцем із контрольованим життєвим циклом статусів."""

    MAX_QUANTITY = 10
    _id_counter = itertools.count(1)

    def __init__(self, customer: Customer, product: Product, quantity: int):
        self.customer = customer
        self.product = product
        self.quantity = quantity
        self._status = OrderStatus.NEW
        self.created_at = datetime.now()
        self.order_id = f"ORD-{next(Order._id_counter):03d}"

    @classmethod
    def sync_counter(cls, orders: list["Order"]):
        """Продовжує нумерацію після відновлення замовлень із резервної копії."""
        last_number = max((int(order.order_id.split("-")[1]) for order in orders), default=0)
        cls._id_counter = itertools.count(last_number + 1)

    @property
    def quantity(self) -> int:
        return self._quantity

    @quantity.setter
    def quantity(self, value: int):
        if isinstance(value, bool) or not isinstance(value, int):
            raise ValueError("Кількість у замовленні має бути цілим числом!")
        if not 1 <= value <= self.MAX_QUANTITY:
            raise ValueError(f"Кількість у замовленні має бути від 1 до {self.MAX_QUANTITY}!")
        if value > self.product.stock:
            raise InsufficientStockError(self.product.stock)
        self._quantity = value

    @property
    def status(self) -> OrderStatus:
        return self._status

    @status.setter
    def status(self, value: OrderStatus):
        if not isinstance(value, OrderStatus):
            raise ValueError("Статус має бути елементом OrderStatus!")
        self._status = value

    def change_status(self, new_status: OrderStatus):
        """Змінює статус за правилами дозволених переходів."""
        if not isinstance(new_status, OrderStatus):
            raise ValueError("Статус має бути елементом OrderStatus!")
        if not self._status.can_change_to(new_status):
            raise ValueError(f"Неможливо змінити статус «{self._status.value}» на «{new_status.value}»!")
        self._status = new_status

    @property
    def total(self) -> float:
        return self.product.final_price() * self._quantity

    def __str__(self) -> str:
        return (f"{self.order_id} | {self.customer.username} | {self.product.name} x{self.quantity} | "
                f"{self.total:.2f} грн | {self.status.value}")

    def __repr__(self) -> str:
        return (f"Order(order_id={self.order_id!r}, sku={self.product.sku!r}, "
                f"quantity={self.quantity!r}, status={self.status})")