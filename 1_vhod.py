"""Шаг 1. Вход в Telegram (один раз).

Что делает:
1. Спрашивает твой api_id и api_hash (берутся на my.telegram.org, см. README).
2. Входит в твой Telegram: спросит номер телефона, код из Telegram и, если есть, облачный пароль.
3. Сохраняет вход в папку sekret/ и записывает список всех твоих чатов в файл vse_moi_chaty.txt.

Запускай этот шаг сам, в Терминале или в IDLE: ключи и коды вводишь только ты, нейросети их не показывай.
"""
import asyncio
import json

from obshchee import ПАПКА, СЕКРЕТ

try:
    from telethon import TelegramClient
except ImportError:
    raise SystemExit("Не установлена библиотека Telethon. Сначала выполни шаг установки из README.")

ФАЙЛ_КЛЮЧА = СЕКРЕТ / "telegram.json"
СЕССИЯ = СЕКРЕТ / "sito"


def ключ():
    if ФАЙЛ_КЛЮЧА.exists():
        д = json.loads(ФАЙЛ_КЛЮЧА.read_text(encoding="utf-8"))
        return int(д["api_id"]), д["api_hash"]
    print("Нужен ключ Telegram. Как его получить: README, раздел «Ключ Telegram».")
    api_id = input("Вставь api_id (только цифры) и нажми Enter: ").strip()
    api_hash = input("Вставь api_hash (32 знака) и нажми Enter: ").strip()
    if not api_id.isdigit() or len(api_hash) != 32:
        raise SystemExit("Похоже, ключ вставлен с ошибкой. Проверь и запусти шаг 1 ещё раз.")
    СЕКРЕТ.mkdir(exist_ok=True)
    ФАЙЛ_КЛЮЧА.write_text(json.dumps({"api_id": int(api_id), "api_hash": api_hash}), encoding="utf-8")
    return int(api_id), api_hash


async def главная():
    api_id, api_hash = ключ()
    print("\nДальше Telegram спросит по-английски:")
    print("  Please enter your phone   = впиши номер телефона с плюсом, например +79991234567")
    print("  Please enter the code     = впиши код, который пришёл в приложение Telegram")
    print("  Please enter your password = облачный пароль Telegram (если он есть). Буквы не видны, это нормально\n")
    async with TelegramClient(str(СЕССИЯ), api_id, api_hash) as к:
        await к.start()
        я = await к.get_me()
        print(f"\nГотово, вход выполнен: {я.first_name or ''} (@{я.username or 'без ника'})")
        названия = []
        async for д in к.iter_dialogs():
            if д.is_group or д.is_channel:
                ник = f"@{д.entity.username}" if getattr(д.entity, "username", None) else ""
                названия.append(f"{д.name}    {ник}".rstrip())
        (ПАПКА / "vse_moi_chaty.txt").write_text(
            "# Все твои группы и каналы. Скопируй нужные строки в moi_chaty.txt\n" + "\n".join(названия) + "\n",
            encoding="utf-8")
        print(f"Список из {len(названия)} чатов записан в файл vse_moi_chaty.txt")


if __name__ == "__main__":
    asyncio.run(главная())
