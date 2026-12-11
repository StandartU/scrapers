import asyncio
import datetime
import logging
import os
import uuid
from pathlib import Path

from aiogram import Bot, Dispatcher, F, Router, types
from aiogram.client.session.aiohttp import AiohttpSession
from aiohttp import BasicAuth
from dotenv import load_dotenv
from lokilog import make_loki_handler
from storage_utils import get_presigned_url, upload_file
from utils import is_hh_resume_url

load_dotenv()

BOT_TOKEN: str = os.getenv("BOT_TOKEN")
ADMIN_ID: str = os.getenv("ADMIN_ID")
LOKI_HOST: str = os.getenv("LOKI_HOST")
ALLOWED_CHAT_IDS = list(map(int, os.getenv("ALLOWED_CHAT_IDS").split(",")))
PROXY: str = os.getenv("PROXY")
P_USER: str = os.getenv("P_USER")
P_PASSWORD: str = os.getenv("P_PASSWORD")

LOG_DIR = Path("./logs").resolve()
LOG_DIR.mkdir(parents=True, exist_ok=True)
TODAY = datetime.datetime.now().strftime("%Y.%m.%d")
LOG_FILE = LOG_DIR / f"bot_{TODAY}.log"

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler(LOG_FILE, encoding="utf-8")
    ]
)
logger = logging.getLogger(__name__)

handler, listener = make_loki_handler(
    url=LOKI_HOST,
    labels={"app": "hh-1714-bot", "env": "dev"},
    extracted_labels=["chat_id", "status"]
)
listener.start()
logger.addHandler(handler)

LOCK_FILE = Path("data/parser.lock")

router = Router()
@router.message(F.chat.id.in_(ALLOWED_CHAT_IDS))
async def handle_document(message: types.Message) -> None:    
    resume_search_href = message.text.strip()

    if not is_hh_resume_url(resume_search_href):
        await message.answer("Нужна ссылка вида https://<город>.hh.ru/search/resume")
        return
    
    if LOCK_FILE.exists():
        await message.answer("Парсер уже запущен. Подождите предыдущих результатов")
        return
    
    logger.info("Received href %s from chat %s", message.text, message.chat.id)

    logger.info(
        "Начато получение резюме",
        extra={"chat_id": message.chat.id, "status": "start"}
    )

    LOCK_FILE.parent.mkdir(parents=True, exist_ok=True)
    LOCK_FILE.touch()

    await message.answer("Обработка начата, подождите немного...")

    generated_zip_name = f"result_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}_{uuid.uuid4().hex[:8]}"
    zip_file_name_local = f"./data/zip/{generated_zip_name}.zip"
    zip_file_name_s3 = f"hh_resumes/{generated_zip_name}.zip"

    try:
        process = await asyncio.create_subprocess_exec(
            "scrapy",
            "crawl",
            "resumes",
            "-a", f"search_url={resume_search_href}",
            "-a", f"output_zip={generated_zip_name}",
        )
        await process.wait()

        upload_file(zip_file_name_local, zip_file_name_s3)

        url = get_presigned_url(zip_file_name_s3)
        
        await message.answer(text=url)

        logger.info(
            "Резюме готово",
            extra={"chat_id": message.chat.id, "status": "success"}
        )
    except Exception as exc:
        logger.exception("Error processing: %s", exc)

        await message.reply("Произошла непредвиденная ошибка, логи отправлены администратору")
        await message.bot.send_message(
            chat_id=ADMIN_ID,
            text=f"Ошибка {exc} по href={resume_search_href}"
        )

        logger.exception(
            "Ошибка парсинга {exc}",
            extra={"chat_id": message.chat.id, "status": "error"}
        )
    finally:
        if LOCK_FILE.exists():
            LOCK_FILE.unlink()


async def main() -> None:
    logger.info("Bot starting.")
    auth = BasicAuth(login=P_USER, password=P_PASSWORD, encoding="utf-8")
    session = AiohttpSession(proxy=(PROXY, auth))
    bot = Bot(BOT_TOKEN, session=session)
    dp = Dispatcher()
    dp.include_router(router)
    await dp.start_polling(bot, skip_updates=True)

if __name__ == "__main__":
    asyncio.run(main())
