import psycopg2
from telebot import *
import os
from dotenv import load_dotenv
import flask
from flask import request

db_url = os.getenv("DATABASE_URL")

conn = psycopg2.connect(db_url)

cursor = conn.cursor()

load_dotenv()

BOT_TOKEN = os.getenv('BOT_TOKEN')

bot = telebot.TeleBot(BOT_TOKEN,threaded=False)

app = flask.Flask(__name__)

admin_id = 8990574921

#USER TABLE
cursor.execute(
    '''
    CREATE TABLE IF NOT EXISTS users(
        user_id INTEGER PRIMARY KEY ,
        user_username TEXT,
        user_name TEXT,
        user_join_date DATETIME DEFAULT CURRENT_TIMESTAMP,
        last_activity DATETIME DEFAULT CURRENT_TIMESTAMP 
    )
    '''
)

# MANAGER TABLE
cursor.execute(
    '''
    CREATE TABLE IF NOT EXISTS requests(
        request_ticket INTEGER PRIMARY KEY AUTOINCREMENT ,
        user_id INTEGER ,
        request_content TEXT,
        request_date DATETIME DEFAULT CURRENT_TIMESTAMP,
        request_state TEXT
    )
    '''
)

conn.commit()

conn.close()

#CRUD
def connect_db():
    conn = psycopg2.connect(db_url)
    return conn


#CREATE
def insert_user(user_id,user_username,user_name):
    conn = connect_db()
    cursor = conn.cursor()

    cursor.execute('INSERT OR IGNORE INTO users (user_id,user_username,user_name) VALUES(%s,%s,%s)',(user_id,user_username,user_name))


    conn.commit()
    conn.close()

def update_last_activity(user_id):
    conn = connect_db()
    cursor = conn.cursor()

    cursor.execute(
        '''
        UPDATE users
        SET last_activity = CURRENT_TIMESTAMP
        WHERE user_id = ?        
        ''',(user_id,)
    )


    conn.commit()
    conn.close()    

def insert_manager_data(user_id,request_content):
    conn = connect_db()
    cursor = conn.cursor()

    cursor.execute('INSERT INTO requests (user_id,request_content,request_state) VALUES(%s,%s,%s)',(user_id,request_content,'pending'))
    ticket = cursor.lastrowid

    conn.commit()
    conn.close()
    return ticket

def get_request(ticket):
    conn = connect_db()
    cursor = conn.cursor()

    cursor.execute(
        '''
        SELECT user_id, request_content, request_state
        FROM requests
        WHERE request_ticket = ?
        ''',
        (ticket,)
    )

    result = cursor.fetchone()

    conn.close()
    return result

def update_request_state(ticket, state):
    conn = connect_db()
    cursor = conn.cursor()

    cursor.execute(
        '''
        UPDATE requests
        SET request_state = %s
        WHERE request_ticket = %s
        ''',
        (state, ticket)
    )

    conn.commit()
    conn.close()

admin_waiting_for_reply=False
@bot.message_handler(commands=['start'])
def start_handler(message):
    user_id = message.from_user.id
    user_username = message.from_user.username
    user_name = message.from_user.first_name
    insert_user(user_id , user_username , user_name)
    update_last_activity(user_id)


    markup = types.ReplyKeyboardMarkup(resize_keyboard=True , row_width=2) 
    markup.row('About Us ℹ️','Repeatitve Questions ❓','request making 📥')



    bot.send_message(message.chat.id , 'Welcome to speedtech bot!' ,reply_markup=markup)

@bot.message_handler(func = lambda m : True)
def keyboard(message):
    if message.text == 'About Us ℹ️':
        bot.send_message(message.chat.id ,
            'سلام! 👋 به فروشگاه اینترنتی دیجی‌لند خوش اومدید.' \
            'دیجی‌لند یک فروشگاه اینترنتی در زمینه عرضه لوازم دیجیتال و جانبی موبایل است'
            '.هدف ما ارائه محصولات باکیفیت، قیمت مناسب و تجربه خرید آسان برای مشتریان است. ')

    elif message.text == 'Repeatitve Questions ❓':
        markup = types.InlineKeyboardMarkup(row_width = 1)
        btn1 = types.InlineKeyboardButton('چطور می تونم سفارش ثبت کنم؟' , callback_data='Q1')
        btn2 = types.InlineKeyboardButton('ارسال سفارش چقدر زمان ی بره؟' , callback_data='Q2')
        btn3 = types.InlineKeyboardButton('هزینه ارسال چقدره؟' , callback_data='Q3')
        markup.add(btn1 , btn2 , btn3)

        bot.send_message(message.chat.id  ,'Repeatetive Questions : ' , reply_markup=markup)


    elif message.text == 'request making 📥':
        support_handler(message)

