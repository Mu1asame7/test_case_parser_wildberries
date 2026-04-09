import requests
import pandas as pd
import time
from typing import Dict, List, Any
import json


def search_wb(query: str, limit: int = 10) -> List[Dict]:
    """Используем публичный API поиска Wildberries"""
    url = "https://search.wb.ru/exactmatch/ru/common/v4/search"

    all_products = []
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
        "Accept": "application/json",
        "Accept-Language": "ru-RU,ru;q=0.9",
    }

    for page in range(1, 6):
        params = {
            "ab_testing": "no_action",
            "appType": 1,
            "curr": "rub",
            "dest": "-2133462",
            "hide_vflags": "4294967296",
            "inheritFilters": "false",
            "lang": "ru",
            "query": query,
            "resultset": "catalog",  # этот параметр оставляем
            "sort": "popular",
            "spp": 30,
            "suppressSpellсheck": "false",
        }

        print(f"Запрос страницы {page}...")

        try:
            response = requests.get(url, params=params, headers=headers, timeout=10)
            print(f"Статус: {response.status_code}")

            if response.status_code != 200:
                print(f"Ошибка: {response.text}")
                break

            data = response.json()

            # Проверяем наличие ошибки
            if data.get("error"):
                print(f"API ошибка: {data.get('error')}")
                break

            products = data.get("data", {}).get("products", [])
            print(f"Найдено товаров на странице: {len(products)}")

            if not products:
                break

            all_products.extend(products)
            time.sleep(0.5)

            if len(all_products) >= limit:
                all_products = all_products[:limit]
                break

        except Exception as e:
            print(f"Ошибка: {e}")
            break

    return all_products


def main():
    print("Начинаем парсинг товаров по запросу 'пальто из натуральной шерсти'...")

    # Шаг 1: Поиск товаров
    search_results = search_wb("пальто из натуральной шерсти", limit=200)
    print(f"Найдено товаров: {len(search_results)}")

    # Шаг 2: Сбор полных данных
    catalog = []


main()
