"""Запуск Сита одной командой. Работает на Mac, Windows и Linux.

Mac:      python3 zapusk.py
Windows:  py zapusk.py

В первый раз сам создаёт папку .venv и ставит туда библиотеку Telethon (нужен интернет, 1–2 минуты).
Дальше показывает меню. Можно и без меню: python3 zapusk.py 2   (или: vse = шаги 2, 4, 5 подряд;
ustanovka = только установить и выйти)
"""
import os
import shutil
import subprocess
import sys
import venv
from pathlib import Path

ПАПКА = Path(__file__).resolve().parent
ОКРУЖЕНИЕ = ПАПКА / ".venv"
ПИТОН = ОКРУЖЕНИЕ / ("Scripts/python.exe" if sys.platform == "win32" else "bin/python")

ШАГИ = {
    "1": ("Вход в Telegram (один раз)", "1_vhod.py"),
    "2": ("Сборщик: скачать сообщения", "2_sborshchik.py"),
    "3": ("Словарь: подобрать слова к темам", "3_slovar.py"),
    "4": ("Фильтр: почистить и отметить темы", "4_filtr.py"),
    "5": ("Анализатор: отчёты агентов", "5_analizator.py"),
}


def подготовить():
    if sys.version_info < (3, 10):
        sys.exit("Нужен Python 3.10 или новее. Скачай свежий с python.org и запусти ещё раз.")
    for имя in ("moi_chaty.txt", "moi_temy.txt", "nastroyki.txt"):     # свои настройки из образцов
        if not (ПАПКА / имя).exists():
            shutil.copy(ПАПКА / "primery" / имя, ПАПКА / имя)
    if not ПИТОН.exists():
        print("Первый запуск: готовлю своё окружение Python (папка .venv)...")
        venv.create(ОКРУЖЕНИЕ, with_pip=True)
    проверка = subprocess.run([str(ПИТОН), "-c", "import telethon"], capture_output=True)
    if проверка.returncode != 0:
        print("Ставлю библиотеку Telethon...")
        итог = subprocess.run([str(ПИТОН), "-m", "pip", "install", "-q", "-r", str(ПАПКА / "requirements.txt")])
        if итог.returncode != 0:
            sys.exit("Не удалось поставить Telethon. Проверь интернет и запусти ещё раз.")


def шаг(номер):
    название, файл = ШАГИ[номер]
    print(f"\n=== Шаг {номер}. {название} ===")
    окружение = dict(os.environ, PYTHONUTF8="1", PYTHONIOENCODING="utf-8")   # Windows: русский текст и смайлики
    return subprocess.run([str(ПИТОН), str(ПАПКА / файл)], cwd=ПАПКА, env=окружение).returncode == 0


def главная():
    подготовить()
    выбор = sys.argv[1].lower() if len(sys.argv) > 1 else None
    if выбор in ("ustanovka", "установка"):
        print("Готово: окружение Python и Telethon установлены.")
        return
    if выбор:
        номера = ["2", "4", "5"] if выбор in ("vse", "все") else [выбор]
        for н in номера:
            if н not in ШАГИ or not шаг(н):
                sys.exit(1)
        return
    while True:
        print("\nСито. Что сделать?")
        for н, (название, _) in ШАГИ.items():
            print(f"  {н}  {название}")
        print("  6  Всё подряд: шаги 2, 4, 5")
        print("  0  Выход")
        выбор = input("Впиши цифру и нажми Enter: ").strip()
        if выбор == "0":
            break
        if выбор == "6":
            for н in ("2", "4", "5"):
                if not шаг(н):
                    break
        elif выбор in ШАГИ:
            шаг(выбор)
        else:
            print("Такой цифры нет.")


if __name__ == "__main__":
    главная()
