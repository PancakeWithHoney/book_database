from import_to_mysql import normalize_isbn

tests = [
    "9785907577244, 978-5-907577-26-8",
    "9780007341412, 9780008326074",
    "978-5-89572-034-9",
    "978-5-389-01463-3, 978-5-9985-0204-0"
]

for isbn in tests:
    print(isbn)
    print("Результат:", normalize_isbn(isbn))
    print("---")