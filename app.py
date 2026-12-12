import os
from datetime import date, timedelta
from flask import Flask, request, redirect, url_for, render_template_string, abort, jsonify
import psycopg2
from psycopg2 import sql
from psycopg2.extras import RealDictCursor
import requests

from flask_bcrypt import Bcrypt
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user

# Import części wizualnej strony
from ui_templates import BASE_HTML, DETAIL_HTML, AUTH_HTML

app = Flask(__name__)
app.secret_key = os.getenv('APP_SECRET', 'dev-secret')

###### CZĘŚĆ FUNKCJI LOGOWANIA - INICJALIZACJA ######
bcrypt = Bcrypt(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login'

DB_HOST = os.getenv('DB_HOST', '10.254.242.11')
DB_PORT = int(os.getenv('DB_PORT', '5432'))
DB_NAME = os.getenv('DB_NAME', 'dbs2')
DB_USER = os.getenv('DB_USER', 'postgres')
DB_PASSWORD = os.getenv('DB_PASSWORD', 'P0st$Gre$s')

###### STRUKTURA BAZY DANYCH ######
CREATE_TBL_USERS = '''
CREATE TABLE IF NOT EXISTS tbl_users (
    id SERIAL PRIMARY KEY,
    username TEXT UNIQUE NOT NULL,
    password_hash TEXT NOT NULL
);
'''

CREATE_TBL_STORES = '''
CREATE TABLE IF NOT EXISTS tbl_stores (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL,
    store_name TEXT NOT NULL,
    store_url TEXT NOT NULL,
    consumer_key TEXT NOT NULL,
    consumer_secret TEXT NOT NULL,
    CONSTRAINT fk_user FOREIGN KEY(user_id) REFERENCES tbl_users(id) ON DELETE CASCADE
);
'''

CREATE_TBL_ORDERS = '''
CREATE TABLE IF NOT EXISTS tbl_orders (
    id INTEGER,
    store_id INTEGER NOT NULL,
    parent_id INTEGER,
    status TEXT,
    currency TEXT,
    version TEXT,
    prices_include_tax BOOLEAN,
    date_created TIMESTAMP NULL,
    date_modified TIMESTAMP NULL,
    discount_total NUMERIC(12,2),
    discount_tax NUMERIC(12,2),
    shipping_total NUMERIC(12,2),
    shipping_tax NUMERIC(12,2),
    cart_tax NUMERIC(12,2),
    total NUMERIC(12,2),
    total_tax NUMERIC(12,2),
    customer_id INTEGER,
    order_key TEXT,
    billing_first_name TEXT,
    billing_last_name TEXT,
    billing_company TEXT,
    billing_address_1 TEXT,
    billing_address_2 TEXT,
    billing_city TEXT,
    billing_state TEXT,
    billing_postcode TEXT,
    billing_country TEXT,
    billing_email TEXT,
    billing_phone TEXT,
    shipping_first_name TEXT,
    shipping_last_name TEXT,
    shipping_company TEXT,
    shipping_address_1 TEXT,
    shipping_address_2 TEXT,
    shipping_city TEXT,
    shipping_state TEXT,
    shipping_postcode TEXT,
    shipping_country TEXT,
    shipping_phone TEXT,
    shipping_method_title TEXT,
    payment_method TEXT,
    payment_method_title TEXT,
    transaction_id TEXT,
    customer_ip_address TEXT,
    customer_user_agent TEXT,
    created_via TEXT,
    customer_note TEXT,
    date_completed TIMESTAMP NULL,
    date_paid TIMESTAMP NULL,
    cart_hash TEXT,
    number TEXT,
    payment_url TEXT,
    is_editable BOOLEAN,
    needs_payment BOOLEAN,
    needs_processing BOOLEAN,
    PRIMARY KEY (id, store_id),
    CONSTRAINT fk_store FOREIGN KEY(store_id) REFERENCES tbl_stores(id) ON DELETE CASCADE
);
'''

CREATE_TBL_ORDER_ITEMS = '''
CREATE TABLE IF NOT EXISTS tbl_order_items (
    id INTEGER PRIMARY KEY,
    order_id INTEGER NOT NULL,
    store_id INTEGER NOT NULL,
    name TEXT,
    product_id INTEGER,
    variation_id INTEGER,
    quantity INTEGER,
    subtotal NUMERIC(12,2),
    subtotal_tax NUMERIC(12,2),
    total NUMERIC(12,2),
    total_tax NUMERIC(12,2),
    sku TEXT,
    global_unique_id TEXT,
    price NUMERIC(12,2),
    CONSTRAINT fk_order_store FOREIGN KEY(order_id, store_id) REFERENCES tbl_orders(id, store_id) ON DELETE CASCADE
);
'''


###### LOGOWANIE SYSTEMOWE ######
class User(UserMixin):
    def __init__(self, id, username):
        self.id = id
        self.username = username


@login_manager.user_loader
def load_user(user_id):
    if not user_id:
        return None
    try:
        conn = db_connection()
        try:
            with conn.cursor() as cur:
                cur.execute("SELECT id, username FROM tbl_users WHERE id = %s", (user_id,))
                row = cur.fetchone()
                if row:
                    return User(row['id'], row['username'])
        finally:
            conn.close()
    except Exception as e:
        print(f"[DEBUG] load_user błąd: {e}")
        return None
    return None


###### POŁĄCZENIA BAZODANOWE ######
def admin_connection():
    return psycopg2.connect(
        host=DB_HOST, port=DB_PORT, user=DB_USER, password=DB_PASSWORD,
        dbname='postgres', connect_timeout=20
    )


def db_connection(dbname=None):
    return psycopg2.connect(
        host=DB_HOST, port=DB_PORT, user=DB_USER, password=DB_PASSWORD,
        dbname=dbname or DB_NAME, cursor_factory=RealDictCursor, connect_timeout=20
    )


def ensure_database_exists():
    conn = admin_connection()
    conn.autocommit = True
    try:
        with conn.cursor() as cur:
            cur.execute('SELECT 1 FROM pg_database WHERE datname = %s', (DB_NAME,))
            if not cur.fetchone():
                cur.execute(sql.SQL('CREATE DATABASE {}').format(sql.Identifier(DB_NAME)))
                return 'Baza danych została utworzona.'
            return 'Baza danych już istnieje.'
    finally:
        conn.close()


def initialize_database():
    msg = ensure_database_exists()
    conn = db_connection()
    try:
        with conn:
            with conn.cursor() as cur:
                cur.execute(CREATE_TBL_USERS)
                cur.execute(CREATE_TBL_STORES)
                cur.execute(CREATE_TBL_ORDERS)
                cur.execute(CREATE_TBL_ORDER_ITEMS)
                cur.execute("ALTER TABLE tbl_orders ADD COLUMN IF NOT EXISTS shipping_method_title TEXT;")
        return msg + ' Tabele struktury wielosklepowej zostały sprawdzone.'
    finally:
        conn.close()


###### POZOSTAŁE FUNKCJE LOGIKI SYSTEMU ######
def get_user_stores(user_id):
    conn = db_connection()
    try:
        with conn.cursor() as cur:
            cur.execute('SELECT * FROM tbl_stores WHERE user_id = %s ORDER BY id DESC', (user_id,))
            return cur.fetchall()
    finally:
        conn.close()


def fetch_orders_from_store(store):
    url = f"{store['store_url'].rstrip('/')}/wp-json/wc/v3/orders"
    resp = requests.get(
        url,
        auth=(store['consumer_key'], store['consumer_secret']),
        timeout=30,
        params={'per_page': 50}
    )
    resp.raise_for_status()
    return resp.json()


def save_orders(conn, store_id, orders):
    with conn.cursor() as cur:
        for o in orders:
            b = o.get('billing', {})
            s = o.get('shipping', {})
            shipping_lines = o.get('shipping_lines') or []
            shipping_method_title = ', '.join(
                sl.get('method_title') for sl in shipping_lines if sl.get('method_title')
            ) or 'Brak informacji'

            cur.execute('''
                INSERT INTO tbl_orders (
                    id, store_id, parent_id, status, currency, version, prices_include_tax, date_created, date_modified,
                    discount_total, discount_tax, shipping_total, shipping_tax, cart_tax, total, total_tax,
                    customer_id, order_key, billing_first_name, billing_last_name, billing_company,
                    billing_address_1, billing_address_2, billing_city, billing_state, billing_postcode,
                    billing_country, billing_email, billing_phone, shipping_first_name, shipping_last_name,
                    shipping_company, shipping_address_1, shipping_address_2, shipping_city, shipping_state,
                    shipping_postcode, shipping_country, shipping_phone, shipping_method_title, payment_method, payment_method_title,
                    transaction_id, customer_ip_address, customer_user_agent, created_via, customer_note,
                    date_completed, date_paid, cart_hash, number, payment_url, is_editable, needs_payment, needs_processing
                ) VALUES (
                    %(id)s, %(store_id)s, %(parent_id)s, %(status)s, %(currency)s, %(version)s, %(prices_include_tax)s, %(date_created)s, %(date_modified)s,
                    %(discount_total)s, %(discount_tax)s, %(shipping_total)s, %(shipping_tax)s, %(cart_tax)s, %(total)s, %(total_tax)s,
                    %(customer_id)s, %(order_key)s, %(billing_first_name)s, %(billing_last_name)s, %(billing_company)s,
                    %(billing_address_1)s, %(billing_address_2)s, %(billing_city)s, %(billing_state)s, %(billing_postcode)s,
                    %(billing_country)s, %(billing_email)s, %(billing_phone)s, %(shipping_first_name)s, %(shipping_last_name)s,
                    %(shipping_company)s, %(shipping_address_1)s, %(shipping_address_2)s, %(shipping_city)s, %(shipping_state)s,
                    %(shipping_postcode)s, %(shipping_country)s, %(shipping_phone)s, %(shipping_method_title)s, %(payment_method)s, %(payment_method_title)s,
                    %(transaction_id)s, %(customer_ip_address)s, %(customer_user_agent)s, %(created_via)s, %(customer_note)s,
                    %(date_completed)s, %(date_paid)s, %(cart_hash)s, %(number)s, %(payment_url)s, %(is_editable)s, %(needs_payment)s, %(needs_processing)s
                )
                ON CONFLICT (id, store_id) DO UPDATE SET
                    status = EXCLUDED.status,
                    currency = EXCLUDED.currency,
                    total = EXCLUDED.total,
                    total_tax = EXCLUDED.total_tax,
                    shipping_total = EXCLUDED.shipping_total,
                    shipping_tax = EXCLUDED.shipping_tax,
                    shipping_method_title = EXCLUDED.shipping_method_title,
                    date_modified = EXCLUDED.date_modified,
                    billing_first_name = EXCLUDED.billing_first_name,
                    billing_last_name = EXCLUDED.billing_last_name,
                    billing_email = EXCLUDED.billing_email,
                    payment_method_title = EXCLUDED.payment_method_title,
                    needs_payment = EXCLUDED.needs_payment,
                    needs_processing = EXCLUDED.needs_processing
            ''', {
                'id': o.get('id'), 'store_id': store_id, 'parent_id': o.get('parent_id'), 'status': o.get('status'),
                'currency': o.get('currency'),
                'version': o.get('version'), 'prices_include_tax': o.get('prices_include_tax'),
                'date_created': o.get('date_created'),
                'date_modified': o.get('date_modified'), 'discount_total': o.get('discount_total') or 0,
                'discount_tax': o.get('discount_tax') or 0,
                'shipping_total': o.get('shipping_total') or 0, 'shipping_tax': o.get('shipping_tax') or 0,
                'cart_tax': o.get('cart_tax') or 0,
                'total': o.get('total') or 0, 'total_tax': o.get('total_tax') or 0, 'customer_id': o.get('customer_id'),
                'order_key': o.get('order_key'),
                'billing_first_name': b.get('first_name'), 'billing_last_name': b.get('last_name'),
                'billing_company': b.get('company'),
                'billing_address_1': b.get('address_1'), 'billing_address_2': b.get('address_2'),
                'billing_city': b.get('city'), 'billing_state': b.get('state'),
                'billing_postcode': b.get('postcode'), 'billing_country': b.get('country'),
                'billing_email': b.get('email'), 'billing_phone': b.get('phone'),
                'shipping_first_name': s.get('first_name'), 'shipping_last_name': s.get('last_name'),
                'shipping_company': s.get('company'),
                'shipping_address_1': s.get('address_1'), 'shipping_address_2': s.get('address_2'),
                'shipping_city': s.get('city'), 'shipping_state': s.get('state'),
                'shipping_postcode': s.get('postcode'), 'shipping_country': s.get('country'),
                'shipping_phone': s.get('phone'),
                'shipping_method_title': shipping_method_title,
                'payment_method': o.get('payment_method'), 'payment_method_title': o.get('payment_method_title'),
                'transaction_id': o.get('transaction_id'),
                'customer_ip_address': o.get('customer_ip_address'),
                'customer_user_agent': o.get('customer_user_agent'), 'created_via': o.get('created_via'),
                'customer_note': o.get('customer_note'), 'date_completed': o.get('date_completed'),
                'date_paid': o.get('date_paid'),
                'cart_hash': o.get('cart_hash'), 'number': o.get('number'), 'payment_url': o.get('payment_url'),
                'is_editable': o.get('is_editable'), 'needs_payment': o.get('needs_payment'),
                'needs_processing': o.get('needs_processing')
            })


def save_order_items(conn, store_id, orders):
    with conn.cursor() as cur:
        for o in orders:
            order_id = o.get('id')
            for item in o.get('line_items', []):
                cur.execute('''
                    INSERT INTO tbl_order_items (id, order_id, store_id, name, product_id, variation_id, quantity, subtotal, subtotal_tax, total, total_tax, sku, global_unique_id, price)
                    VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
                    ON CONFLICT (id) DO UPDATE SET
                        order_id = EXCLUDED.order_id,
                        store_id = EXCLUDED.store_id,
                        name = EXCLUDED.name,
                        quantity = EXCLUDED.quantity,
                        total = EXCLUDED.total,
                        price = EXCLUDED.price,
                        sku = EXCLUDED.sku
                ''', (
                    item.get('id'), order_id, store_id, item.get('name'), item.get('product_id'),
                    item.get('variation_id'), item.get('quantity'),
                    item.get('subtotal') or 0, item.get('subtotal_tax') or 0, item.get('total') or 0,
                    item.get('total_tax') or 0,
                    item.get('sku'), item.get('global_unique_id'), item.get('price') or 0
                ))


def get_stats(user_id):
    try:
        conn = db_connection()
        try:
            with conn.cursor() as cur:
                cur.execute('''
                    SELECT COUNT(o.id) AS c, COALESCE(SUM(o.total),0) AS s 
                    FROM tbl_orders o
                    JOIN tbl_stores s ON o.store_id = s.id
                    WHERE s.user_id = %s
                ''', (user_id,))
                a = cur.fetchone()

                cur.execute('''
                    SELECT COUNT(it.id) AS c 
                    FROM tbl_order_items it
                    JOIN tbl_stores s ON it.store_id = s.id
                    WHERE s.user_id = %s
                ''', (user_id,))
                b = cur.fetchone()
                return {'orders_count': a['c'], 'items_count': b['c'], 'total_sum': a['s']}
        finally:
            conn.close()
    except Exception:
        return {'orders_count': 0, 'items_count': 0, 'total_sum': 0}


def get_orders(user_id, limit=100):
    conn = db_connection()
    try:
        with conn.cursor() as cur:
            cur.execute('''
                SELECT o.id, o.store_id, o.status, o.date_created, o.total, o.currency, 
                       o.billing_first_name, o.billing_last_name, o.payment_method_title, st.store_name
                FROM tbl_orders o
                JOIN tbl_stores st ON o.store_id = st.id
                WHERE st.user_id = %s 
                ORDER BY o.date_created DESC NULLS LAST LIMIT %s
            ''', (user_id, limit))
            return cur.fetchall()
    finally:
        conn.close()


def get_order_detail(user_id, order_id, store_id):
    conn = db_connection()
    try:
        with conn.cursor() as cur:
            cur.execute('''
                SELECT o.*, s.store_name, s.store_url 
                FROM tbl_orders o
                JOIN tbl_stores s ON o.store_id = s.id
                WHERE o.id = %s AND o.store_id = %s AND s.user_id = %s
            ''', (order_id, store_id, user_id))
            order = cur.fetchone()
            if not order:
                return None, []

            cur.execute('SELECT * FROM tbl_order_items WHERE order_id = %s AND store_id = %s ORDER BY id',
                        (order_id, store_id))
            items = cur.fetchall()
            return order, items
    finally:
        conn.close()


def get_order_statistics(user_id, date_from, date_to, store_id=None):
    conn = db_connection()
    try:
        conditions = [
            "st.user_id = %s",
            "o.date_created >= %s",
            "o.date_created < (%s::date + INTERVAL '1 day')"
        ]
        params = [user_id, date_from, date_to]
        if store_id:
            conditions.append("o.store_id = %s")
            params.append(store_id)

        where_sql = " AND ".join(conditions)

        def run_queries():
            with conn.cursor() as cur:
                cur.execute(f'''
                    SELECT
                        COUNT(o.id) AS orders_count,
                        COALESCE(SUM(COALESCE(o.total, 0)), 0) AS total_revenue,
                        COALESCE(SUM(COALESCE(o.shipping_total, 0) + COALESCE(o.shipping_tax, 0)), 0) AS shipping_sum,
                        COALESCE(SUM(COALESCE(o.total, 0) - COALESCE(o.shipping_total, 0) - COALESCE(o.shipping_tax, 0)), 0) AS products_total,
                        COALESCE(AVG(COALESCE(o.total, 0)), 0) AS avg_order_value,
                        COALESCE(MAX(NULLIF(o.currency, '')), 'PLN') AS currency
                    FROM tbl_orders o
                    JOIN tbl_stores st ON o.store_id = st.id
                    WHERE {where_sql}
                ''', params)
                kpi = cur.fetchone()

                cur.execute(f'''
                    SELECT COALESCE(SUM(it.quantity), 0) AS items_qty
                    FROM tbl_order_items it
                    JOIN tbl_orders o ON it.order_id = o.id AND it.store_id = o.store_id
                    JOIN tbl_stores st ON o.store_id = st.id
                    WHERE {where_sql}
                ''', params)
                items_row = cur.fetchone()

                cur.execute(f'''
                    SELECT
                        DATE(o.date_created) AS day,
                        COUNT(o.id) AS orders_count,
                        COALESCE(SUM(COALESCE(o.total, 0) - COALESCE(o.shipping_total, 0) - COALESCE(o.shipping_tax, 0)), 0) AS products_sum,
                        COALESCE(SUM(COALESCE(o.total, 0)), 0) AS total_sum
                    FROM tbl_orders o
                    JOIN tbl_stores st ON o.store_id = st.id
                    WHERE {where_sql}
                    GROUP BY DATE(o.date_created)
                    ORDER BY day ASC
                ''', params)
                daily = cur.fetchall()

                cur.execute(f'''
                    SELECT
                        COALESCE(NULLIF(o.shipping_method_title, ''), 'Brak (pobierz zamówienia ponownie)') AS method,
                        COUNT(o.id) AS cnt,
                        COALESCE(SUM(COALESCE(o.shipping_total, 0) + COALESCE(o.shipping_tax, 0)), 0) AS cost_sum
                    FROM tbl_orders o
                    JOIN tbl_stores st ON o.store_id = st.id
                    WHERE {where_sql}
                    GROUP BY method
                    ORDER BY cnt DESC
                ''', params)
                shipping_methods = cur.fetchall()

                cur.execute(f'''
                    SELECT
                        COALESCE(NULLIF(o.payment_method_title, ''), 'Brak danych') AS method,
                        COUNT(o.id) AS cnt
                    FROM tbl_orders o
                    JOIN tbl_stores st ON o.store_id = st.id
                    WHERE {where_sql}
                    GROUP BY method
                    ORDER BY cnt DESC
                ''', params)
                payment_methods = cur.fetchall()

                cur.execute(f'''
                    SELECT
                        COALESCE(NULLIF(o.status, ''), 'brak') AS status,
                        COUNT(o.id) AS cnt
                    FROM tbl_orders o
                    JOIN tbl_stores st ON o.store_id = st.id
                    WHERE {where_sql}
                    GROUP BY status
                    ORDER BY cnt DESC
                ''', params)
                statuses = cur.fetchall()

                cur.execute(f'''
                    SELECT
                        it.name,
                        COALESCE(SUM(it.quantity), 0) AS qty,
                        COALESCE(SUM(COALESCE(it.total, 0) + COALESCE(it.total_tax, 0)), 0) AS revenue
                    FROM tbl_order_items it
                    JOIN tbl_orders o ON it.order_id = o.id AND it.store_id = o.store_id
                    JOIN tbl_stores st ON o.store_id = st.id
                    WHERE {where_sql}
                    GROUP BY it.name
                    ORDER BY qty DESC, revenue DESC
                    LIMIT 5
                ''', params)
                top_products = cur.fetchall()

            return {
                'kpi': {
                    'orders_count': int(kpi['orders_count']),
                    'items_qty': int(items_row['items_qty']),
                    'products_total': round(float(kpi['products_total']), 2),
                    'total_revenue': round(float(kpi['total_revenue']), 2),
                    'shipping_sum': round(float(kpi['shipping_sum']), 2),
                    'avg_order_value': round(float(kpi['avg_order_value']), 2),
                    'currency': kpi['currency'] or 'PLN',
                },
                'daily': {
                    'labels': [r['day'].strftime('%Y-%m-%d') for r in daily],
                    'products_sum': [round(float(r['products_sum']), 2) for r in daily],
                    'total_sum': [round(float(r['total_sum']), 2) for r in daily],
                    'orders_count': [int(r['orders_count']) for r in daily],
                },
                'shipping': {
                    'labels': [r['method'] for r in shipping_methods],
                    'counts': [int(r['cnt']) for r in shipping_methods],
                    'costs': [round(float(r['cost_sum']), 2) for r in shipping_methods],
                },
                'payments': {
                    'labels': [r['method'] for r in payment_methods],
                    'counts': [int(r['cnt']) for r in payment_methods],
                },
                'statuses': {
                    'labels': [r['status'] for r in statuses],
                    'counts': [int(r['cnt']) for r in statuses],
                },
                'top_products': [
                    {
                        'name': r['name'],
                        'qty': int(r['qty']),
                        'revenue': round(float(r['revenue']), 2),
                    }
                    for r in top_products
                ]
            }

        try:
            return run_queries()
        except psycopg2.Error as db_err:
            if getattr(db_err, 'pgcode', None) == '42703':
                conn.rollback()
                with conn:
                    with conn.cursor() as cur:
                        cur.execute("ALTER TABLE tbl_orders ADD COLUMN IF NOT EXISTS shipping_method_title TEXT;")
                return run_queries()
            raise
    finally:
        conn.close()


###### WIDOKI LOGOWANIA / REJESTRACJI ######
@app.route('/register', methods=['GET', 'POST'])
def register():
    msg = None
    if request.method == 'POST':
        try:
            initialize_database()
            username = request.form.get('username')
            password = request.form.get('password')

            hashed_pw = bcrypt.generate_password_hash(password).decode('utf-8')
            conn = db_connection()
            with conn:
                with conn.cursor() as cur:
                    cur.execute("INSERT INTO tbl_users (username, password_hash) VALUES (%s, %s)",
                                (username, hashed_pw))
            return redirect(url_for('login', msg="Konto zostało pomyślnie utworzone! Zaloguj się."))
        except Exception as e:
            msg = f"Błąd rejestracji (prawdopodobnie użytkownik istnieje): {e}"
    return render_template_string(AUTH_HTML, title="Rejestracja", msg=msg)


@app.route('/login', methods=['GET', 'POST'])
def login():
    msg = request.args.get('msg')
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')

        conn = db_connection()
        try:
            with conn.cursor() as cur:
                cur.execute("SELECT id, username, password_hash FROM tbl_users WHERE username = %s", (username,))
                user_data = cur.fetchone()

                if user_data and bcrypt.check_password_hash(user_data['password_hash'], password):
                    user = User(user_data['id'], user_data['username'])
                    login_user(user)
                    return redirect(url_for('index'))
                else:
                    msg = "Błędny login lub hasło!"
        finally:
            conn.close()
    return render_template_string(AUTH_HTML, title="Logowanie", msg=msg)


@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('login'))


