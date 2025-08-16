import os
import asyncio
import requests
from datetime import datetime
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from aiogram import Bot, Dispatcher, types
import openai
from dotenv import load_dotenv

load_dotenv()
TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
NEWS_API_KEY = os.getenv("NEWS_API_KEY")
CHANNEL_ID = os.getenv("CHANNEL_ID")

openai.api_key = OPENAI_API_KEY
bot = Bot(token=TELEGRAM_TOKEN)
dp = Dispatcher(bot)
scheduler = AsyncIOScheduler()

def get_trending_topic():
    url = f"https://newsapi.org/v2/everything?q=женская%20психология&language=ru&sortBy=publishedAt&pageSize=5&apiKey={NEWS_API_KEY}"
    r = requests.get(url).json()
    if r.get("articles"):
        return r["articles"][0]["title"]
    return "Психология женского счастья"

async def generate_text(prompt):
    response = openai.ChatCompletion.create(
        model="gpt-4o-mini",
        messages=[
            {"role": "system", "content": "Ты копирайтер по женской психологии, пишешь вдохновляюще и с глубиной."},
            {"role": "user", "content": prompt}
        ],
        temperature=0.9
    )
    return response.choices[0].message["content"]

async def generate_image(prompt):
    image = openai.Image.create(
        prompt=prompt,
        n=1,
        size="1024x1024"
    )
    return image['data'][0]['url']

async def generate_hashtags(topic):
    response = openai.ChatCompletion.create(
        model="gpt-4o-mini",
        messages=[
            {"role": "system", "content": "Ты маркетолог в Instagram и Telegram, подбираешь популярные и уместные хэштеги."},
            {"role": "user", "content": f"Подбери 7-10 популярных хэштегов для поста на тему '{topic}' на русском языке без номеров и лишних символов."}
        ],
        temperature=0.7
    )
    return response.choices[0].message["content"]

async def generate_cta(topic):
    response = openai.ChatCompletion.create(
        model="gpt-4o-mini",
        messages=[
            {"role": "system", "content": "Ты маркетолог, создаёшь мотивирующие призывы к действию для постов."},
            {"role": "user", "content": f"Сделай 1 короткий, мотивирующий призыв к действию для поста по теме '{topic}', чтобы повысить вовлечённость. Пиши от лица автора канала."}
        ],
        temperature=0.8
    )
    return response.choices[0].message["content"]

async def auto_post():
    topic = get_trending_topic()
    text = await generate_text(f"Напиши вдохновляющий пост по женской психологии на тему: {topic}")
    hashtags = await generate_hashtags(topic)
    cta = await generate_cta(topic)
    url = await generate_image(f"Иллюстрация: {topic}, женская психология, мягкие тона, эстетика")

    final_post = f"{text}\n\n{cta}\n\n{hashtags}"
    await bot.send_message(CHANNEL_ID, final_post)
    await bot.send_photo(CHANNEL_ID, url)
    print(f"[{datetime.now()}] Опубликован пост: {topic}")

@dp.message_handler(commands=['post'])
async def cmd_post(message: types.Message):
    args = message.get_args()
    if not args:
        await message.reply("Напиши тему: /post тема")
        return
    text = await generate_text(f"Напиши пост на тему: {args}")
    await message.reply(text)

@dp.message_handler(commands=['image'])
async def cmd_image(message: types.Message):
    args = message.get_args()
    if not args:
        await message.reply("Напиши описание: /image описание")
        return
    url = await generate_image(args)
    await message.reply_photo(url)

@dp.message_handler(commands=['publish'])
async def cmd_publish(message: types.Message):
    args = message.get_args()
    if not args:
        await message.reply("Напиши тему: /publish тема поста")
        return
    text = await generate_text(f"Напиши пост на тему: {args}")
    hashtags = await generate_hashtags(args)
    cta = await generate_cta(args)
    url = await generate_image(f"Иллюстрация: {args}, женская психология")
    final_post = f"{text}\n\n{cta}\n\n{hashtags}"
    await bot.send_message(CHANNEL_ID, final_post)
    await bot.send_photo(CHANNEL_ID, url)
    await message.reply("Пост опубликован ✅")

async def main():
    scheduler.add_job(auto_post, 'cron', hour=10, minute=0)
    scheduler.start()
    await dp.start_polling()

if __name__ == "__main__":
    asyncio.run(main())