
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin

url = "https://www.labirint.ru/books/?page=2"

headers = {
    "User-Agent": "Mozilla/5.0"
}

response = requests.get(
    url,
    headers=headers,
    timeout=20
)

print("Статус ответа:", response.status_code)

if response.status_code == 200:
    soup = BeautifulSoup(response.text, "html.parser")

    print("\nЗаголовок страницы:")
    print(soup.title.get_text(strip=True) if soup.title else "Не найден")

    print("\nПервые ссылки на книги:")

    links = soup.find_all("a", href=True)
    found = set()

    for link in links:
        href = link["href"]

        if "/books/" in href:
            full_url = urljoin(url, href)

            if full_url not in found:
                found.add(full_url)
                print(full_url)

            if len(found) >= 10:
                break



    print("\nУникальных ссылок найдено:", len(found))
    print("\nСсылки на следующие страницы:")

    for link in soup.find_all("a", href=True):
        href = link["href"]
        text = link.get_text(strip=True)

        if "page" in href.lower() or text.isdigit():
            print("Текст:", text, "| Ссылка:", href)