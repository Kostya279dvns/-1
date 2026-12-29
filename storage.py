"""Збереження стану системи у pickle та експорт табличних звітів у CSV."""
import csv
import pickle
from pathlib import Path

from exceptions import BackupError
from models import Order, Product


def save_state(target: Path, products: list[Product], orders: list[Order]):
    """Записує повний стан системи в один бінарний файл."""
    target.parent.mkdir(parents=True, exist_ok=True)
    with open(target, "wb") as file:
        pickle.dump({"products": products, "orders": orders}, file)


def _is_valid_state(state) -> bool:
    return (isinstance(state, dict)
            and isinstance(state.get("products"), list) and isinstance(state.get("orders"), list)
            and all(isinstance(item, Product) for item in state["products"])
            and all(isinstance(item, Order) for item in state["orders"]))


def load_state(source: Path) -> tuple[list[Product], list[Order]]:
    """Відновлює стан системи; за відсутності файлу піднімає FileNotFoundError."""
    try:
        with open(source, "rb") as file:
            state = pickle.load(file)
    except (pickle.UnpicklingError, EOFError, AttributeError, ImportError) as error:
        raise BackupError(f"Файл резервної копії пошкоджено: {error}") from error
    if not _is_valid_state(state):
        raise BackupError("Резервна копія має неправильну структуру!")
    return state["products"], state["orders"]


def write_csv(path: Path, header: list[str], rows):
    """Записує плоску таблицю в CSV (роздільник «;», кодування для Excel)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8-sig") as file:
        writer = csv.writer(file, delimiter=";")
        writer.writerow(header)
        writer.writerows(rows)