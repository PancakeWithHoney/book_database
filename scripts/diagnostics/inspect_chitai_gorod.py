import requests
from bs4 import BeautifulSoup

url = "https://www.chitai-gorod.ru/product/nablyudatelnica-2894005"

headers = {
    "User-Agent": "Mozilla/5.0"
}

response = requests.get(url, headers=headers, timeout=20)
soup = BeautifulSoup(response.text, "html.parser")

for span in soup.find_all("span"):
    text = span.get_text(" ", strip=True)

    if any(symbol in text for symbol in ["₽", "руб", "р."]):
        print("Текст:", text)
        print("Класс:", span.get("class"))
        print("HTML:", span)
        print("---")