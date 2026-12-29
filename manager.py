"""Клас-менеджер магазину: колекції товарів і замовлень та операції керування ними."""
from dataclasses import dataclass
from pathlib import Path

from config import StoreConfig, load_config
from exceptions import DuplicateProductError, OrderNotFoundError, ProductNotFoundError
from models import (Clothing, Customer, EditableField, Electronics, FoodProduct, Order,
                    OrderStatus, Product, ProductCategory, ShoppingCart)
from services import Checkout, CurrencyConverter, ExpiringFoodIterator
from storage import load_state, save_state, write_csv


@dataclass(frozen=True)
class StoreStatistics:
    """Підсумкові показники магазину для аналітичного звіту."""

    products_count: int
    units_in_stock: int
    stock_value: float
    orders_count: int
    revenue: float
    orders_by_status: dict


class StoreManager:
    """Композиція: менеджер володіє списками товарів і замовлень та конвертером валют."""

    REVENUE_STATUSES = (OrderStatus.PAID, OrderStatus.SHIPPED)

    def __init__(self, config_path: str | Path):
        self._base_dir = Path(config_path).resolve().parent
        self._config = load_config(Path(config_path))
        Product.MAX_PRICE = self._config.max_price
        self._products: list[Product] = []
        self._orders: list[Order] = []
        self._converter = CurrencyConverter(self._config.exchange_rates)

    @property
    def config(self) -> StoreConfig:
        return self._config

    @property
    def converter(self) -> CurrencyConverter:
        return self._converter

    @property
    def products(self) -> list[Product]:
        return list(self._products)

    @property
    def orders(self) -> list[Order]:
        return list(self._orders)

    def _resolve(self, path: str | Path) -> Path:
        return self._base_dir / path

    def _relative(self, path: Path) -> Path:
        try:
            return path.relative_to(self._base_dir)
        except ValueError:
            return path

    def add_product(self, product: Product):
        """Додає товар до каталогу, забороняючи чужі типи та дублікати артикулів."""
        if not isinstance(product, Product):
            raise TypeError("Менеджер приймає лише об'єкти типу Product!")
        if any(item.sku.lower() == product.sku.lower() for item in self._products):
            raise DuplicateProductError(product.sku)
        self._products.append(product)

    def create_product(self, category: ProductCategory, sku: str, name: str, price: float,
                       stock: int, extra) -> Product:
        """Створює товар потрібного класу за категорією й додає його до каталогу."""
        match category:
            case ProductCategory.ELECTRONICS:
                product = Electronics(sku, name, price, stock, extra)
            case ProductCategory.CLOTHING:
                product = Clothing(sku, name, price, stock, extra)
            case ProductCategory.FOOD:
                product = FoodProduct(sku, name, price, stock, extra)
            case _:
                raise ValueError("Для цієї категорії створення товару не підтримується!")
        self.add_product(product)
        return product

    def __getitem__(self, sku: str) -> Product:
        key = sku.strip().lower()
        for product in self._products:
            if product.sku.lower() == key:
                return product
        raise ProductNotFoundError(sku)

    def update_product(self, sku: str, field: EditableField, value) -> Product:
        """Змінює одне поле товару; перевірку значення виконує сеттер."""
        product = self[sku]
        if field is EditableField.SKU:
            new_sku = str(value).strip().lower()
            if any(item is not product and item.sku.lower() == new_sku for item in self._products):
                raise DuplicateProductError(str(value).strip())
        setattr(product, field.attribute, value)
        return product

    def remove_product(self, sku: str) -> Product:
        """Видаляє товар із каталогу й повертає його."""
        product = self[sku]
        self._products.remove(product)
        return product

    def __iter__(self):
        in_stock = [product for product in self._products if product.stock > 0]
        return iter(sorted(in_stock))

    def low_stock(self, threshold: int):
        """Генератор: ліниво віддає товари із залишком нижче заданого рівня."""
        for product in self._products:
            if product.stock < threshold:
                yield product

    def expiring_food(self, within_days: int) -> ExpiringFoodIterator:
        return ExpiringFoodIterator(self._products, within_days)

    def product_pages(self, page_size: int):
        """Повертає генератор сторінок каталогу після перевірки розміру сторінки."""
        if isinstance(page_size, bool) or not isinstance(page_size, int) or page_size < 1:
            raise ValueError("Розмір сторінки має бути цілим числом не менше 1!")
        return self._paginate(page_size)

    def _paginate(self, page_size: int):
        pages = range(0, len(self._products), page_size)
        for page_number, start in enumerate(pages, 1):
            print(f"[Генератор] Формується сторінка {page_number}")
            yield self._products[start:start + page_size]

    def price_in(self, sku: str, currency: str) -> float:
        """Переводить кінцеву ціну товару у валюту через функтор."""
        return self._converter(self[sku].final_price(), currency)

    def place_order(self, customer: Customer, sku: str, quantity: int) -> list[Order]:
        """Оформлює замовлення в контексті транзакції з відкатом залишків при помилці."""
        cart = ShoppingCart()
        cart.add(self[sku], quantity)
        with Checkout(self, customer, cart) as checkout:
            checkout.place_orders()
        return checkout.orders

    def add_orders(self, orders: list[Order]):
        self._orders.extend(orders)

    def change_order_status(self, order_id: str, new_status: OrderStatus) -> Order:
        """Змінює статус замовлення; скасування повертає товар на склад."""
        order = next((item for item in self._orders if item.order_id == order_id), None)
        if order is None:
            raise OrderNotFoundError(order_id)
        order.change_status(new_status)
        if new_status is OrderStatus.CANCELLED:
            order.product.stock += order.quantity
        return order

    def statistics(self) -> StoreStatistics:
        """Обчислює підсумкові показники каталогу та продажів."""
        by_status = {status: 0 for status in OrderStatus}
        for order in self._orders:
            by_status[order.status] += 1
        revenue = sum(order.total for order in self._orders if order.status in self.REVENUE_STATUSES)
        return StoreStatistics(
            products_count=len(self._products),
            units_in_stock=sum(product.stock for product in self._products),
            stock_value=sum(product.final_price() * product.stock for product in self._products),
            orders_count=len(self._orders),
            revenue=revenue,
            orders_by_status=by_status,
        )

    def report_path(self, file_name: str) -> Path:
        return self._resolve(self._config.reports_dir) / file_name

    def save_backup(self) -> Path:
        """Зберігає повний стан системи в pickle-файл і повертає шлях до нього."""
        target = self._resolve(self._config.backup_path)
        save_state(target, self._products, self._orders)
        return self._relative(target)

    def load_backup(self) -> bool:
        """Відновлює стан із резервної копії; повертає False, якщо файлу немає."""
        try:
            products, orders = load_state(self._resolve(self._config.backup_path))
        except FileNotFoundError:
            return False
        self._products = products
        self._orders = orders
        Order.sync_counter(orders)
        return True

    def _sales_rows(self):
        for order in self._orders:
            yield [
                order.order_id,
                order.created_at.strftime("%Y-%m-%d %H:%M"),
                order.customer.username,
                order.product.sku,
                order.product.name,
                order.product.category.value,
                order.quantity,
                f"{order.product.final_price():.2f}",
                f"{order.total:.2f}",
                order.status.value,
            ]

    def _catalog_rows(self):
        for product in self._products:
            yield [
                product.sku,
                product.name,
                type(product).__name__,
                product.category.value,
                f"{product.price:.2f}",
                f"{product.discount_rate() * 100:.0f}%",
                f"{product.final_price():.2f}",
                product.stock,
                product.details(),
            ]

    def export_sales_csv(self) -> Path:
        """Експортує звіт про продажі у CSV."""
        target = self.report_path("sales_report.csv")
        write_csv(target, ["Замовлення", "Дата", "Покупець", "Артикул", "Товар", "Категорія",
                           "Кількість", "Ціна за од., грн", "Сума, грн", "Статус"], self._sales_rows())
        return self._relative(target)

    def export_catalog_csv(self) -> Path:
        """Експортує каталог товарів у CSV."""
        target = self.report_path("catalog_report.csv")
        write_csv(target, ["Артикул", "Назва", "Клас", "Категорія", "Ціна, грн", "Знижка",
                           "Кінцева ціна, грн", "Залишок", "Особливість"], self._catalog_rows())
        return self._relative(target)