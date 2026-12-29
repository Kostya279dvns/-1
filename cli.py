"""Консольний інтерфейс: меню, зчитування й перевірка введення та виклик методів менеджера."""
from datetime import datetime
from enum import Enum

from manager import StoreManager
from models import ClothingSize, Customer, EditableField, OrderStatus, ProductCategory

CREATABLE_CATEGORIES = (ProductCategory.ELECTRONICS, ProductCategory.CLOTHING, ProductCategory.FOOD)


class MenuCommand(Enum):
    """Команди головного меню: код, який вводить користувач, і підпис пункту."""

    SHOW_ALL = ("1", "Показати всі товари")
    ADD_PRODUCT = ("2", "Додати товар")
    FIND_PRODUCT = ("3", "Знайти товар за артикулом")
    EDIT_PRODUCT = ("4", "Редагувати товар")
    REMOVE_PRODUCT = ("5", "Видалити товар")
    SHOW_BY_PRICE = ("6", "Товари в наявності за зростанням ціни")
    PLACE_ORDER = ("7", "Оформити замовлення")
    SHOW_ORDERS = ("8", "Показати замовлення")
    CHANGE_STATUS = ("9", "Змінити статус замовлення")
    LOW_STOCK = ("10", "Товари з малим залишком")
    EXPIRING = ("11", "Харчові товари, що скоро псуються")
    SHOW_PAGES = ("12", "Каталог сторінками")
    CONVERT = ("13", "Конвертувати ціну товару у валюту")
    STATISTICS = ("14", "Статистика магазину")
    SAVE = ("15", "Зберегти стан системи (pickle)")
    LOAD = ("16", "Завантажити стан системи (pickle)")
    EXPORT = ("17", "Експортувати звіти (CSV)")
    EXIT = ("0", "Вихід із програми")

    def __init__(self, code: str, title: str):
        self.code = code
        self.title = title

    @classmethod
    def parse(cls, code: str):
        """Повертає команду за введеним кодом або None, якщо такої команди немає."""
        return next((command for command in cls if command.code == code), None)


def read_text(prompt: str) -> str:
    value = input(prompt).strip()
    if not value:
        raise ValueError("Поле не може бути порожнім!")
    return value


def read_number(prompt: str, kind: type):
    raw = read_text(prompt).replace(",", ".")
    try:
        return kind(raw)
    except ValueError:
        label = "цілим числом" if kind is int else "числом"
        raise ValueError(f"«{raw}» не є {label}!") from None


def read_date(prompt: str):
    raw = read_text(prompt)
    try:
        return datetime.strptime(raw, "%Y-%m-%d").date()
    except ValueError:
        raise ValueError(f"«{raw}» не відповідає формату РРРР-ММ-ДД!") from None


def read_size() -> ClothingSize:
    raw = read_text("Розмір (XS, S, M, L, XL): ").upper()
    try:
        return ClothingSize(raw)
    except ValueError:
        allowed = ", ".join(size.value for size in ClothingSize)
        raise ValueError(f"Розмір має бути одним із: {allowed}!") from None


def choose(title: str, options: tuple, label):
    """Показує нумерований список варіантів і повертає обраний елемент."""
    print(title)
    for number, option in enumerate(options, 1):
        print(f"  {number}. {label(option)}")
    index = read_number("Ваш вибір: ", int)
    if not 1 <= index <= len(options):
        raise ValueError(f"Оберіть число від 1 до {len(options)}!")
    return options[index - 1]


def read_extra(category: ProductCategory):
    match category:
        case ProductCategory.ELECTRONICS:
            return read_number("Гарантія, міс.: ", int)
        case ProductCategory.CLOTHING:
            return read_size()
        case ProductCategory.FOOD:
            return read_date("Придатний до (РРРР-ММ-ДД): ")
        case _:
            raise ValueError("Для цієї категорії створення товару не підтримується!")


def show_menu(store_name: str):
    line = "=" * 46
    print(f"\n{line}\n ГОЛОВНЕ МЕНЮ: {store_name}\n{line}")
    for command in MenuCommand:
        print(f"{command.code}. {command.title}")
    print(line)


def show_catalog(store: StoreManager):
    if not store.products:
        print("[Info] Каталог порожній.")
        return
    print("\n--- Усі товари (у порядку додавання) ---")
    for product in store.products:
        print(product)


def add_product(store: StoreManager):
    category = choose("Категорія товару:", CREATABLE_CATEGORIES, lambda item: item.value)
    sku = read_text("Артикул: ")
    name = read_text("Назва: ")
    price = read_number("Ціна, грн: ", float)
    stock = read_number("Залишок на складі: ", int)
    product = store.create_product(category, sku, name, price, stock, read_extra(category))
    print(f"Додано: {product}")


def find_product(store: StoreManager):
    product = store[read_text("Артикул: ")]
    print(product)
    print(repr(product))


def edit_product(store: StoreManager):
    sku = read_text("Артикул товару: ")
    print(f"Поточний стан: {store[sku]}")
    field = choose("Що змінити:", tuple(EditableField), lambda item: item.label)
    match field:
        case EditableField.SKU:
            value = read_text("Новий артикул: ")
        case EditableField.NAME:
            value = read_text("Нова назва: ")
        case EditableField.PRICE:
            value = read_number("Нова ціна, грн: ", float)
        case _:
            value = read_number("Новий залишок: ", int)
    print(f"Оновлено: {store.update_product(sku, field, value)}")


def remove_product(store: StoreManager):
    print(f"Видалено: {store.remove_product(read_text('Артикул: '))}")