###### NOWA TRASA: ZMIANA HASŁA KOTA UŻYTKOWNIKA ######
@app.post('/user/change-password')
@login_required
def change_password():
    current_password = request.form.get('current_password')
    new_password = request.form.get('new_password')

    conn = db_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT password_hash FROM tbl_users WHERE id = %s", (current_user.id,))
            user_data = cur.fetchone()

            if user_data and bcrypt.check_password_hash(user_data['password_hash'], current_password):
                new_hashed = bcrypt.generate_password_hash(new_password).decode('utf-8')
                with conn:
                    with conn.cursor() as update_cur:
                        update_cur.execute("UPDATE tbl_users SET password_hash = %s WHERE id = %s",
                                           (new_hashed, current_user.id))
                return redirect(url_for('index', message="Hasło zostało pomyślnie zmienione!", category="ok"))
            else:
                return redirect(url_for('index', message="Obecne hasło jest niepoprawne!", category="err"))
    except Exception as e:
        return redirect(url_for('index', message=f"Błąd zmiany hasła: {e}", category="err"))
    finally:
        conn.close()


###### NOWA TRASA: USUWANIE JEDNEGO SKLEPU ######
@app.post('/store/delete/<int:store_id>')
@login_required
def delete_store(store_id):
    conn = db_connection()
    try:
        with conn:
            with conn.cursor() as cur:
                # Sprawdzamy czy sklep należy do aktualnego użytkownika
                cur.execute("SELECT store_name FROM tbl_stores WHERE id = %s AND user_id = %s",
                            (store_id, current_user.id))
                store = cur.fetchone()
                if not store:
                    return redirect(
                        url_for('index', message="Nie masz uprawnień do usunięcia tego sklepu.", category="err"))

                # Usuwamy sklep (kaskada usunie zamówienia i przedmioty z nim powiązane)
                cur.execute("DELETE FROM tbl_stores WHERE id = %s", (store_id,))
        return redirect(
            url_for('index', message=f"Sklep \"{store['store_name']}\" został pomyślnie usunięty.", category="ok"))
    except Exception as e:
        return redirect(url_for('index', message=f"Błąd podczas usuwania sklepu: {e}", category="err"))
    finally:
        conn.close()


