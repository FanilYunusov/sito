"""Общие помощники для всех программ «Сита»: пути, настройки, чтение и запись файлов.
Работает одинаково на Mac, Windows и Linux. Нужен Python 3.10 или новее."""
import json
import re
import shutil
import sys
from datetime import datetime
from pathlib import Path

ПАПКА = Path(__file__).resolve().parent
СЕКРЕТ = ПАПКА / "sekret"            # ключ Telegram и вход. Никому не отдавать, в GitHub не попадает
ВЫГРУЗКИ = ПАПКА / "vygruzki"        # что скачал Сборщик
ПАКЕТЫ = ПАПКА / "pakety"            # что почистил Фильтр
ОТЧЁТЫ = ПАПКА / "otchety"           # что написали агенты
СЛОВАРИ = ПАПКА / "slovari"
ПРАВИЛА = ПАПКА / "pravila"
АГЕНТЫ = ПАПКА / "agenty"

if sys.version_info < (3, 10):
    sys.exit("Нужен Python 3.10 или новее. Скачай свежий с python.org и запусти ещё раз.")

for _поток in (sys.stdout, sys.stderr):      # Windows: смайлики в названиях чатов не роняют программу
    try:
        _поток.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass

# Свои настройки человек правит в moi_chaty.txt, moi_temy.txt, nastroyki.txt. В GitHub лежат только образцы
# в папке primery/: при первом запуске они копируются, и обновление проекта не затирает твои правки.
for _имя in ("moi_chaty.txt", "moi_temy.txt", "nastroyki.txt"):
    if not (ПАПКА / _имя).exists() and (ПАПКА / "primery" / _имя).exists():
        shutil.copy(ПАПКА / "primery" / _имя, ПАПКА / _имя)


def строки(путь):
    """Строки текстового файла без пустых и без комментариев (#)."""
    путь = Path(путь)
    if not путь.exists():
        return []
    итог = []
    for с in путь.read_text(encoding="utf-8-sig").splitlines():
        с = с.strip()
        if с and not с.startswith("#"):
            итог.append(с)
    return итог


def настройки():
    """nastroyki.txt: строки вида «ключ = значение»."""
    н = {"дней": "3", "голосовые": "да", "режим_анализатора": "ручной", "размер_порции": "60000"}
    for с in строки(ПАПКА / "nastroyki.txt"):
        if "=" in с:
            к, з = с.split("=", 1)
            н[к.strip().lower()] = з.strip()
    return н


def да(значение):
    return str(значение).strip().lower() in ("да", "yes", "1", "true", "вкл")


def норм(текст):
    """Нижний регистр, ё → е, без знаков и эмодзи: для сравнения текстов."""
    т = (текст or "").lower().replace("ё", "е")
    т = re.sub(r"[^\w\s]", " ", т)
    return " ".join(т.split())


СЛОВО = re.compile(r"[a-zа-я0-9]+")


def слова(текст):
    return СЛОВО.findall(норм(текст))


def совпадает(слово_текста, слово_словаря):
    """«аренда» в словаре находит «аренду», «арендовать»: сравниваем по началу слова."""
    if len(слово_словаря) <= 4:
        return слово_текста == слово_словаря
    корень = слово_словаря[:max(4, len(слово_словаря) - 2)]
    return слово_текста.startswith(корень)


def последняя(папка):
    """Самая свежая подпапка (по имени, в имени дата и время)."""
    папка = Path(папка)
    if not папка.exists():
        return None
    подпапки = sorted(p for p in папка.iterdir() if p.is_dir())
    return подпапки[-1] if подпапки else None


def метка_времени():
    return datetime.now().strftime("%Y-%m-%d %H-%M-%S")


def читать_jsonl(путь):
    итог = []
    with open(путь, encoding="utf-8") as ф:
        for с in ф:
            с = с.strip()
            if с:
                итог.append(json.loads(с))
    return итог


def писать_jsonl(путь, записи):
    with open(путь, "w", encoding="utf-8") as ф:
        for з in записи:
            ф.write(json.dumps(з, ensure_ascii=False) + "\n")


def безопасное_имя(имя):
    """Имя чата, пригодное для имени файла на любой системе."""
    имя = re.sub(r'[\\/:*?"<>|\n\r\t]', " ", имя or "чат")
    return " ".join(имя.split())[:60] or "чат"
