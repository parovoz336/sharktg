from db import connect_db

def show_catalog():
    conn = connect_db()
    cur = conn.cursor()
    cur.execute("SELECT id, name, price, stock FROM terminal_products ORDER BY id")
    rows = cur.fetchall()
    cur.close()
    conn.close()
    
    if not rows:
        print("Каталог пустой")
        return
    for row in rows:
        print(f"{row[0]} | {row[1]} | {row[2]} Tенге . остаток: {row[3]}")

def find_product():
    raw_id = input("Введите ID товара: ").strip()
    if not raw_id.isdigit() or int(raw_id) <= 0:
        print("Введите положительное целое число.")
        return

    product_id = int(raw_id)
    conn = connect_db()
    cur = conn.cursor()
    cur.execute(
        "SELECT id, name, price, stock FROM terminal_products WHERE id = %s",
        (product_id,),
    )
    row = cur.fetchone()
    cur.close()
    conn.close()

    if row is None:
        print("Товар не найден")
    else:
        print(f"ID: {row[0]}, название: {row[1]}, цена: {row[2]} тенге, остаток: {row[3]}")


def update_price():
    raw_id = input("Введите ID товара: ").strip()
    raw_price = input("Введите новую цену: ").strip()

    if not raw_id.isdigit() or int(raw_id) <= 0:
        print("Некорректный ID.")
        return
    if not raw_price.isdigit() or int(raw_price) <= 0:
        print("Цена должна быть положительным целым числом.")
        return

    product_id = int(raw_id)
    new_price = int(raw_price)

    conn = connect_db()
    cur = conn.cursor()
    cur.execute(
        "UPDATE terminal_products SET price = %s WHERE id = %s",
        (new_price, product_id),
    )
    updated_count = cur.rowcount
    conn.commit()
    cur.close()
    conn.close()

    if updated_count == 0:
        print("Товар не найден")
    else:
        print("Цена обновлена.")
        
         