###### NOWA TRASA: TEST POŁĄCZENIA ZE SKLEPEM ######
@app.post('/store/test/<int:store_id>')
@login_required
def test_store(store_id):
    conn = db_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM tbl_stores WHERE id = %s AND user_id = %s", (store_id, current_user.id))
            store = cur.fetchone()
            if not store:
                return redirect(url_for('index', message="Nie znaleziono wybranego sklepu.", category="err"))

            # Próba wysłania testowego żądania (pobieramy limit 1 zamówienia jako test)
            url = f"{store['store_url'].rstrip('/')}/wp-json/wc/v3/orders"
            try:
                resp = requests.get(
                    url,
                    auth=(store['consumer_key'], store['consumer_secret']),
                    timeout=10,
                    params={'per_page': 1}
                )
                if resp.status_code == 200:
                    return redirect(url_for('index',
                                            message=f"Połączenie ze sklepem \"{store['store_name']}\" działa prawidłowo! (Status 200 OK)",
                                            category="ok"))
                else:
                    return redirect(url_for('index',
                                            message=f"Serwer sklepu odpowiedział kodem błędu: {resp.status_code}. Sprawdź uprawnienia kluczy API.",
                                            category="warn"))
            except requests.exceptions.RequestException as req_err:
                return redirect(
                    url_for('index', message=f"Nie można nawiązać połączenia z adresem URL. Szczegóły błędu: {req_err}",
                            category="err"))
    finally:
        conn.close()


