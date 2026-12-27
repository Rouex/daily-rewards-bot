import logging
import os
import requests
from datetime import time
from zoneinfo import ZoneInfo
from telegram import Update
from telegram.ext import filters, MessageHandler, ApplicationBuilder, ContextTypes, CommandHandler

CHECKIN_TIME = time(hour=21, minute=12, tzinfo=ZoneInfo("Europe/Berlin"))
BOT_TOKEN = os.environ.get('BOT_TOKEN')
CHAT_ID = int(os.environ.get('CHAT_ID'))

logging.basicConfig(
  format = '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
  level=logging.INFO
)
logging.getLogger("httpx").setLevel(logging.WARNING) # httpx loggs on INFO, bot-token in log. 
# LEVELS: DEBUG < INFO < WARNING < ERROR < CRITICAL
check_URL = "https://sg-act-public-api.hoyolab.com/event/sol/info"
claim_URL = "https://sg-act-public-api.hoyolab.com/event/sol/sign"

ltoken = os.environ.get('LTOKEN_V2')
ltmid = os.environ.get('LTMID_V2')
ltuid = os.environ.get('LTUID_V2')
cookies = dict(ltoken_v2=ltoken, ltmid_v2=ltmid, ltuid_v2=ltuid)
payload = {'lang':'en-us', 'act_id':'e202102251931481'}
body = {'act_id': 'e202102251931481'}

def get_info():
  r = requests.get(check_URL, params=payload, cookies=cookies, timeout=10)
  return r.json()

def claim():
  r = requests.post(claim_URL, cookies=cookies, json=body, timeout=10)
  return r.json() 

def do_checkin():
  info = get_info()
  if info['retcode'] != 0:
    return info['message']
  if info['data']['is_sign']:
    return f"You already logged in today, server date: {info['data']['today']}"
  else:
    claim_msg = claim()
    if claim_msg['retcode'] != 0: 
      return claim_msg['message']
    if claim_msg['data']['gt_result']['risk_code'] != 0:
      return f"Captcha is needed, please claim in browser: 'https://act.hoyolab.com/ys/event/signin-sea-v3/index.html?act_id=e202102251931481'"
    return f"I successfully claimed your rewards"

### Async functions

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
  await context.bot.send_message(
    chat_id=update.effective_chat.id,
    text="Use /checkin to claim you rewards, Master "
  )

## TODO: Make a /help command, maybe ?

async def unknown(update: Update, context: ContextTypes.DEFAULT_TYPE):
  await context.bot.send_message(chat_id=update.effective_chat.id, text="I don't understand that command.")

async def checkin(update: Update, context: ContextTypes.DEFAULT_TYPE):
  if update.effective_chat.id != CHAT_ID: return
  await context.bot.send_message(chat_id=CHAT_ID, text=do_checkin())

async def callback_checkin(context: ContextTypes.DEFAULT_TYPE):
  await context.bot.send_message(chat_id=CHAT_ID, text=do_checkin())

if __name__ == '__main__':
  application = ApplicationBuilder().token(BOT_TOKEN).build()
  job_queue = application.job_queue

  start_handler = CommandHandler('start', start)
  checkin_handler = CommandHandler('checkin', checkin)
  job_daily = job_queue.run_daily(callback_checkin, time=CHECKIN_TIME)
  unknown_handler = MessageHandler(filters.COMMAND, unknown)

  application.add_handler(start_handler)
  application.add_handler(checkin_handler)
  application.add_handler(unknown_handler)
  application.run_polling()
