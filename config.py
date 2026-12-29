"""Налаштування програми, що зчитуються із зовнішнього JSON-файлу."""
import json
from dataclasses import dataclass, fields
from pathlib import Path


@dataclass(frozen=True)
class StoreConfig:
    """Незмінний набір налаштувань магазину з перевіркою значень."""

    store_name: str
    max_price: float
    page_size: int
    backup_path: str
    reports_dir: str
    exchange_rates: dict

    def __post_init__(self):
        if not isinstance(self.store_name, str) or not self.store_name.strip():
            raise ValueError("Назва магазину має бути непорожнім рядком!")
        if isinstance(self.max_price, bool) or not isinstance(self.max_price, (int, float)) \
                or self.max_price <= 0:
            raise ValueError("Ліміт ціни має бути додатним числом!")
        if isinstance(self.page_size, bool) or not isinstance(self.page_size, int) or self.page_size < 1:
            raise ValueError("Розмір сторінки має бути цілим числом не менше 1!")
        if not all(isinstance(path, str) and path.strip() for path in (self.backup_path, self.reports_dir)):
            raise ValueError("Шляхи до файлів мають бути непорожніми рядками!")
        if not isinstance(self.exchange_rates, dict) or not self.exchange_rates:
            raise ValueError("Курси валют мають бути непорожнім словником!")

    @classmethod
    def from_dict(cls, data: dict) -> "StoreConfig":
        """Створює налаштування зі словника та повідомляє про відсутні параметри."""
        if not isinstance(data, dict):
            raise ValueError("Конфігурація має бути JSON-об'єктом!")
        missing = [item.name for item in fields(cls) if item.name not in data]
        if missing:
            raise ValueError(f"У конфігурації відсутні параметри: {', '.join(missing)}")
        return cls(**{item.name: data[item.name] for item in fields(cls)})


def load_config(path: Path) -> StoreConfig:
    """Зчитує та перевіряє файл налаштувань у форматі JSON."""
    with open(path, "r", encoding="utf-8") as file:
        return StoreConfig.from_dict(json.load(file))