###### NOWA TRASA: CAŁKOWITY RESET BAZY DANYCH (DROP TABLES) ######
@app.post('/database/drop')
@login_required
def drop_database():
    try:
        logout_user()
        conn = db_connection()
        try:
            with conn:
                with conn.cursor() as cur:
                    cur.execute("DROP TABLE IF EXISTS tbl_order_items CASCADE;")
                    cur.execute("DROP TABLE IF EXISTS tbl_orders CASCADE;")
                    cur.execute("DROP TABLE IF EXISTS tbl_stores CASCADE;")
                    cur.execute("DROP TABLE IF EXISTS tbl_users CASCADE;")
        finally:
            conn.close()

        initialize_database()
        return redirect(url_for('login', msg="Baza danych została całkowicie wyczyszczona. Zarejestruj się ponownie!"))
    except Exception as e:
        return redirect(url_for('login', msg=f"Błąd podczas czyszczenia bazy: {e}"))


###### DODAWANIE SKLEPU ######
@app.post('/store/add')
@login_required
def add_store():
    store_name = request.form.get('store_name')
    store_url = request.form.get('store_url')
    consumer_key = request.form.get('consumer_key')
    consumer_secret = request.form.get('consumer_secret')

    try:
        initialize_database()
        conn = db_connection()
        with conn:
            with conn.cursor() as cur:
                cur.execute('''
                    INSERT INTO tbl_stores (user_id, store_name, store_url, consumer_key, consumer_secret)
                    VALUES (%s, %s, %s, %s, %s)
                ''', (current_user.id, store_name, store_url, consumer_key, consumer_secret))
        return redirect(url_for('index', message=f'Sklep "{store_name}" został pomyślnie dodany!', category='ok'))
    except Exception as e:
        return redirect(url_for('index', message=f'Błąd dodawania sklepu: {e}', category='err'))


