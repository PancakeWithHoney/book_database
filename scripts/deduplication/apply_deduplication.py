
import csv
import os

from scripts.deduplication.merge_duplicates import merge_books


APPROVED_FILE = os.path.join(
    "data",
    "processed",
    "approved_merges.csv"
)


def load_approved_merges():
    """Загружает подтверждённые пары из CSV."""

    if not os.path.exists(APPROVED_FILE):
        raise FileNotFoundError(
            f"Файл не найден: {APPROVED_FILE}"
        )

    pairs = []
    used_book_ids = set()

    with open(
        APPROVED_FILE,
        "r",
        newline="",
        encoding="utf-8-sig"
    ) as file:
        reader = csv.DictReader(file)

        required_columns = {"duplicate_id", "main_id"}

        if not reader.fieldnames or not required_columns.issubset(
            reader.fieldnames
        ):
            raise ValueError(
                "В CSV должны быть столбцы duplicate_id и main_id."
            )

        for row_number, row in enumerate(reader, start=2):
            try:
                duplicate_id = int(row["duplicate_id"])
                main_id = int(row["main_id"])
            except (TypeError, ValueError):
                raise ValueError(
                    f"Некорректные ID в строке {row_number}."
                )

            if duplicate_id <= 0 or main_id <= 0:
                raise ValueError(
                    f"ID должны быть положительными "
                    f"(строка {row_number})."
                )

            if duplicate_id == main_id:
                raise ValueError(
                    f"Нельзя объединить запись саму с собой "
                    f"(строка {row_number})."
                )

            if duplicate_id in used_book_ids or main_id in used_book_ids:
                raise ValueError(
                    f"Одна из записей уже участвует в другой паре "
                    f"(строка {row_number})."
                )

            used_book_ids.add(duplicate_id)
            used_book_ids.add(main_id)

            pairs.append((duplicate_id, main_id))

    return pairs


def apply_deduplication():
    pairs = load_approved_merges()

    print("\nПОДТВЕРЖДЁННЫЕ ПАРЫ ДЛЯ ОБЪЕДИНЕНИЯ")
    print("=" * 60)

    if not pairs:
        print("Подтверждённых пар нет.")
        print("База данных не изменена.")
        return

    for duplicate_id, main_id in pairs:
        print(
            f"Дубликат ID {duplicate_id} "
            f"-> основная запись ID {main_id}"
        )

    print(f"\nВсего пар: {len(pairs)}")

    confirmation = input(
        "\nВыполнить объединение этих записей? "
        "Введите YES для подтверждения: "
    )

    if confirmation != "YES":
        print("Операция отменена. База данных не изменена.")
        return

    successful = 0
    failed = 0

    for duplicate_id, main_id in pairs:
        try:
            merge_books(
                duplicate_id=duplicate_id,
                main_id=main_id
            )
            successful += 1

        except Exception as error:
            failed += 1
            print(
                f"Ошибка при объединении "
                f"{duplicate_id} -> {main_id}: {error}"
            )

    print("\nРЕЗУЛЬТАТ ДЕДУПЛИКАЦИИ")
    print("=" * 60)
    print(f"Успешно объединено: {successful}")
    print(f"Ошибок: {failed}")


if __name__ == "__main__":
    apply_deduplication()
