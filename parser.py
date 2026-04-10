import requests
import pandas as pd
import time
import json
from typing import Dict, List


ONE_MINUTE = 60


def search_wb(query: str) -> List[Dict]:
    """Поиск товаров через API Wildberries"""
    url = "https://search.wb.ru/exactmatch/ru/common/v18/search"

    all_products = []

    session = requests.Session()
    session.headers.update(
        {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
            "Accept": "application/json",
            "Accept-Language": "ru-RU,ru;q=0.9",
            "Referer": "https://www.wildberries.ru/",
            "Connection": "keep-alive",
        }
    )

    try:
        session.get("https://www.wildberries.ru", timeout=10)
        time.sleep(2)
    except:
        pass

    page = 1
    max_spp = 20

    while True:
        params = {
            "ab_testid": "no_action",
            "appType": 1,
            "curr": "rub",
            "dest": -2133462,
            "hide_vflags": 4294967296,
            "inheritFilters": "false",
            "lang": "ru",
            "query": query,
            "resultset": "catalog",
            "sort": "popular",
            "page": page,
            "spp": max_spp,
            "suppressSpellcheck": "false",
        }

        retry_count = 0
        max_retries = 3

        while retry_count < max_retries:
            try:
                response = requests.get(url, params=params, timeout=10)

                if response.status_code == 429:
                    wait_time = ONE_MINUTE * (retry_count + 1)
                    time.sleep(wait_time)
                    retry_count += 1
                    continue

                if response.status_code != 200:
                    break

                data = response.json()
                products = data.get("products", [])
                total = data.get("total", 0)

                if not products:
                    break

                all_products.extend(products)

                if len(all_products) >= total:
                    break

                page += 1
                time.sleep(wait_time)

            except Exception as e:
                retry_count += 1
                time.sleep(ONE_MINUTE)

        if retry_count >= max_retries:
            break

    return all_products


def get_product_card_json(nm_id: int) -> Dict:
    """Получение полной информации о товаре через card.json"""
    # Формируем URL по шаблону
    vol = nm_id // 100000
    part = nm_id // 1000
    url = f"https://kzn-basket-cdn-01bl.geobasket.ru/vol{vol}/part{part}/{nm_id}/info/ru/card.json"

    try:
        response = requests.get(url, timeout=10)
        if response.status_code == 200:
            return response.json()
        else:
            return {}
    except Exception as e:
        return {}


def parse_product(item: Dict) -> Dict:
    """Извлекает все нужные поля из поисковой выдачи и card.json"""

    nm_id = item.get("id")

    # --- Базовые данные из поиска ---
    sizes_list = []
    for size in item.get("sizes", []):
        size_name = size.get("name", "")
        if size_name:
            sizes_list.append(size_name)

    # Цена (минимальная среди размеров)
    prices_list = []
    for size in item.get("sizes", []):
        price_data = size.get("price", {})
        size_price = (
            price_data.get("product", 0) / 100 if price_data.get("product") else 0
        )
        if size_price > 0:
            prices_list.append(size_price)
    main_price = min(prices_list) if prices_list else 0

    # --- Детальные данные из card.json ---
    card_data = get_product_card_json(nm_id)

    description = card_data.get("description", "")

    # Характеристики в виде JSON строки
    options = card_data.get("options", [])
    chars_dict = {}
    for opt in options:
        name = opt.get("name", "")
        value = opt.get("value", "")
        if name and value:
            chars_dict[name] = value
    characteristics_json = json.dumps(chars_dict, ensure_ascii=False)

    # Изображения
    photo_count = card_data.get("media", {}).get("photo_count", 0)
    img_urls = []
    for i in range(1, min(photo_count + 1, 11)):
        img_urls.append(
            f"https://kzn-basket-cdn-01bl.geobasket.ru/vol{nm_id//100000}/part{nm_id//1000}/{nm_id}/images/big/{i}.webp"
        )
    images_str = ", ".join(img_urls)

    # Размеры из card.json
    sizes_table = card_data.get("sizes_table", {})
    card_sizes = []
    for size_info in sizes_table.get("values", []):
        tech_size = size_info.get("tech_size", "")
        if tech_size:
            card_sizes.append(tech_size)
    if card_sizes:
        sizes_str = ", ".join(card_sizes)
    else:
        sizes_str = ", ".join(sizes_list)

    product = {
        "Ссылка на товар": f"https://www.wildberries.ru/catalog/{nm_id}/detail.aspx",
        "Артикул": nm_id,
        "Название": item.get("name", ""),
        "Цена": main_price,
        "Описание": description,
        "Ссылки на изображения через запятую": images_str,
        "Все характеристики с сохранением их структуры": characteristics_json,
        "Название селлера": card_data.get("selling", {}).get(
            "brand_name", item.get("supplier", "")
        ),
        "Ссылка на селлера": (
            f"https://www.wildberries.ru/seller/{card_data.get('selling', {}).get('supplier_id', '')}"
            if card_data.get("selling", {}).get("supplier_id")
            else ""
        ),
        "Размеры товара через запятую": sizes_str,
        "Остатки по товару": item.get("totalQuantity", 0),
        "Рейтинг": item.get("reviewRating", 0),
        "Количество отзывов": item.get("feedbacks", 0),
    }

    return product


def extract_country(chars_json):
    try:
        chars = json.loads(chars_json)
        return chars.get("Страна производства", "")
    except:
        return ""


def main():

    # Шаг 1: Поиск товаров
    search_results = search_wb("пальто из натуральной шерсти")

    if not search_results:
        return

    # Шаг 2: Сбор полных данных
    catalog = []

    for idx, item in enumerate(search_results, 1):

        product = parse_product(item)
        catalog.append(product)

        time.sleep(0.5)

    # Шаг 3: Сохранение
    df_full = pd.DataFrame(catalog)
    df_full.to_excel("catalog.xlsx", index=False)

    # Шаг 4: Фильтрация по ТЗ
    df_full["Страна производства"] = df_full[
        "Все характеристики с сохранением их структуры"
    ].apply(extract_country)

    df_filtered = df_full[
        (df_full["Рейтинг"] >= 4.5)
        & (df_full["Цена"] <= 10000)
        & (df_full["Страна производства"] == "Россия")
    ]

    df_filtered.to_excel("catalog_filtered.xlsx", index=False)


if __name__ == "__main__":
    main()
