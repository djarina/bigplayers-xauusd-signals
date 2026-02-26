import ccxt
import time
import pandas as pd
import telebot
from datetime import datetime
import matplotlib
matplotlib.use('Agg')  # Required for headless servers like Render
import matplotlib.pyplot as plt
import io
import os
from threading import Thread
from flask import Flask

# === CONFIG FROM RENDER ENVIRONMENT VARIABLES ===
TELEGRAM_TOKEN = os.getenv(8692909727:AAGZDH8Z3lyFYP-BeIecOG94so5JRvMx2uQ)
CHAT_ID = os.getenv(794379216)
if not TELEGRAM_TOKEN or not CHAT_ID:
    print("ERROR: Set TELEGRAM_TOKEN and CHAT_ID in Render dashboard!")
    exit()

bot = telebot.TeleBot(TELEGRAM_TOKEN)
exchange = ccxt.binance({'enableRateLimit': True})

# Flask for keep-alive (prevents free tier sleep)
app = Flask(__name__)
@app.route('/')
def health():
    return "BigPlayers Signal Bot is running 24/7 on Render!"

def send_signal(is_long, entry, cons_high, cons_low):
    direction = "🚀 BIG PLAYERS LONG" if is_long else "🔻 BIG PLAYERS SHORT"
    msg = f"{direction}\nSymbol: XAUUSD\nEntry ≈ {entry:.2f}\nTime: {datetime.now().strftime('%Y-%m-%d %H:%M UTC')}\nTP 1:2"
    
    fig, ax = plt.subplots(figsize=(10, 5))
    ax.plot(df['close'], label='Price', color='blue')
    ax.axhline(cons_high, color='lime' if is_long else 'red', linestyle='--', label='Range High')
    ax.axhline(cons_low,  color='lime' if is_long else 'red', linestyle='--', label='Range Low')
    ax.set_title(f"Big Players {'LONG' if is_long else 'SHORT'} Signal")
    ax.legend()
    
    buf = io.BytesIO()
    plt.savefig(buf, format='png', dpi=120)
    buf.seek(0)
    plt.close()
    
    bot.send_photo(CHAT_ID, buf, caption=msg)
    print(f"✅ SIGNAL SENT: {direction}")

def bot_loop():
    global df
    print("Big Players Signal Bot started on Render (checks every \~60s)")
    while True:
        try:
            bars = exchange.fetch_ohlcv('XAUUSDT', timeframe='60', limit=105)
            df = pd.DataFrame(bars, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
            df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
            
            cons_high = df['high'].iloc[-26:-1].max()
            cons_low  = df['low'].iloc[-26:-1].min()
            cons_range = cons_high - cons_low
            
            atr_val = (df['high'] - df['low']).rolling(14).mean().iloc[-1]
            
            if cons_range > 1.8 * atr_val or cons_range < 8:
                time.sleep(55)
                continue
            
            bear_count = (df['close'].iloc[-26:-1] < df['open'].iloc[-26:-1]).sum()
            bear_pct = bear_count * 100.0 / 25
            
            avg_vol = df['volume'].iloc[-26:-1].mean()
            
            last_close = df['close'].iloc[-1]
            last_open  = df['open'].iloc[-1]
            last_vol   = df['volume'].iloc[-1]
            
            d1_ema = df['close'].ewm(span=200, adjust=False).mean().iloc[-1]
            
            long_signal = (bear_pct >= 35 and 
                           last_close > cons_high and last_close > last_open and 
                           last_vol > avg_vol * 2.0 and last_close > d1_ema)
            
            short_signal = ((100 - bear_pct) >= 35 and 
                            last_close < cons_low and last_close < last_open and 
                            last_vol > avg_vol * 2.0 and last_close < d1_ema)
            
            if long_signal:
                send_signal(True, last_close, cons_high, cons_low)
            elif short_signal:
                send_signal(False, last_close, cons_high, cons_low)
                
            time.sleep(55)
            
        except Exception as e:
            print("Error:", str(e))
            time.sleep(60)

# Run bot_loop in background thread + Flask on main thread
Thread(target=bot_loop, daemon=True).start()
print("Flask server starting on port $PORT...")
app.run(host='0.0.0.0', port=int(os.environ.get('PORT', 5000)))
