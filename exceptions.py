"""Власні винятки предметної області інтернет-магазину."""


class ProductNotFoundError(KeyError):
    """Товар із заданим артикулом відсутній у каталозі."""

    def __init__(self, sku: str):
        super().__init__(f"Товар з артикулом {sku} не знайдено")


class OrderNotFoundError(KeyError):
    """Замовлення із заданим номером відсутнє в системі."""

    def __init__(self, order_id: str):
        super().__init__(f"Замовлення {order_id} не знайдено")


class DuplicateProductError(ValueError):
    """Товар із таким артикулом уже існує в каталозі."""

    def __init__(self, sku: str):
        super().__init__(f"Товар з артикулом {sku} уже існує!")


class InsufficientStockError(ValueError):
    """Запитана кількість перевищує залишок товару на складі."""

    def __init__(self, available: int):
        super().__init__(f"Недостатньо товару на складі (доступно: {available})!")


class BackupError(ValueError):
    """Файл резервної копії пошкоджено або він має неправильну структуру."""