from database.booking import create_booking

print(create_booking(1, 2, "2026-11-21", "14:30", "15:30"))
import psycopg
psycopg.connect(
    dbname="analytics",
    port="5432",
    host="sql_db",
    user="simple",
    password="qweasd963"
)
with psycopg.connect() as conn:
    with conn.cursor() as cur:
        cur.execute("""
        CREATE TABLE itresume3270.customers (
        customer_id varchar(5) NOT NULL,
        company_name varchar(100) NOT NULL,
        contact_name varchar(100) NOT NULL
        );
        """)
        cur.execute("""
                CREATE TABLE employees (
                employee_id SERIAL PRIMARY KEY,
                first_name varchar(25) NOT NULL,
                last_name varchar(35) NOT NULL,
                title varchar(100) NOT NULL,
                birth_date date NOT NULL,
                notes text
                );
                """)
        cur.execute("""
                CREATE TABLE orders (
                order_id SERIAL PRIMARY KEY,
                customer_id REFERENCES customers(customers_id),
                employee_id REFERENCES employees(employee_id),
                order_date date NOT NULL,
                ship_city varchar(100) NOT NULL
                );
                """)


