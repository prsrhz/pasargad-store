import streamlit as st
import sqlite3
import pandas as pd
from datetime import datetime


# --- تابع خودکار برای ساخت و به‌روزرسانی جدول‌ها در دیتابیس ---
def init_db():
    conn = sqlite3.connect('shop.db')
    cursor = conn.cursor()

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE,
            password TEXT,
            role TEXT
        )
    ''')

    # ساخت ادمین پیش‌فرض اگر وجود نداشته باشد
    cursor.execute('''
        INSERT OR IGNORE INTO users (id, username, password, role) 
        VALUES (1, 'admin', 'admin123', 'admin')
    ''')

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS main_categories (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE
        )
    ''')

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS sub_categories (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            main_category_id INTEGER,
            name TEXT,
            UNIQUE(main_category_id, name),
            FOREIGN KEY (main_category_id) REFERENCES main_categories (id) ON DELETE CASCADE
        )
    ''')

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            sub_category_id INTEGER,
            name TEXT,
            color TEXT,
            stock INTEGER,
            FOREIGN KEY (sub_category_id) REFERENCES sub_categories (id) ON DELETE CASCADE
        )
    ''')

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS audit_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT,
            action TEXT,
            timestamp TEXT
        )
    ''')

    try:
        cursor.execute("ALTER TABLE products ADD COLUMN color TEXT;")
    except sqlite3.OperationalError:
        pass

    conn.commit()
    conn.close()


init_db()


# تابع کمکی برای ثبت تاریخچه فعالیت‌ها
def log_action(username, action):
    conn = sqlite3.connect('shop.db')
    cursor = conn.cursor()
    persian_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    cursor.execute("INSERT INTO audit_logs (username, action, timestamp) VALUES (?, ?, ?)",
                   (username, action, persian_time))
    conn.commit()
    conn.close()


# --- تنظیمات صفحه و استایل‌های سفارشی مدرن ---
st.set_page_config(page_title="پنل مدیریت اپل استور پاسارگاد", layout="wide")

st.markdown("""
    <style>
    /* راست‌چین کردن عناوین و متن‌ها */
    h1, h2, h3, h4, h5, h6, p, label, .stMarkdown {
        direction: rtl;
        text-align: right;
    }

    /* استایل کارت‌های آماری */
    .stMetric {
        background-color: #161616;
        padding: 18px;
        border-radius: 12px;
        border: 1px solid #262626;
        text-align: right;
        box-shadow: 0 4px 12px rgba(0,0,0,0.2);
    }

    /* استایل تب‌ها */
    .stTabs [data-baseweb="tab-list"] {
        gap: 10px;
        direction: rtl;
    }

    .stTabs [data-baseweb="tab"] {
        border-radius: 8px;
        padding-left: 20px;
        padding-right: 20px;
        background-color: #1a1a1a;
        border: 1px solid #333333;
    }

    /* زیباتر شدن سایدبار */
    section[data-testid="stSidebar"] {
        background-color: #0e0e0e;
        border-left: 1px solid #222222;
    }
    </style>
""", unsafe_allow_html=True)

# --- مدیریت حافظه (Session State) ---
if 'logged_in' not in st.session_state:
    st.session_state['logged_in'] = False
    st.session_state['role'] = None
    st.session_state['username'] = None

# ==========================================
# بخش اول: فرم ورود به سیستم (طراحی مدرن و وسط‌چین)
# ==========================================
if st.session_state['logged_in'] == False:
    st.markdown("<br><br>", unsafe_allow_html=True)

    # استفاده از ستون‌ها برای وسط‌چین کردن فرم لاگین
    _, col_center, _ = st.columns([1, 1.2, 1])

    with col_center:
        with st.container(border=True):
            st.markdown("<h2 style='text-align: center; color: #ffffff;'> اپل استور پاسارگاد</h2>",
                        unsafe_allow_html=True)
            st.markdown(
                "<p style='text-align: center; color: #888888; font-size: 14px;'>ورود به سامانه مدیریت انبار</p>",
                unsafe_allow_html=True)
            st.divider()

            username = st.text_input("نام کاربری:")
            password = st.text_input("رمز عبور:", type="password")

            st.markdown("<br>", unsafe_allow_html=True)
            if st.button("ورود به سیستم", use_container_width=True):
                conn = sqlite3.connect('shop.db')
                cursor = conn.cursor()

                try:
                    cursor.execute('SELECT role FROM users WHERE username = ? AND password = ?', (username, password))
                    user = cursor.fetchone()

                    if user:
                        st.session_state['logged_in'] = True
                        st.session_state['role'] = user[0]
                        st.session_state['username'] = username
                        log_action(username, "ورود به سیستم")
                        st.rerun()
                    else:
                        st.error("نام کاربری یا رمز عبور اشتباه است!")
                except Exception as e:
                    st.error(f"خطا در ارتباط با دیتابیس: {e}")

                conn.close()

# ==========================================
# بخش دوم: داشبورد اصلی (بعد از لاگین)
# ==========================================
if st.session_state['logged_in'] == True:

    # --- منوی کناری (Sidebar) شیک‌شده ---
    st.sidebar.markdown("<h3 style='text-align: center; color: #ffffff;'> پاسارگاد</h3>", unsafe_allow_html=True)
    st.sidebar.markdown(
        f"<p style='text-align: center; color: #aaaaaa; font-size: 13px;'>کاربر: <b>{st.session_state['username']}</b> ({st.session_state['role']})</p>",
        unsafe_allow_html=True)
    st.sidebar.divider()

    menu_options = ["مشاهده موجودی"]
    if st.session_state['role'] == 'admin':
        menu_options.extend([
            "➕ افزودن اطلاعات",
            "✏️ ویرایش و حذف",
            "🔄 جابجایی و انتقال",
            "📋 گزارش فعالیت‌ها"
        ])

    choice = st.sidebar.radio("📍 منوی اصلی", menu_options)

    st.sidebar.markdown("<br><br><br>", unsafe_allow_html=True)
    if st.sidebar.button("🚪 خروج از حساب", use_container_width=True):
        log_action(st.session_state['username'], "خروج از سیستم")
        st.session_state['logged_in'] = False
        st.session_state['role'] = None
        st.session_state['username'] = None
        st.rerun()

    # ==========================================
    # صفحه ۱: مشاهده موجودی همراه با جستجو و آمار
    # ==========================================
    if choice == "مشاهده موجودی":
        st.title("📦 موجودی لحظه‌ای انبار")

        conn = sqlite3.connect('shop.db')
        cursor = conn.cursor()

        cursor.execute("SELECT COUNT(*) FROM products")
        total_products = cursor.fetchone()[0]

        cursor.execute("SELECT SUM(stock) FROM products")
        total_stock_res = cursor.fetchone()[0]
        total_stock = total_stock_res if total_stock_res else 0

        cursor.execute("SELECT COUNT(*) FROM main_categories")
        total_mains = cursor.fetchone()[0]

        col1, col2, col3 = st.columns(3)
        col1.metric("تنوع مدل کالاها", total_products)
        col2.metric("مجموع تعداد موجودی", total_stock)
        col3.metric("دسته‌بندی‌های اصلی", total_mains)

        st.divider()

        search_query = st.text_input("🔍 جستجوی سریع کالا (نام مدل یا رنگ):", "")

        if search_query.strip() != "":
            st.subheader(f"نتایج جستجو برای: '{search_query}'")
            cursor.execute('''
                SELECT 
                    main_categories.name AS main_cat,
                    sub_categories.name AS sub_cat,
                    products.name AS prod_name,
                    products.color,
                    products.stock
                FROM products
                JOIN sub_categories ON products.sub_category_id = sub_categories.id
                JOIN main_categories ON sub_categories.main_category_id = main_categories.id
                WHERE products.name LIKE ? OR products.color LIKE ?
            ''', (f'%{search_query}%', f'%{search_query}%'))

            search_results = cursor.fetchall()
            if len(search_results) > 0:
                df_search = pd.DataFrame(search_results,
                                         columns=["دسته‌بندی اصلی", "زیرمجموعه", "نام کالا", "رنگ", "موجودی انبار"])
                st.dataframe(df_search, use_container_width=True, hide_index=True)
            else:
                st.info("هیچ کالایی با این مشخصات یافت نشد.")
        else:
            cursor.execute("SELECT id, name FROM main_categories")
            main_cats = cursor.fetchall()

            if len(main_cats) > 0:
                cat_names = [cat[1] for cat in main_cats]
                tabs = st.tabs([f"📂 {name}" for name in cat_names])

                for i, tab in enumerate(tabs):
                    cat_id = main_cats[i][0]
                    cat_name = main_cats[i][1]

                    with tab:
                        cursor.execute('''
                            SELECT 
                                sub_categories.name AS sub_cat,
                                products.name AS prod_name,
                                products.color,
                                products.stock
                            FROM products
                            JOIN sub_categories ON products.sub_category_id = sub_categories.id
                            WHERE sub_categories.main_category_id = ?
                        ''', (cat_id,))

                        category_products = cursor.fetchall()

                        if len(category_products) > 0:
                            df_cat = pd.DataFrame(category_products,
                                                  columns=["زیرمجموعه", "نام کالا", "رنگ", "موجودی انبار"])
                            st.dataframe(df_cat, use_container_width=True, hide_index=True)
                        else:
                            st.info(f"هنوز هیچ کالایی در دسته‌بندی '{cat_name}' ثبت نشده است.")
            else:
                st.info("هنوز هیچ دسته‌بندی اصلی در سیستم تعریف نشده است.")

        conn.close()

    # ==========================================
    # صفحه ۲: افزودن اطلاعات
    # ==========================================
    elif choice == "➕ افزودن اطلاعات":
        st.title("⚙️ پنل افزودن اطلاعات به انبار")

        tab1, tab2, tab3, tab4 = st.tabs(
            ["افزودن دسته‌بندی اصلی", "افزودن زیرمجموعه", "افزودن کالا", "افزودن کاربر جدید"])

        with tab1:
            st.subheader("تعریف دسته‌بندی اصلی جدید")
            with st.form("add_main_cat_page", clear_on_submit=True):
                new_cat_name = st.text_input("نام دسته‌بندی (مثلاً: آیفون، مک‌بوک):")
                submitted = st.form_submit_button("ثبت دسته‌بندی اصلی")

                if submitted:
                    if new_cat_name.strip() == "":
                        st.error("نام دسته‌بندی نمی‌تواند خالی باشد!")
                    else:
                        conn = sqlite3.connect('shop.db')
                        cursor = conn.cursor()
                        try:
                            cursor.execute("INSERT INTO main_categories (name) VALUES (?)", (new_cat_name.strip(),))
                            conn.commit()
                            log_action(st.session_state['username'], f"افزودن دسته‌بندی اصلی: {new_cat_name}")
                            st.success(f"دسته‌بندی '{new_cat_name}' با موفقیت اضافه شد!")
                        except sqlite3.IntegrityError:
                            st.warning("این دسته‌بندی قبلاً ثبت شده است!")
                        finally:
                            conn.close()

        with tab2:
            st.subheader("تعریف دسته‌بندی فرعی (زیرمجموعه)")
            conn = sqlite3.connect('shop.db')
            cursor = conn.cursor()
            cursor.execute("SELECT id, name FROM main_categories")
            main_cats = cursor.fetchall()
            conn.close()

            if len(main_cats) > 0:
                cat_dict = {cat[1]: cat[0] for cat in main_cats}
                with st.form("add_sub_cat_page", clear_on_submit=True):
                    selected_main_cat = st.selectbox("سردسته اصلی را انتخاب کن:", list(cat_dict.keys()))
                    new_sub_name = st.text_input("نام زیرمجموعه (مثلاً: سری 13، پرو مکس):")
                    submit_sub = st.form_submit_button("ثبت زیرمجموعه")

                    if submit_sub:
                        if new_sub_name.strip() == "":
                            st.error("نام زیرمجموعه نمی‌تواند خالی باشد!")
                        else:
                            conn = sqlite3.connect('shop.db')
                            cursor = conn.cursor()
                            main_id = cat_dict[selected_main_cat]
                            try:
                                cursor.execute("INSERT INTO sub_categories (main_category_id, name) VALUES (?, ?)",
                                               (main_id, new_sub_name.strip()))
                                conn.commit()
                                log_action(st.session_state['username'],
                                           f"افزودن زیرمجموعه {new_sub_name} به دسته {selected_main_cat}")
                                st.success(f"زیرمجموعه '{new_sub_name}' با موفقیت به '{selected_main_cat}' اضافه شد!")
                            except sqlite3.IntegrityError:
                                st.warning(f"این زیرمجموعه قبلاً برای بخش '{selected_main_cat}' ثبت شده است!")
                            finally:
                                conn.close()
            else:
                st.warning("ابتدا باید یک دسته‌بندی اصلی بسازی.")

        with tab3:
            st.subheader("ثبت کالای جدید در انبار")
            conn = sqlite3.connect('shop.db')
            cursor = conn.cursor()
            cursor.execute('''
                SELECT sub_categories.id, main_categories.name, sub_categories.name 
                FROM sub_categories 
                JOIN main_categories ON sub_categories.main_category_id = main_categories.id
            ''')
            sub_cats = cursor.fetchall()
            conn.close()

            if len(sub_cats) > 0:
                sub_dict = {f"{item[1]} ➔ {item[2]}": item[0] for item in sub_cats}
                with st.form("add_prod_page", clear_on_submit=True):
                    selected_sub = st.selectbox("انتخاب زیرمجموعه کالا:", list(sub_dict.keys()))
                    prod_name = st.text_input("مدل دقیق کالا (مثلاً: iPhone 13 128GB):")
                    prod_color = st.text_input("رنگ کالا (مثلاً: مشکی، سفید):")
                    prod_stock = st.number_input("تعداد موجودی در انبار:", min_value=0, step=1)
                    submit_prod = st.form_submit_button("ثبت نهایی کالا")

                    if submit_prod:
                        if prod_name.strip() == "":
                            st.error("نام کالا نمی‌تواند خالی باشد!")
                        else:
                            sub_id = sub_dict[selected_sub]
                            conn = sqlite3.connect('shop.db')
                            cursor = conn.cursor()
                            try:
                                cursor.execute('''
                                    INSERT INTO products (sub_category_id, name, color, stock) 
                                    VALUES (?, ?, ?, ?)
                                ''', (sub_id, prod_name.strip(), prod_color.strip(), int(prod_stock)))
                                conn.commit()
                                log_action(st.session_state['username'],
                                           f"ثبت کالا: {prod_name} ({prod_color}) - تعداد: {prod_stock}")
                                st.success(f"کالای '{prod_name}' با موفقیت ثبت شد!")
                            except Exception as e:
                                st.error(f"خطا در ثبت کالا: {e}")
                            finally:
                                conn.close()
            else:
                st.warning("ابتدا باید حداقل یک 'زیرمجموعه' ایجاد کنی.")

        with tab4:
            st.subheader("تعریف کاربر جدید (ادمین یا ویور)")
            with st.form("add_user_form", clear_on_submit=True):
                new_username = st.text_input("نام کاربری جدید:")
                new_password = st.text_input("رمز عبور جدید:", type="password")
                new_role = st.selectbox("سطح دسترسی:", ["admin", "viewer"])
                submit_user = st.form_submit_button("ایجاد حساب کاربری")

                if submit_user:
                    if new_username.strip() == "" or new_password.strip() == "":
                        st.error("نام کاربری و رمز عبور نمی‌توانند خالی باشند!")
                    else:
                        conn = sqlite3.connect('shop.db')
                        cursor = conn.cursor()
                        try:
                            cursor.execute("INSERT INTO users (username, password, role) VALUES (?, ?, ?)",
                                           (new_username.strip(), new_password.strip(), new_role))
                            conn.commit()
                            log_action(st.session_state['username'],
                                       f"ایجاد کاربر جدید: {new_username} با سطح {new_role}")
                            st.success(f"کاربر '{new_username}' با موفقیت ایجاد شد!")
                        except sqlite3.IntegrityError:
                            st.warning("این نام کاربری قبلاً ثبت شده است!")
                        finally:
                            conn.close()

    # ==========================================
    # صفحه ۳: ویرایش و حذف
    # ==========================================
    elif choice == "✏️ ویرایش و حذف":
        st.title("🛠️ بخش ویرایش و حذف اطلاعات")

        manage_tab = st.radio("انتخاب بخش برای مدیریت:",
                              ["مدیریت کالاها", "مدیریت زیرمجموعه‌ها", "مدیریت دسته‌بندی‌های اصلی"], horizontal=True)
        st.divider()

        if manage_tab == "مدیریت کالاها":
            st.subheader("ویرایش یا حذف کالا")
            conn = sqlite3.connect('shop.db')
            cursor = conn.cursor()
            cursor.execute('''
                SELECT products.id, main_categories.name, sub_categories.name, products.name, products.color, products.stock
                FROM products
                JOIN sub_categories ON products.sub_category_id = sub_categories.id
                JOIN main_categories ON sub_categories.main_category_id = main_categories.id
            ''')
            all_prods = cursor.fetchall()
            conn.close()

            if len(all_prods) > 0:
                prod_dict = {f"[{item[1]} ➔ {item[2]}] {item[3]} (رنگ: {item[4]}، موجودی: {item[5]})": item[0] for item
                             in all_prods}
                selected_label = st.selectbox("انتخاب کالا:", list(prod_dict.keys()))
                prod_id = prod_dict[selected_label]

                conn = sqlite3.connect('shop.db')
                cursor = conn.cursor()
                cursor.execute("SELECT name, color, stock FROM products WHERE id = ?", (prod_id,))
                p_name, p_color, p_stock = cursor.fetchone()
                conn.close()

                action = st.radio("عملیات:", ["ویرایش مشخصات", "حذف کالا"], horizontal=True, key="prod_act")

                if action == "ویرایش مشخصات":
                    with st.form("edit_p_form"):
                        n_name = st.text_input("نام کالا:", value=p_name)
                        n_color = st.text_input("رنگ کالا:", value=p_color)
                        n_stock = st.number_input("موجودی:", min_value=0, value=int(p_stock), step=1)
                        if st.form_submit_button("ذخیره تغییرات"):
                            conn = sqlite3.connect('shop.db')
                            cursor = conn.cursor()
                            cursor.execute("UPDATE products SET name=?, color=?, stock=? WHERE id=?",
                                           (n_name.strip(), n_color.strip(), int(n_stock), prod_id))
                            conn.commit()
                            conn.close()
                            log_action(st.session_state['username'], f"ویرایش کالا ID:{prod_id} به نام {n_name}")
                            st.success("کالا با موفقیت ویرایش شد!")
                            st.rerun()
                else:
                    if st.button("🗑️ حذف این کالا", type="primary"):
                        conn = sqlite3.connect('shop.db')
                        cursor = conn.cursor()
                        cursor.execute("DELETE FROM products WHERE id=?", (prod_id,))
                        conn.commit()
                        conn.close()
                        log_action(st.session_state['username'], f"حذف کالا ID:{prod_id}")
                        st.success("کالا حذف شد!")
                        st.rerun()
            else:
                st.info("هیچ کالایی وجود ندارد.")

        elif manage_tab == "مدیریت زیرمجموعه‌ها":
            st.subheader("ویرایش یا حذف زیرمجموعه")
            conn = sqlite3.connect('shop.db')
            cursor = conn.cursor()
            cursor.execute('''
                SELECT sub_categories.id, main_categories.name, sub_categories.name 
                FROM sub_categories 
                JOIN main_categories ON sub_categories.main_category_id = main_categories.id
            ''')
            all_subs = cursor.fetchall()
            conn.close()

            if len(all_subs) > 0:
                sub_dict = {f"📂 {item[1]} ➔ {item[2]}": item[0] for item in all_subs}
                selected_sub_label = st.selectbox("انتخاب زیرمجموعه:", list(sub_dict.keys()))
                sub_id = sub_dict[selected_sub_label]

                conn = sqlite3.connect('shop.db')
                cursor = conn.cursor()
                cursor.execute("SELECT name FROM sub_categories WHERE id = ?", (sub_id,))
                sub_name = cursor.fetchone()[0]
                conn.close()

                sub_action = st.radio("عملیات:", ["ویرایش نام زیرمجموعه", "حذف زیرمجموعه (و تمام کالاهای آن)"],
                                      horizontal=True, key="sub_act")

                if sub_action == "ویرایش نام زیرمجموعه":
                    with st.form("edit_sub_form"):
                        new_sub_title = st.text_input("نام جدید:", value=sub_name)
                        if st.form_submit_button("ذخیره نام جدید"):
                            conn = sqlite3.connect('shop.db')
                            cursor = conn.cursor()
                            try:
                                cursor.execute("UPDATE sub_categories SET name=? WHERE id=?",
                                               (new_sub_title.strip(), sub_id))
                                conn.commit()
                                log_action(st.session_state['username'],
                                           f"ویرایش زیرمجموعه ID:{sub_id} به نام {new_sub_title}")
                                st.success("نام زیرمجموعه ویرایش شد!")
                                st.rerun()
                            except sqlite3.IntegrityError:
                                st.warning("این نام تکراری است!")
                            finally:
                                conn.close()
                else:
                    if st.button("🗑️ حذف زیرمجموعه و اقلام زیرمجموعه", type="primary"):
                        conn = sqlite3.connect('shop.db')
                        cursor = conn.cursor()
                        cursor.execute("DELETE FROM sub_categories WHERE id=?", (sub_id,))
                        conn.commit()
                        conn.close()
                        log_action(st.session_state['username'], f"حذف زیرمجموعه ID:{sub_id}")
                        st.success("زیرمجموعه حذف شد!")
                        st.rerun()
            else:
                st.info("هیچ زیرمجموعه‌ای وجود ندارد.")

        elif manage_tab == "مدیریت دسته‌بندی‌های اصلی":
            st.subheader("ویرایش یا حذف دسته‌بندی اصلی")
            conn = sqlite3.connect('shop.db')
            cursor = conn.cursor()
            cursor.execute("SELECT id, name FROM main_categories")
            all_mains = cursor.fetchall()
            conn.close()

            if len(all_mains) > 0:
                main_dict = {item[1]: item[0] for item in all_mains}
                selected_main_label = st.selectbox("انتخاب دسته‌بندی اصلی:", list(main_dict.keys()))
                main_id = main_dict[selected_main_label]

                main_action = st.radio("عملیات:",
                                       ["ویرایش نام دسته‌بندی", "حذف دسته‌بندی (و تمام زیرمجموعه‌ها و کالاها)"],
                                       horizontal=True, key="main_act")

                if main_action == "ویرایش نام دسته‌بندی":
                    with st.form("edit_main_form"):
                        new_main_title = st.text_input("نام جدید:", value=selected_main_label)
                        if st.form_submit_button("ذخیره تغییرات"):
                            conn = sqlite3.connect('shop.db')
                            cursor = conn.cursor()
                            try:
                                cursor.execute("UPDATE main_categories SET name=? WHERE id=?",
                                               (new_main_title.strip(), main_id))
                                conn.commit()
                                log_action(st.session_state['username'],
                                           f"ویرایش دسته اصلی ID:{main_id} به نام {new_main_title}")
                                st.success("نام دسته‌بندی اصلی ویرایش شد!")
                                st.rerun()
                            except sqlite3.IntegrityError:
                                st.warning("این نام تکراری است!")
                            finally:
                                conn.close()
                else:
                    if st.button("🗑️ حذف کامل این دسته اصلی و محتویات آن", type="primary"):
                        conn = sqlite3.connect('shop.db')
                        cursor = conn.cursor()
                        cursor.execute("DELETE FROM main_categories WHERE id=?", (main_id,))
                        conn.commit()
                        conn.close()
                        log_action(st.session_state['username'], f"حذف دسته اصلی ID:{main_id}")
                        st.success("دسته‌بندی اصلی با موفقیت حذف شد!")
                        st.rerun()
            else:
                st.info("هیچ دسته‌بندی اصلی وجود ندارد.")

    # ==========================================
    # صفحه ۴: جابجایی و انتقال
    # ==========================================
    elif choice == "🔄 جابجایی و انتقال":
        st.title("🔄 جابجایی کالاها و زیرمجموعه‌ها بین دسته‌ها")

        move_tab = st.radio("نوع انتقال:", ["انتقال کالا به زیرمجموعه دیگر", "انتقال زیرمجموعه به سردسته دیگر"],
                            horizontal=True)
        st.divider()

        if move_tab == "انتقال کالا به زیرمجموعه دیگر":
            st.subheader("انتقال کالا به یک زیرمجموعه جدید")

            conn = sqlite3.connect('shop.db')
            cursor = conn.cursor()
            cursor.execute('''
                SELECT products.id, main_categories.name, sub_categories.name, products.name, products.color 
                FROM products
                JOIN sub_categories ON products.sub_category_id = sub_categories.id
                JOIN main_categories ON sub_categories.main_category_id = main_categories.id
            ''')
            prods = cursor.fetchall()

            cursor.execute('''
                SELECT sub_categories.id, main_categories.name, sub_categories.name 
                FROM sub_categories 
                JOIN main_categories ON sub_categories.main_category_id = main_categories.id
            ''')
            subs = cursor.fetchall()
            conn.close()

            if len(prods) > 0 and len(subs) > 0:
                prod_dict = {f"[{item[1]} ➔ {item[2]}] {item[3]} (رنگ: {item[4]})": item[0] for item in prods}
                sub_dict = {f"{item[1]} ➔ {item[2]}": item[0] for item in subs}

                with st.form("move_prod_form"):
                    sel_p = st.selectbox("انتخاب کالا برای جابجایی:", list(prod_dict.keys()))
                    sel_target_sub = st.selectbox("انتخاب زیرمجموعه مقصد:", list(sub_dict.keys()))

                    if st.form_submit_button("انتقال کالا"):
                        p_id = prod_dict[sel_p]
                        t_sub_id = sub_dict[sel_target_sub]

                        conn = sqlite3.connect('shop.db')
                        cursor = conn.cursor()
                        cursor.execute("UPDATE products SET sub_category_id = ? WHERE id = ?", (t_sub_id, p_id))
                        conn.commit()
                        conn.close()
                        log_action(st.session_state['username'], f"جابجایی کالا ID:{p_id} به زیرمجموعه ID:{t_sub_id}")
                        st.success("کالا با موفقیت به زیرمجموعه جدید منتقل شد!")
                        st.rerun()
            else:
                st.warning("کالا یا زیرمجموعه کافی برای انتقال وجود ندارد.")

        elif move_tab == "انتقال زیرمجموعه به سردسته دیگر":
            st.subheader("انتقال یک زیرمجموعه به دسته‌بندی اصلی دیگر")

            conn = sqlite3.connect('shop.db')
            cursor = conn.cursor()
            cursor.execute('''
                SELECT sub_categories.id, main_categories.name, sub_categories.name 
                FROM sub_categories 
                JOIN main_categories ON sub_categories.main_category_id = main_categories.id
            ''')
            subs = cursor.fetchall()

            cursor.execute("SELECT id, name FROM main_categories")
            mains = cursor.fetchall()
            conn.close()

            if len(subs) > 0 and len(mains) > 0:
                sub_dict = {f"📂 {item[1]} ➔ {item[2]}": item[0] for item in subs}
                main_dict = {item[1]: item[0] for item in mains}

                with st.form("move_sub_form"):
                    sel_s = st.selectbox("انتخاب زیرمجموعه برای انتقال:", list(sub_dict.keys()))
                    sel_target_main = st.selectbox("انتخاب دسته‌بندی اصلی مقصد:", list(main_dict.keys()))

                    if st.form_submit_button("انتقال زیرمجموعه"):
                        s_id = sub_dict[sel_s]
                        t_main_id = main_dict[sel_target_main]

                        conn = sqlite3.connect('shop.db')
                        cursor = conn.cursor()
                        try:
                            cursor.execute("UPDATE sub_categories SET main_category_id = ? WHERE id = ?",
                                           (t_main_id, s_id))
                            conn.commit()
                            log_action(st.session_state['username'],
                                       f"جابجایی زیرمجموعه ID:{s_id} به دسته اصلی ID:{t_main_id}")
                            st.success("زیرمجموعه با موفقیت به دسته‌بندی اصلی جدید منتقل شد!")
                            st.rerun()
                        except sqlite3.IntegrityError:
                            st.warning("خطا: زیرمجموعه‌ای با همین نام از قبل در این دسته مقصد وجود دارد!")
                        finally:
                            conn.close()
            else:
                st.warning("زیرمجموعه یا دسته‌بندی اصلی کافی وجود ندارد.")

    # ==========================================
    # صفحه ۵: گزارش فعالیت‌ها (Audit Log)
    # ==========================================
    elif choice == "📋 گزارش فعالیت‌ها":
        st.title("📋 گزارش فعالیت‌ها و تاریخچه انبار")
        st.caption("در این بخش می‌توانید تمامی تغییرات، ورودها و فعالیت‌های انجام‌شده توسط کاربران را مشاهده کنید.")

        conn = sqlite3.connect('shop.db')
        cursor = conn.cursor()
        cursor.execute("SELECT username, action, timestamp FROM audit_logs ORDER BY id DESC")
        logs = cursor.fetchall()
        conn.close()

        if len(logs) > 0:
            df_logs = pd.DataFrame(logs, columns=["نام کاربر", "نوع فعالیت", "تاریخ و ساعت"])
            st.dataframe(df_logs, use_container_width=True, hide_index=True)
        else:
            st.info("هنوز هیچ فعالیتی ثبت نشده است.")