###### GŁÓWNY PANEL I ZAMÓWIENIA ######
@app.route('/')
@login_required
def index():
    message = request.args.get('message', '')
    category = request.args.get('category', 'ok')

    try:
        stores = get_user_stores(current_user.id)
        orders = get_orders(current_user.id)
        stats = get_stats(current_user.id)
    except Exception as e:
        return render_template_string(BASE_HTML,
                                      message=f"Błąd bazy danych. Spróbuj użyć przycisku re-inicjalizacji. Szczegóły: {e}",
                                      category='err', stores=[], orders=[],
                                      stats={'orders_count': 0, 'items_count': 0, 'total_sum': 0},
                                      current_user=current_user)

    return render_template_string(
        BASE_HTML, message=message, category=category,
        stores=stores, orders=orders, stats=stats, current_user=current_user
    )


@app.route('/api/orders/stats')
@login_required
def api_order_stats():
    today = date.today()
    date_from = request.args.get('date_from') or (today - timedelta(days=30)).strftime('%Y-%m-%d')
    date_to = request.args.get('date_to') or today.strftime('%Y-%m-%d')
    raw_store_id = request.args.get('store_id', '')
    selected_store_id = int(raw_store_id) if raw_store_id.isdigit() else None

    try:
        d_from = date.fromisoformat(date_from)
        d_to = date.fromisoformat(date_to)
    except ValueError:
        return jsonify({'ok': False, 'error': 'Nieprawidłowy format daty (wymagany YYYY-MM-DD).'}), 400

    if d_from > d_to:
        return jsonify({'ok': False, 'error': 'Data początkowa nie może być późniejsza niż końcowa.'}), 400

    try:
        data = get_order_statistics(current_user.id, date_from, date_to, selected_store_id)
        return jsonify({'ok': True, 'data': data})
    except Exception as e:
        return jsonify({'ok': False, 'error': str(e)}), 500


