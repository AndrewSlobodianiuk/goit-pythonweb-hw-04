"""
Асинхронний скрипт для сортування файлів за розширенням.

Скрипт читає всі файли у вказаній вихідній папці і розподіляє їх
по підпапках у директорії призначення на основі розширення файлів.
"""

import asyncio
import argparse
import logging
from pathlib import Path
from aiopath import AsyncPath
import aioshutil


# Налаштування логування
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


async def copy_file(source: AsyncPath, destination: AsyncPath) -> None:
    try:
        await destination.parent.mkdir(parents=True, exist_ok=True)

        await aioshutil.copyfile(source, destination)
        logger.info(f"Скопійовано: {source} -> {destination}")
    except Exception as e:
        logger.error(f"Помилка при копіюванні {source}: {e}")


async def get_extension_folder(file_path: AsyncPath) -> str:
    suffix = file_path.suffix
    if suffix:
        # Видаляємо крапку з розширення
        return suffix[1:].lower()
    return 'no_extension'


async def process_file(
    file_path: AsyncPath,
    output_folder: AsyncPath
) -> None:
    if await file_path.is_file():
        extension = await get_extension_folder(file_path)
        destination_folder = output_folder / extension
        destination_file = destination_folder / file_path.name

        await copy_file(file_path, destination_file)


async def read_folder(source_folder: AsyncPath) -> list[AsyncPath]:
    files = []

    try:
        async for item in source_folder.iterdir():
            if await item.is_dir():
                # Рекурсивно обробляємо підпапки
                subfolder_files = await read_folder(item)
                files.extend(subfolder_files)
            elif await item.is_file():
                files.append(item)
    except Exception as e:
        logger.error(f"Помилка при читанні папки {source_folder}: {e}")

    return files


async def sort_files(source_folder: Path, output_folder: Path) -> None:
    source_path = AsyncPath(source_folder)
    output_path = AsyncPath(output_folder)

    # Перевіряємо існування вихідної папки
    if not await source_path.exists():
        logger.error(f"Вихідна папка не існує: {source_folder}")
        return

    if not await source_path.is_dir():
        logger.error(f"Шлях не є папкою: {source_folder}")
        return

    logger.info(f"Початок сортування файлів з {source_folder} до {output_folder}")

    # Читаємо всі файли
    files = await read_folder(source_path)
    logger.info(f"Знайдено {len(files)} файлів")

    # Створюємо задачі для асинхронної обробки всіх файлів
    tasks = [process_file(file_path, output_path) for file_path in files]

    # Виконуємо всі задачі паралельно
    await asyncio.gather(*tasks)

    logger.info("Сортування завершено!")


def main():
    parser = argparse.ArgumentParser(
        description='Асинхронне сортування файлів за розширенням'
    )
    parser.add_argument(
        'source',
        type=str,
        help='Шлях до вихідної папки з файлами'
    )
    parser.add_argument(
        'output',
        type=str,
        help='Шлях до папки призначення для відсортованих файлів'
    )

    args = parser.parse_args()

    source_folder = Path(args.source).resolve()
    output_folder = Path(args.output).resolve()

    # Запускаємо асинхронну функцію
    asyncio.run(sort_files(source_folder, output_folder))


if __name__ == '__main__':
    main()