def show_by_price(store: StoreManager):
    products = list(store)
    if not products:
        print("[Info] Товарів у наявності немає.")
    for product in products:
        print(f"{product.final_price():>10.2f} грн | {product.name}")


def place_order(store: StoreManager):
    customer = Customer(read_text("Ім'я покупця: "), read_text("Email: "), read_text("Місто: "))
    sku = read_text("Артикул товару: ")
    quantity = read_number("Кількість: ", int)
    orders = store.place_order(customer, sku, quantity)
    for order in orders:
        print(order)
    print(f"Сума замовлення: {sum(order.total for order in orders):.2f} грн")


def show_orders(store: StoreManager):
    if not store.orders:
        print("[Info] Замовлень ще немає.")
    for order in store.orders:
        print(order)


def change_status(store: StoreManager):
    order_id = read_text("Номер замовлення: ")
    status = choose("Новий статус:", tuple(OrderStatus), lambda item: item.value)
    print(f"Оновлено: {store.change_order_status(order_id, status)}")


def show_low_stock(store: StoreManager):
    threshold = read_number("Показати товари із залишком менше ніж: ", int)
    products = list(store.low_stock(threshold))
    if not products:
        print("[Info] Таких товарів немає.")
    for product in products:
        print(product)


def show_expiring(store: StoreManager):
    days = read_number("Кількість днів до кінця терміну придатності: ", int)
    found = False
    for product in store.expiring_food(days):
        found = True
        print(f"{product.name} | днів до кінця терміну: {product.days_left()} | {product.final_price():.2f} грн")
    if not found:
        print("[Info] Таких товарів немає.")


def show_pages(store: StoreManager):
    for page_number, page in enumerate(store.product_pages(store.config.page_size), 1):
        print(f"--- Сторінка {page_number} ---")
        for product in page:
            print(product)


def convert_price(store: StoreManager):
    sku = read_text("Артикул товару: ")
    currency = read_text("Валюта (наприклад, USD або EUR): ").upper()
    print(f"Ціна товару: {store.price_in(sku, currency):.2f} {currency}")
    converter = store.converter
    print(f"Виконано конвертацій: {converter.calls_count}, сума: {converter.total_converted_uah:.2f} грн")


def show_statistics(store: StoreManager):
    stats = store.statistics()
    print(f"Товарів у каталозі: {stats.products_count}")
    print(f"Одиниць на складі: {stats.units_in_stock}")
    print(f"Вартість залишків: {stats.stock_value:.2f} грн")
    print(f"Замовлень: {stats.orders_count}")
    print(f"Виручка (оплачені та відправлені): {stats.revenue:.2f} грн")
    for status, count in stats.orders_by_status.items():
        print(f"  {status.value}: {count}")


def save_state(store: StoreManager):
    path = store.save_backup()
    print(f"[System] Резервну копію збережено: {path} "
          f"(товарів: {len(store.products)}, замовлень: {len(store.orders)})")


def load_state(store: StoreManager):
    if store.load_backup():
        print(f"[System] Відновлено з резервної копії: товарів {len(store.products)}, "
              f"замовлень {len(store.orders)}")
    else:
        print("[System] Резервну копію не знайдено, система стартує з порожнім каталогом")


def export_reports(store: StoreManager):
    print(f"Звіт про каталог збережено: {store.export_catalog_csv()}")
    print(f"Звіт про продажі збережено: {store.export_sales_csv()}")


def run_menu(store: StoreManager):
    """Головний цикл: показує меню, виконує команду й ловить помилки без аварійного завершення."""
    while True:
        show_menu(store.config.store_name)
        try:
            command = MenuCommand.parse(input("Оберіть дію: ").strip())
            match command:
                case MenuCommand.SHOW_ALL:
                    show_catalog(store)
                case MenuCommand.ADD_PRODUCT:
                    add_product(store)
                case MenuCommand.FIND_PRODUCT:
                    find_product(store)
                case MenuCommand.EDIT_PRODUCT:
                    edit_product(store)
                case MenuCommand.REMOVE_PRODUCT:
                    remove_product(store)
                case MenuCommand.SHOW_BY_PRICE:
                    show_by_price(store)
                case MenuCommand.PLACE_ORDER:
                    place_order(store)
                case MenuCommand.SHOW_ORDERS:
                    show_orders(store)
                case MenuCommand.CHANGE_STATUS:
                    change_status(store)
                case MenuCommand.LOW_STOCK:
                    show_low_stock(store)
                case MenuCommand.EXPIRING:
                    show_expiring(store)
                case MenuCommand.SHOW_PAGES:
                    show_pages(store)
                case MenuCommand.CONVERT:
                    convert_price(store)
                case MenuCommand.STATISTICS:
                    show_statistics(store)
                case MenuCommand.SAVE:
                    save_state(store)
                case MenuCommand.LOAD:
                    load_state(store)
                case MenuCommand.EXPORT:
                    export_reports(store)
                case MenuCommand.EXIT:
                    save_state(store)
                    print("\nЗавершення роботи. Стан збережено автоматично. Дякуємо!")
                    return
                case _:
                    print("[Warning] Невідома команда! Оберіть пункт від 0 до 17.")
        except ValueError as error:
            print(f"\n[Помилка введення даних]: {error}")
            print("Спробуйте виконати дію знову: система продовжує роботу.")
        except KeyError as error:
            print(f"\n[Помилка пошуку]: {error.args[0]}")
        except (EOFError, KeyboardInterrupt):
            save_state(store)
            print("\nВвід перервано. Стан збережено автоматично.")
            return
        except Exception as error:
            print(f"\n[Критична помилка інтерфейсу]: {error}")