@app.route('/order/<int:order_id>/<int:store_id>')
@login_required
def order_detail(order_id, store_id):
    try:
        order, items = get_order_detail(current_user.id, order_id, store_id)
    except Exception as e:
        abort(500, description=str(e))
    if not order:
        abort(404)
    return render_template_string(DETAIL_HTML, order=order, items=items, current_user=current_user)


@app.post('/database/create')
@login_required
def create_database():
    try:
        msg = initialize_database()
        return redirect(url_for('index', message=msg, category='ok'))
    except Exception as e:
        return redirect(url_for('index', message=f'Błąd inicjalizacji bazy: {e}', category='err'))


@app.post('/orders/import')
@login_required
def import_orders():
    try:
        initialize_database()
        stores = get_user_stores(current_user.id)
        if not stores:
            return redirect(url_for('index', message='Najpierw dodaj przynajmniej jeden sklep!', category='warn'))

        conn = db_connection()
        total_imported = 0
        try:
            with conn:
                for store in stores:
                    try:
                        orders = fetch_orders_from_store(store)
                        save_orders(conn, store['id'], orders)
                        save_order_items(conn, store['id'], orders)
                        total_imported += len(orders)
                    except Exception as store_err:
                        print(f"Błąd pobierania ze sklepu {store['store_name']}: {store_err}")
        finally:
            conn.close()

        return redirect(url_for('index',
                                message=f'Zakończono synchronizację. Łącznie zaimportowano {total_imported} zamówień ze wszystkich Twoich sklepów.',
                                category='ok'))
    except Exception as e:
        return redirect(url_for('index', message=f'Ogólny błąd importu danych: {e}', category='err'))


if __name__ == '__main__':
    try:
        initialize_database()
    except Exception as e:
        print(f"Uwaga: Nie można połączyć z bazą podczas startu: {e}")

    app.run(host='0.0.0.0', port=7000, debug=True)