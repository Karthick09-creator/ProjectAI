import pymysql
import random
import datetime
                                         
DB_CONFIG = {
    "host": "localhost",
    "user": "root",
    "password": "Welcome@2026"
}

DB_NAME = "onlineshop"

SELLER_LOGIN = {"username": "seller123", "password": "Welcome@2026"}
CUSTOMER_LOGIN = {"username": "hello world", "password": "Welcome@2025"}



def get_connection(db=True):
    if db:
        return pymysql.connect(
            host="localhost",
            user="root",
            password="Welcome@2026",
            database=DB_NAME
        )
    else:
        return pymysql.connect(**DB_CONFIG)



def setup_database():
    conn = get_connection(db=False)
    cur = conn.cursor()

    cur.execute(f"CREATE DATABASE IF NOT EXISTS {DB_NAME}")
    conn.commit()
    conn.close()

    conn = get_connection()
    cur = conn.cursor()


    cur.execute("""
    CREATE TABLE IF NOT EXISTS users(
        id INT AUTO_INCREMENT PRIMARY KEY,
        username VARCHAR(50),
        password VARCHAR(50),
        role VARCHAR(20)
    )
    """)


    cur.execute("""
    CREATE TABLE IF NOT EXISTS products(
        id INT AUTO_INCREMENT PRIMARY KEY,
        name VARCHAR(100),
        price FLOAT,
        quantity INT,
        seller VARCHAR(50)
    )
    """)


    cur.execute("""
    CREATE TABLE IF NOT EXISTS cart(
        id INT AUTO_INCREMENT PRIMARY KEY,
        user VARCHAR(50),
        product_id INT,
        qty INT,
        status VARCHAR(20)
    )
    """)


    cur.execute("""
    CREATE TABLE IF NOT EXISTS orders(
        id INT AUTO_INCREMENT PRIMARY KEY,
        user VARCHAR(50),
        product_id INT,
        qty INT,
        total FLOAT,
        status VARCHAR(50),
        location VARCHAR(200),
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)


    cur.execute("""
    CREATE TABLE IF NOT EXISTS login_logs(
        id INT AUTO_INCREMENT PRIMARY KEY,
        username VARCHAR(50),
        role VARCHAR(20),
        login_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)


    cur.execute("DROP TRIGGER IF EXISTS after_cart_insert")
    cur.execute("""
    CREATE TRIGGER after_cart_insert
    AFTER INSERT ON cart
    FOR EACH ROW
    INSERT INTO login_logs(username, role)
    VALUES (NEW.user, 'CART_ADDED')
    """)

    cur.execute("DROP TRIGGER IF EXISTS after_order_insert")
    cur.execute("""
    CREATE TRIGGER after_order_insert
    AFTER INSERT ON orders
    FOR EACH ROW
    INSERT INTO login_logs(username, role)
    VALUES (NEW.user, 'ORDER_PLACED')
    """)

    conn.commit()
    conn.close()



def seed_products():
    conn = get_connection()
    cur = conn.cursor()

    cur.execute("SELECT COUNT(*) FROM products")
    count = cur.fetchone()[0]

    if count == 0:
        sellers = ["ZaraStore", "TrendyWear", "StyleHub", "FashionKart"]
        dresses = [
            "Red Dress", "Blue Gown", "Black Saree", "White Kurti",
            "Floral Dress", "Party Wear", "Casual Jeans", "Summer Dress",
            "Silk Saree", "Designer Gown"
        ]

        for i in range(20):
            cur.execute("""
                INSERT INTO products(name, price, quantity, seller)
                VALUES (%s,%s,%s,%s)
            """, (
                random.choice(dresses),
                random.randint(300, 2000),
                random.randint(5, 50),
                random.choice(sellers)
            ))

    conn.commit()
    conn.close()


def login(role):
    print("\n--- LOGIN ---")
    u = input("Username: ")
    p = input("Password: ")

    if role == "seller":
        if u == SELLER_LOGIN["username"] and p == SELLER_LOGIN["password"]:
            return True, u
    else:
        if u == CUSTOMER_LOGIN["username"] and p == CUSTOMER_LOGIN["password"]:
            return True, u

    print("❌ Invalid Login!")
    return False, None



def seller_menu(username):
    conn = get_connection()
    cur = conn.cursor()

    while True:
        print("\n--- SELLER MENU ---")
        print("1. Add Product")
        print("2. Update Product")
        print("3. Delete Product")
        print("4. View Products")
        print("5. Logout")

        ch = input("Enter choice: ")

        if ch == "1":
            name = input("Product name: ")
            price = float(input("Price: "))
            qty = int(input("Quantity: "))
            cur.execute("INSERT INTO products(name,price,quantity,seller) VALUES(%s,%s,%s,%s)",
                        (name, price, qty, username))
            conn.commit()
            print("✅ Product Added")

        elif ch == "2":
            pid = input("Product ID: ")
            price = float(input("New Price: "))
            qty = int(input("New Quantity: "))
            cur.execute("UPDATE products SET price=%s,quantity=%s WHERE id=%s",
                        (price, qty, pid))
            conn.commit()
            print("✅ Updated")

        elif ch == "3":
            pid = input("Product ID: ")
            cur.execute("DELETE FROM products WHERE id=%s", (pid,))
            conn.commit()
            print("🗑 Deleted")

        elif ch == "4":
            cur.execute("SELECT * FROM products")
            for row in cur.fetchall():
                print(row)

        elif ch == "5":
            break



def show_products(cur):
    cur.execute("SELECT * FROM products")
    products = cur.fetchall()
    print("\n--- PRODUCTS ---")
    for p in products:
        print(p)
    return products


def add_to_cart(conn, cur, user):
    pid = input("Enter Product ID: ")
    qty = int(input("Quantity: "))

    cur.execute("INSERT INTO cart(user,product_id,qty,status) VALUES(%s,%s,%s,'CARTED')",
                (user, pid, qty))
    conn.commit()
    print("🛒 Added to Cart")


def buy_product(conn, cur, user):
    pid = int(input("Product ID: "))
    qty = int(input("Qty: "))

    cur.execute("SELECT price,quantity FROM products WHERE id=%s", (pid,))
    data = cur.fetchone()

    if not data:
        print("Invalid Product")
        return

    price, stock = data

    if qty > stock:
        print("❌ Not enough stock")
        return

    total = price * qty

    if total > 1000:
        total *= 0.75  # 25% discount

    location = f"https://maps.google.com/?q={random.randint(10,30)}.{random.randint(1,99)},{random.randint(70,90)}.{random.randint(1,99)}"

    cur.execute("""
        INSERT INTO orders(user,product_id,qty,total,status,location)
        VALUES(%s,%s,%s,%s,'PLACED',%s)
    """, (user, pid, qty, total, location))

    # stock reduce
    cur.execute("UPDATE products SET quantity = quantity - %s WHERE id=%s",
                (qty, pid))

    conn.commit()
    print(f"✅ Order placed | Total: {total}")


def track_order(cur, user):
    cur.execute("SELECT * FROM orders WHERE user=%s", (user,))
    orders = cur.fetchall()

    print("\n--- TRACK ORDERS ---")
    for o in orders:
        print(o)


def customer_menu(username):
    conn = get_connection()
    cur = conn.cursor()

    while True:
        print("\n--- CUSTOMER MENU ---")
        print("1. View Products")
        print("2. Add to Cart")
        print("3. Buy Product")
        print("4. Track Orders")
        print("5. Logout")

        ch = input("Enter choice: ")

        if ch == "1":
            show_products(cur)

        elif ch == "2":
            add_to_cart(conn, cur, username)

        elif ch == "3":
            buy_product(conn, cur, username)

        elif ch == "4":
            track_order(cur, username)

        elif ch == "5":
            break



def main():
    setup_database()
    seed_products()

    while True:
        print("\n===== ONLINE SHOP =====")
        print("1. Seller Login")
        print("2. Customer Login")
        print("3. Exit")

        choice = input("Enter: ")

        if choice == "1":
            ok, user = login("seller")
            if ok:
                seller_menu(user)

        elif choice == "2":
            ok, user = login("customer")
            if ok:
                customer_menu(user)

        elif choice == "3":
            break


if __name__ == "__main__":
    main()