"""Службові класи: функтор конвертації валют, власний ітератор і менеджер контексту оформлення замовлення."""
import time
from collections import deque
from typing import TYPE_CHECKING

from models import Customer, FoodProduct, Order, OrderStatus, ShoppingCart

if TYPE_CHECKING:
    from manager import StoreManager


class CurrencyConverter:
    """Функтор: переводить гривні у валюту й запам'ятовує стан між викликами."""

    HISTORY_SIZE = 5

    def __init__(self, rates: dict[str, float]):
        if not rates or any(rate <= 0 for rate in rates.values()):
            raise ValueError("Курси валют мають бути додатними числами!")
        self._rates = dict(rates)
        self._history = deque(maxlen=self.HISTORY_SIZE)
        self.calls_count = 0
        self.total_converted_uah = 0.0

    @property
    def history(self) -> list[tuple[str, float, float]]:
        return list(self._history)

    def __call__(self, amount_uah: float, currency: str) -> float:
        if currency not in self._rates:
            raise ValueError(f"Валюта {currency} не підтримується! Доступні: {', '.join(self._rates)}")
        if isinstance(amount_uah, bool) or not isinstance(amount_uah, (int, float)) or amount_uah <= 0:
            raise ValueError("Сума для конвертації має бути додатним числом!")
        result = round(amount_uah / self._rates[currency], 2)
        self.calls_count += 1
        self.total_converted_uah += amount_uah
        self._history.append((currency, amount_uah, result))
        return result


class ExpiringFoodIterator:
    """Власний ітератор: віддає лише харчові товари в наявності, що скоро псуються."""

    def __init__(self, products, within_days: int):
        if isinstance(within_days, bool) or not isinstance(within_days, int) or within_days < 0:
            raise ValueError("Кількість днів має бути цілим невід'ємним числом!")
        self._products = tuple(products)
        self._within_days = within_days
        self._index = 0

    def __iter__(self):
        return self

    def __next__(self):
        while self._index < len(self._products):
            product = self._products[self._index]
            self._index += 1
            if isinstance(product, FoodProduct) and product.stock > 0 \
                    and 0 <= product.days_left() <= self._within_days:
                return product
        raise StopIteration


class Checkout:
    """Менеджер контексту: оформлення замовлення з відкатом залишків при помилці чи тайм-ауті."""

    def __init__(self, store: "StoreManager", customer: Customer, cart: ShoppingCart,
                 timeout_seconds: float = 900):
        is_number = isinstance(timeout_seconds, (int, float)) and not isinstance(timeout_seconds, bool)
        if not is_number or timeout_seconds <= 0:
            raise ValueError("Ліміт часу має бути додатним числом секунд!")
        self._store = store
        self._customer = customer
        self._cart = cart
        self._timeout_seconds = timeout_seconds
        self._started_at = 0.0
        self._orders: list[Order] = []

    @property
    def orders(self) -> list[Order]:
        return list(self._orders)

    def __enter__(self):
        self._started_at = time.monotonic()
        return self

    def place_orders(self):
        """Створює замовлення для кожного рядка кошика та списує залишки."""
        for product, quantity in self._cart.lines():
            order = Order(self._customer, product, quantity)
            product.stock -= quantity
            self._orders.append(order)

    def _release_stock(self, status: OrderStatus):
        for order in self._orders:
            order.product.stock += order.quantity
            order.status = status

    def __exit__(self, exc_type, exc_value, traceback):
        elapsed = time.monotonic() - self._started_at
        if exc_type is not None:
            self._release_stock(OrderStatus.CANCELLED)
            print(f"[Checkout] Помилка ({exc_value}) Залишки відновлено, замовлення скасовано")
        elif elapsed > self._timeout_seconds:
            self._release_stock(OrderStatus.EXPIRED)
            print(f"[Checkout] Час вичерпано ({elapsed:.1f} с > {self._timeout_seconds} с). "
                  f"Залишки відновлено, замовлення прострочено")
        else:
            for order in self._orders:
                order.status = OrderStatus.PAID
            self._store.add_orders(self._orders)
            print(f"[Checkout] Оформлено замовлень: {len(self._orders)}")
        return False