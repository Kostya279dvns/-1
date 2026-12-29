"""Головна точка входу: ініціалізація системи та запуск консольного меню."""
import sys
from pathlib import Path

from cli import load_state, run_menu
from manager import StoreManager

CONFIG_PATH = Path(__file__).with_name("config.json")


def main():
    try:
        store = StoreManager(CONFIG_PATH)
        print(f"[System] Налаштування завантажено з {CONFIG_PATH.name}")
        load_state(store)
    except (OSError, ValueError) as error:
        sys.exit(f"[Помилка запуску] {error}")
    print(f"Ласкаво просимо до {store.config.store_name}!")
    run_menu(store)


if __name__ == "__main__":
    main()