import os
import psycopg2
from passlib.context import CryptContext

pwd = CryptContext(schemes=['bcrypt'], deprecated='auto')

conn = psycopg2.connect(os.getenv('DATABASE_URL', 'postgresql://postgres:postgres@localhost:5432/barbershop'))
cur = conn.cursor()
cur.execute("INSERT INTO shop_settings (id) VALUES (1) ON CONFLICT (id) DO NOTHING")
cur.execute(
    """
    INSERT INTO users (name, username, password_hash, role) VALUES
    ('Admin User', 'admin', %s, 'admin'),
    ('Barber One User', 'barber1', %s, 'barber')
    ON CONFLICT (username) DO NOTHING
    """,
    (pwd.hash('admin123'), pwd.hash('barber123')),
)
cur.execute("INSERT INTO barbers (name) VALUES ('Jay'), ('Marcus') ON CONFLICT (name) DO NOTHING")
conn.commit()
cur.close()
conn.close()
print('Seed complete')