def support_handler(message):

    msg = bot.send_message(message.chat.id,'Please send your message :')

    bot.register_next_step_handler(msg , receive_support_message)

def receive_support_message(message):

    user_id = message.from_user.id
    username = message.from_user.username or "ندارد"
    user_message = message.text



    if not user_message or not user_message.strip():
        bot.send_message(
            message.chat.id,
            'Please send a valid text message.'
        )
        return

    ticket = insert_manager_data(user_id,user_message)

    markup = types.InlineKeyboardMarkup(row_width = 2)
    btn1 = types.InlineKeyboardButton('Answer now 🗣' , callback_data=f'A1:{ticket}')
    btn2 = types.InlineKeyboardButton('Later ⏰' , callback_data=f'A2:{ticket}')
    markup.row(btn1 , btn2)



    # ارسال پیام به مدیر
    bot.send_message(admin_id,f"""
📩 درخواست پشتیبانی جدید
    Ticket : {ticket}
👤 نام کاربری: @{username}
🆔 شناسه کاربر: {user_id}

📝 متن پیام:
{user_message}
        """, reply_markup=markup )



    # اطلاع به مشتری
    bot.send_message(
        message.chat.id,
        "✅ درخواست شما با موفقیت برای پشتیبانی ارسال شد.")


@bot.callback_query_handler(func=lambda call: True)
def call_handler(call):

    if call.data == 'Q1':
        bot.send_message(
            call.message.chat.id,
            'برای ثبت سفارش ابتدا محصول مورد نظر خودتون رو انتخاب کنید.'
        )

    elif call.data == 'Q2':
        bot.send_message(
            call.message.chat.id,
            'سفارش ها معمولا بین 2 تا 5 روز کاری به دست مشتری می رسه.'
        )

    elif call.data == 'Q3':
        bot.send_message(
            call.message.chat.id,
            'هزینه ارسال بر اساس وزن سفارش و شهر مقصد حساب میشه.'
        )

    elif call.data.startswith('A1:'):

        if call.from_user.id != int(admin_id):
            bot.answer_callback_query(
                call.id,
                'شما اجازه انجام این عملیات را ندارید.',
                show_alert=True
            )
            return

        ticket = int(call.data.split(':')[1])

        bot.answer_callback_query(call.id)

        admin_reply_handler(call, ticket)


    elif call.data.startswith('A2:'):

        if call.from_user.id != int(admin_id):
            bot.answer_callback_query(
                call.id,
                'شما اجازه انجام این عملیات را ندارید.',
                show_alert=True
            )
            return

        ticket = int(call.data.split(':')[1])

        update_request_state(ticket, 'deferred')

        bot.answer_callback_query(call.id)

        bot.send_message(
            admin_id,
            f'Ticket #{ticket} postponed.'
        )


def admin_reply_handler(call, ticket):
    global admin_waiting_for_reply

    if admin_waiting_for_reply:
        bot.send_message(
            call.message.chat.id,
            'Please finish the previous ticket first.'
        )
        return

    admin_waiting_for_reply = True

    msg = bot.send_message(
        call.message.chat.id,
        f'Please type your answer to ticket #{ticket}:'
    )

    bot.register_next_step_handler(
        msg,
        send_support_answer,
        ticket
    )


def send_support_answer(message, ticket):

    if message.from_user.id != int(admin_id):
        return

    global admin_waiting_for_reply

    manager_message = message.text

    if not manager_message or not manager_message.strip():
        bot.send_message(
            message.chat.id,
            'Please send a valid text answer.'
        )
        return

    request = get_request(ticket)

    if request is None:
        bot.send_message(message.chat.id, 'Request not found!')
        return

    user_id, request_content, request_state = request

    if request_state == 'answered':
        bot.send_message(
            message.chat.id,
            'This ticket has already been answered!'
        )
        return

    if request_state == 'closed':
        bot.send_message(
            message.chat.id,
            'This ticket is closed!'
        )
        return
   
    bot.send_message(
        user_id,
        f"""
📩 پاسخ جدید پشتیبانی

🎫 Ticket: {ticket}

📝 متن پیام شما:
{request_content}

📝 پاسخ پشتیبانی:
{manager_message}
        """
    )

    update_request_state(ticket,'answered')


    bot.send_message(
        message.chat.id,
        '✅ Your answer was successfully sent to the customer.'
    )


    admin_waiting_for_reply = False

  

@app.route(f"/{BOT_TOKEN}", methods=["POST"])
def webhook():
    raw = request.get_data().decode("utf-8")
    print(f"📦 Raw update: {raw}")  # Log the full payload
    update = types.Update.de_json(raw)
    print(f"✅ Parsed update: {update}")  # Log the parsed object
    bot.process_new_updates([update])
    return "OK", 200


@app.route("/")
def index():
    return "Bot is running!", 200

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8080)