import requests
from bs4 import BeautifulSoup 
import pandas as pd
import json
import time
import logging
import os
from pathlib import Path

# Crear carpeta de logs si no existe
Path("logs").mkdir(exist_ok=True)

# Configuración del logging
logging.basicConfig(level=logging.INFO,
                    format='%(asctime)s - %(levelname)s - %(message)s',
                    handlers=[
                        logging.FileHandler("logs/scraper.log"),
                        logging.StreamHandler()
                    ],
                    )
logger = logging.getLogger(__name__)

# Constantes
BASE_URL = "https://books.toscrape.com/"
RATING_MAP = {"One": 1, "Two": 2, "Three": 3, "Four": 4, "Five": 5}
MAX_RETRIES = 3
RETRY_WAIT = 2

def fetch_page(url: str, retries: int = MAX_RETRIES) -> BeautifulSoup | None:
    """Función para obtener el contenido HTML de una página con manejo de errores y reintentos."""
    for attempt in range(1, retries + 1):
        try:
            response = requests.get(url, timeout=10)
            response.raise_for_status()
            return BeautifulSoup(response.text, "html.parser")
        except requests.exceptions.RequestException as e:
            logger.warning(f"Intento {attempt}/{retries} fallido para {url}: {e}")
            if attempt < retries:
                time.sleep(RETRY_WAIT * attempt)
            else:
                logger.error(f"No se pudo obtener la página: {url}.")
                return None

def parse_books(soup: BeautifulSoup, page_url: str) -> list[dict]:
    """Función para extraer los datos de un libro a partir de su HTML."""
    books = []
    articles = soup.select("article.product_pod")

    for article in articles:
        try:
            title = article.h3.a["title"]
            price_text = article.select_one("p.price_color").text.strip()
            price = float(price_text.replace("Â", "").replace("£", "").strip())
            availability = article.select_one("p.availability").text.strip()
            rating_class = article.p["class"][1]
            rating = RATING_MAP.get(rating_class, 0)
            relative_url = article.h3.a["href"]

            # Construir la URL absoluta del libro
            base = BASE_URL + "catalogue/"
            product_url = (base + relative_url).replace("catalogue/../", "catalogue/").replace("catalogue/catalogue/", "catalogue/")

            books.append({
                "title": title,
                "price": price,
                "availability": availability,
                "rating": rating,
                "product_url": product_url
            })
        except Exception as e:
            logger.warning(f"Error al parsear el libro: {e}")
    return books

def scrape_books(min_books: int = 300, callback=None) -> pd.DataFrame:
    """Recorre páginas hasta tener al menos min_books libros únicos."""
    all_books = {}
    page_num = 1
    current_url = BASE_URL  # empieza en la página principal

    logger.info("Iniciando el scraping de books.toscrape.com.")

    while len(all_books) < min_books:
        logger.info(f"Página {page_num} ({len(all_books)} libros hasta ahora)…")
        soup = fetch_page(current_url)
        if soup is None:
            break

        for book in parse_books(soup, current_url):
            url_key = book["product_url"]
            if url_key not in all_books:
                all_books[url_key] = book

        if callback:
            callback(len(all_books), min_books)

        # ¿Hay página siguiente?
        next_btn = soup.select_one("li.next a")
        if not next_btn:
            logger.info("No hay más páginas. Fin del scraping.")
            break

        # Construir URL de la siguiente página correctamente
        next_href = next_btn["href"]
        if "catalogue/" in next_href:
            current_url = BASE_URL + next_href
        else:
            current_url = BASE_URL + "catalogue/" + next_href

        page_num += 1
        time.sleep(0.5)

    books_list = list(all_books.values())
    logger.info(f"Scraping completado. Total de libros únicos: {len(books_list)}.")
    return pd.DataFrame(books_list)

def save_outputs(df: pd.DataFrame, output_dir: str = "output") -> None:
    """Guarda el DataFrame como CSV y JSON."""
    Path(output_dir).mkdir(exist_ok=True)
    df.to_csv(f"{output_dir}/books.csv", index=False, encoding="utf-8")
    df.to_json(f"{output_dir}/books.json", orient="records", force_ascii=False, indent=2)
    logger.info(f"Guardado en {output_dir}/books.csv y books.json")


if __name__ == "__main__":
    df = scrape_books()
    save_outputs(df)
    print(df.head())