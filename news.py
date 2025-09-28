import os
import aiohttp
import asyncio
import random
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from aiogram.types import ReplyKeyboardMarkup, KeyboardButton, BufferedInputFile
from aiogram.client.default import DefaultBotProperties
from openai import AsyncOpenAI
from dotenv import load_dotenv

# Загружаем переменные окружения
load_dotenv()

TOKEN = os.getenv("TELEGRAM_TOKEN")
OPENAI_KEY = os.getenv("OPENAI_API_KEY")
SEARCH_KEY = os.getenv("SERPER_API_KEY")

if not TOKEN:
    raise SystemExit("❌ TELEGRAM_TOKEN не найден в .env")
if not OPENAI_KEY:
    raise SystemExit("❌ OPENAI_API_KEY не найден в .env")

# ✅ фикс для aiogram 3.7+
bot = Bot(
    token=TOKEN,
    default=DefaultBotProperties(parse_mode="HTML")
)
dp = Dispatcher()
client = AsyncOpenAI(api_key=OPENAI_KEY)


# Главное меню
menu = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="✨ Идея для поста")],
        [KeyboardButton(text="📸 Пример позы")],
        [KeyboardButton(text="🎵 Музыка для сторис")],
        [KeyboardButton(text="ℹ️ Помощь")],
    ],
    resize_keyboard=True
)

# 👇 Кнопка "СТАРТ" (показываем при первом заходе)
start_menu = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="/start")]
    ],
    resize_keyboard=True
)


# Стартовое сообщение
@dp.message(Command("start"))
async def cmd_start(message: types.Message):
    caption = (
        "👋 Привет! Я — твой <b>эстетик-бот</b> для соцсетей 🌸\n\n"
        "Я помогу тебе, если не знаешь:\n"
        "• какую фотку или позу выбрать 📸\n"
        "• какую музыку поставить в сторис 🎵\n"
        "• что выложить в пост ✨\n\n"
        "Просто жми кнопки снизу 👇"
    )
    await message.answer(caption, reply_markup=menu)


# Если чат новый → показываем кнопку СТАРТ
@dp.message(F.text == None)
async def first_message(message: types.Message):
    await message.answer(
        "👋 Привет! Нажми кнопку <b>СТАРТ</b>, чтобы начать 🚀",
        reply_markup=start_menu
    )


# /help
@dp.message(Command("help"))
@dp.message(F.text == "ℹ️ Помощь")
async def cmd_help(message: types.Message):
    await message.answer(
        "🛠 Вот что я умею:\n\n"
        "✨ Идея для поста — подскажу, что можно выложить.\n"
        "📸 Пример позы — найду фото-позу в стиле Instagram.\n"
        "🎵 Музыка для сторис — предложу трек для настроения.\n\n"
        "Попробуй прямо сейчас! 🚀",
        reply_markup=menu
    )


# Генерация идей для постов
@dp.message(F.text == "✨ Идея для поста")
async def idea_button(message: types.Message):
    response = await client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {"role": "system", "content": "Ты эстетик-бот. Помогаешь с идеями для соцсетей."},
            {"role": "user", "content": "Придумай уникальную идею для поста в Instagram."}
        ]
    )
    answer = response.choices[0].message.content
    await message.answer(f"✨ Вот идея для поста:\n\n{answer}")


# Поиск картинок (с рандомом)
async def search_image(query: str) -> str | None:
    headers = {"X-API-KEY": SEARCH_KEY, "Content-Type": "application/json"}
    payload = {"q": query, "num": 100}  # побольше картинок

    async with aiohttp.ClientSession() as session:
        async with session.post("https://google.serper.dev/images", headers=headers, json=payload) as resp:
            if resp.status != 200:
                print(f"❌ Ошибка поиска: {resp.status} {await resp.text()}")
                return None
            data = await resp.json()

    if "images" not in data or not data["images"]:
        return None

    # фильтруем только jpg/png
    valid_images = [
        img.get("imageUrl") for img in data["images"]
        if img.get("imageUrl") and (
            img["imageUrl"].endswith(".jpg")
            or img["imageUrl"].endswith(".jpeg")
            or img["imageUrl"].endswith(".png")
        )
    ]

    if not valid_images:
        return None

    return random.choice(valid_images)  # 🎲 случайное фото


# Пример позы
@dp.message(F.text == "📸 Пример позы")
async def pose_button(message: types.Message):
    pose = "aesthetic instagram photo pose"
    img_url = await search_image(pose)
    if img_url:
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(img_url) as resp:
                    if resp.status == 200:
                        img_bytes = await resp.read()
                        photo = BufferedInputFile(img_bytes, filename="pose.jpg")
                        await message.answer_photo(photo, caption="📸 Вот пример позы для фото ✨")
                        return
            await message.answer("😔 Фото не удалось скачать, попробуй позже.")
        except Exception as e:
            await message.answer(f"😔 Ошибка загрузки фото: {e}")
    else:
        await message.answer("😔 Не нашла позу, попробуй позже.")


# Музыка для сторис
@dp.message(F.text == "🎵 Музыка для сторис")
async def music_button(message: types.Message):
    response = await client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {"role": "system", "content": "Ты эстетик-бот. Подбираешь музыку для Instagram сторис."},
            {"role": "user", "content": "Подбери трек для сторис с атмосферой уюта и дождя."}
        ]
    )
    answer = response.choices[0].message.content
    await message.answer(f"🎶 Вот трек для сторис:\n\n{answer}")


# Общение на любые темы
@dp.message()
async def chat_with_ai(message: types.Message):
    user_text = message.text.strip()

    # Если это одна из кнопок меню — не обрабатываем здесь
    if user_text in ["✨ Идея для поста", "📸 Пример позы", "🎵 Музыка для сторис", "ℹ️ Помощь"]:
        return

    try:
        response = await client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": (
                    "Ты — Лилит, мастерски обращаешься с соц. сетями, всегда можешь подсказать что и как оформить, "
                    "подстраиваешься под любую соц сеть, будь то инстаграмм, тик ток или даже whatsapp. "
                    "Общаешься как мастер своего дела, но без излишних формальностей. "
                    "Ты всегда поддерживаешь и отвечаешь как настоящий друг."
                )},
                {"role": "user", "content": user_text}
            ]
        )
        answer = response.choices[0].message.content
        await message.answer(answer)
    except Exception as e:
        await message.answer("😔 Ой, что-то пошло не так, попробуй ещё раз.")
        print(f"⚠️ Ошибка AI-ответа: {e}")


# Общий обработчик ошибок
@dp.errors()
async def error_handler(update: types.Update, exception: Exception):
    print(f"⚠️ Ошибка: {exception}")
    return True  # чтобы не падало дальше


async def main():
    print("🤖 Бот запущен и ждёт сообщений...")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
