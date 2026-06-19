import sqlite3, os, sys

DB = "obs.db"

# Eski DB'yi sil
if os.path.exists(DB):
    os.remove(DB)
    print("Eski obs.db silindi.")

conn = sqlite3.connect(DB)
conn.row_factory = sqlite3.Row
conn.execute("PRAGMA encoding = 'UTF-8'")

conn.executescript("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE,
        password TEXT,
        role TEXT,
        name TEXT
    );
    CREATE TABLE IF NOT EXISTS courses (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        code TEXT,
        name TEXT,
        teacher_id INTEGER,
        credits INTEGER DEFAULT 3
    );
    CREATE TABLE IF NOT EXISTS enrollments (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        student_id INTEGER,
        course_id INTEGER,
        absence INTEGER DEFAULT 0
    );
    CREATE TABLE IF NOT EXISTS grades (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        student_id INTEGER,
        course_id INTEGER,
        vize REAL DEFAULT 0,
        final REAL DEFAULT 0,
        proje REAL DEFAULT 0,
        sunum REAL DEFAULT 0
    );
""")

# Kullanicilar
users = [
    ('admin',    'admin123', 'admin',   'Sistem Y\u00f6neticisi'),
    ('hoca1',    '123',      'teacher', 'Dr. Ay\u015fe Kaya'),
    ('hoca2',    '123',      'teacher', 'Prof. Mehmet Demir'),
    ('ogrenci1', '123',      'student', 'Ali Y\u0131lmaz'),
    ('ogrenci2', '123',      'student', 'Fatma \u00c7elik'),
    ('ogrenci3', '123',      'student', 'Burak \u015eahin'),
]
conn.executemany("INSERT INTO users VALUES (NULL,?,?,?,?)", users)

# Dersler
courses = [
    ('BIL301', 'Veri Taban\u0131 Y\u00f6netimi', 2, 4),
    ('BIL302', 'Algoritma Analizi',       2, 3),
    ('BIL201', 'Web Programlama',          3, 3),
]
conn.executemany("INSERT INTO courses VALUES (NULL,?,?,?,?)", courses)

# Kayitlar (student_id, course_id, absence)
enrollments = [
    (4, 1, 3),
    (4, 2, 1),
    (5, 1, 5),
    (5, 3, 2),
    (6, 1, 0),
    (6, 3, 8),
]
conn.executemany("INSERT INTO enrollments VALUES (NULL,?,?,?)", enrollments)

# Notlar (student_id, course_id, vize, final, proje, sunum)
grades = [
    (4, 1, 72, 68, 80, 75),
    (4, 2, 85, 90, 88, 92),
    (5, 1, 60, 55, 70, 65),
    (5, 3, 78, 82, 75, 80),
    (6, 1, 90, 88, 95, 85),
    (6, 3, 45, 50, 40, 55),
]
conn.executemany("INSERT INTO grades VALUES (NULL,?,?,?,?,?,?)", grades)

conn.commit()
conn.close()
print("obs.db basariyla olusturuldu (Turkce karakterlerle)!")

# Dogrula
conn2 = sqlite3.connect(DB)
u = conn2.execute("SELECT COUNT(*) FROM users").fetchone()[0]
c = conn2.execute("SELECT COUNT(*) FROM courses").fetchone()[0]
e = conn2.execute("SELECT COUNT(*) FROM enrollments").fetchone()[0]
g = conn2.execute("SELECT COUNT(*) FROM grades").fetchone()[0]
print(f"  Kullanicilar: {u}")
print(f"  Dersler: {c}")
print(f"  Kayitlar: {e}")
print(f"  Notlar: {g}")

# Kontrol: isimleri goster
rows = conn2.execute("SELECT username, name, role FROM users").fetchall()
for r in rows:
    print(f"  {r[0]:12} | {r[2]:8} | {r[1]}")
conn2.close()
