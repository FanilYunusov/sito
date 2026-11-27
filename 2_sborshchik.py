"""Шаг 2. Сборщик: скачивает сообщения из твоих чатов за последние дни.

Берёт чаты из moi_chaty.txt, число дней и «голосовые = да/нет» из nastroyki.txt.
Кладёт результат в папку vygruzki/<дата время>/:
  soobshcheniya.jsonl  все сообщения (одна строка = одно сообщение)
  golosovye/           голосовые и кружки (если включено), их потом читает Buzz
Только читает Telegram, никому ничего не пишет.
"""
import asyncio
import json
from datetime import datetime, timedelta, timezone

from obshchee import ПАПКА, СЕКРЕТ, ВЫГРУЗКИ, строки, настройки, да, метка_времени, писать_jsonl, безопасное_имя

try:
    from telethon import TelegramClient, errors
except ImportError:
    raise SystemExit("Не установлена библиотека Telethon. Сначала выполни шаг установки из README.")


def имя_автора(отправитель):
    if отправитель is None:
        return "неизвестно"
    if getattr(отправитель, "title", None):
        return отправитель.title
    return " ".join(x for x in (getattr(отправитель, "first_name", None), getattr(отправитель, "last_name", None)) if x) or "без имени"


def ссылка(чат, номер):
    ник = getattr(чат, "username", None)
    if ник:
        return f"https://t.me/{ник}/{номер}"
    if чат.__class__.__name__ == "Channel":          # закрытая супергруппа: ссылка работает для участников
        return f"https://t.me/c/{чат.id}/{номер}"
    return ""


async def найти_чаты(клиент, список):
    """Строки из moi_chaty.txt → чаты Telegram. Строка = название чата или @ник (можно оба через пробелы)."""
    по_нику, по_имени = {}, {}
    async for д in клиент.iter_dialogs():
        ник = getattr(д.entity, "username", None)
        if ник:
            по_нику[ник.lower()] = д.entity
        по_имени[(д.name or "").strip().lower()] = д.entity
    найдено, не_найдено = [], []
    for с in список:
        ник = next((ч[1:] for ч in с.split() if ч.startswith("@")), None)
        имя = с.split("    ")[0].strip().lower()
        чат = по_нику.get(ник.lower()) if ник else None
        чат = чат or по_имени.get(имя) or по_имени.get(с.strip().lower())
        (найдено if чат else не_найдено).append(чат or с)
    return найдено, не_найдено


async def выгрузить(клиент, чаты, дней, голосовые, папка, записи):
    с_какого = datetime.now(timezone.utc) - timedelta(days=дней)
    for чат in чаты:
        название = getattr(чат, "title", None) or имя_автора(чат)
        print(f"  читаю: {название}")
        try:
            сколько = await один_чат(клиент, чат, название, с_какого, голосовые, папка, записи)
            print(f"    сообщений: {сколько}")
        except errors.FloodWaitError as e:
            print(f"    Telegram просит подождать {e.seconds} сек. Этот чат пропущен, запусти Сборщик позже.")
        except Exception as e:                            # вышел из чата, нет доступа и т. п.: остальные чаты идут дальше
            print(f"    не вышло прочитать этот чат: {e.__class__.__name__}. Остальные продолжаю.")
    return записи


async def один_чат(клиент, чат, название, с_какого, голосовые, папка, записи):
    сколько = 0
    async for с in клиент.iter_messages(чат):
        if с.date < с_какого:
            break
        текст = с.message or ""
        голос = None
        if голосовые and (с.voice or с.video_note):
            (папка / "golosovye").mkdir(exist_ok=True)
            расширение = (с.file.ext if с.file else None) or ".ogg"
            путь = папка / "golosovye" / f"{безопасное_имя(название)}_{с.id}{расширение}"
            await с.download_media(file=str(путь))
            голос = путь.name
        if not текст and not голос:
            continue                                   # фото без подписи, стикеры и т. п.
        отправитель = await с.get_sender()
        записи.append({
            "ключ": f"{чат.id}:{с.id}",
            "чат": название,
            "автор": имя_автора(отправитель),
            "ник": getattr(отправитель, "username", None),
            "бот": bool(getattr(отправитель, "bot", False)),
            "моё": bool(с.out),
            "дата": с.date.astimezone().strftime("%Y-%m-%d %H:%M"),
            "текст": текст,
            "ответ_на": с.reply_to.reply_to_msg_id if с.reply_to else None,
            "ссылка": ссылка(чат, с.id),
            "голос": голос,
        })
        сколько += 1
    return сколько


async def главная():
    ключ = СЕКРЕТ / "telegram.json"
    if not ключ.exists():
        raise SystemExit("Сначала выполни шаг 1 (вход в Telegram): python3 zapusk.py 1 (на Windows: py zapusk.py 1)")
    список = строки(ПАПКА / "moi_chaty.txt")
    if not список:
        raise SystemExit("Файл moi_chaty.txt пустой. Впиши туда названия чатов (по одному на строку).")
    н = настройки()
    дней = max(1, min(14, int(н["дней"])))
    д = json.loads(ключ.read_text(encoding="utf-8"))
    async with TelegramClient(str(СЕКРЕТ / "sito"), int(д["api_id"]), д["api_hash"],
                              flood_sleep_threshold=600) as клиент:     # паузы Telegram до 10 минут ждём сами
        if not await клиент.is_user_authorized():
            raise SystemExit("Вход в Telegram не выполнен. Запусти шаг 1: python3 zapusk.py 1 (на Windows: py zapusk.py 1)")
        чаты, не_найдено = await найти_чаты(клиент, список)
        for с in не_найдено:
            print(f"  не нашёл чат: «{с}». Скопируй название точно из vse_moi_chaty.txt")
        if not чаты:
            raise SystemExit("Ни один чат не найден.")
        папка = ВЫГРУЗКИ / метка_времени()
        папка.mkdir(parents=True, exist_ok=True)
        print(f"Чатов: {len(чаты)}, дней: {дней}. Скачиваю...")
        записи = []
        try:
            await выгрузить(клиент, чаты, дней, да(н["голосовые"]), папка, записи)
        finally:                                          # даже при сбое сохраняем всё, что успели скачать
            писать_jsonl(папка / "soobshcheniya.jsonl", записи)
    print(f"\nГотово. Сообщений: {len(записи)}. Папка: {папка}")
    if (папка / "golosovye").exists():
        print("Есть голосовые: открой их в Buzz и сохрани текст рядом (README, шаг «Голосовые»).")


if __name__ == "__main__":
    asyncio.run(главная())
