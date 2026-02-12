import os
import asyncio
from dotenv import load_dotenv
from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command
from openai import OpenAI

# Загружаем переменные окружения
load_dotenv()

# Конфигурация
DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY")
TELEGRAM_TOKEN = os.getenv("TG_BOT_TOKEN")

# Инициализация DeepSeek (совместим с OpenAI SDK)
client = OpenAI(
    api_key=DEEPSEEK_API_KEY,
    base_url="https://api.deepseek.com"
)

# Инициализация бота
bot = Bot(token=TELEGRAM_TOKEN)
dp = Dispatcher()

# Словарь для хранения истории диалогов (в памяти)
# В продакшене лучше использовать Redis или БД
chat_histories = {}

@dp.message(Command("start"))
async def cmd_start(message: types.Message):
    """Приветствие и очистка истории"""
    chat_id = message.chat.id
    chat_histories[chat_id] = []  # Очищаем историю
    await message.answer(
        "👋 Привет! Я бот на базе DeepSeek.\n"
        "Задавай любые вопросы, я постараюсь помочь!\n"
        "Команда /clear — очистить историю диалога"
    )

@dp.message(Command("clear"))
async def cmd_clear(message: types.Message):
    """Очистка истории диалога"""
    chat_id = message.chat.id
    chat_histories[chat_id] = []
    await message.answer("🧹 История диалога очищена!")

@dp.message()
async def chat_with_deepseek(message: types.Message):
    """Основная функция обработки сообщений"""
    
    # Показываем "печатает..."
    await bot.send_chat_action(message.chat.id, "typing")
    
    chat_id = message.chat.id
    user_message = message.text
    
    # Получаем или создаем историю для этого чата
    if chat_id not in chat_histories:
        chat_histories[chat_id] = []
    
    # Добавляем сообщение пользователя в историю
    chat_histories[chat_id].append({
        "role": "user",
        "content": user_message
    })
    
    # Ограничиваем историю последними 10 сообщениями
    # (чтобы не перегружать контекст и не тратить много токенов)
    if len(chat_histories[chat_id]) > 10:
        chat_histories[chat_id] = chat_histories[chat_id][-10:]
    
    try:
        # Запрос к DeepSeek
        response = client.chat.completions.create(
            model="deepseek-chat",  # Бесплатная модель
            messages=[
                {"role": "system", "content": "Ты полезный ассистент. Отвечай кратко и по делу."},
                *chat_histories[chat_id]  # Подставляем историю
            ],
            temperature=0.7,
            max_tokens=1000,
            stream=False  # Можно включить потоковый вывод, но усложнит код
        )
        
        # Достаем ответ
        bot_response = response.choices[0].message.content
        
        # Сохраняем ответ в историю
        chat_histories[chat_id].append({
            "role": "assistant",
            "content": bot_response
        })
        
        # Отправляем ответ пользователю
        await message.answer(bot_response)
        
    except Exception as e:
        error_message = f"❌ Ошибка при обращении к DeepSeek: {str(e)}"
        await message.answer(error_message)
        print(f"Error: {e}")

async def main():
    """Запуск бота"""
    print("🚀 Бот запущен и готов к работе!")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())