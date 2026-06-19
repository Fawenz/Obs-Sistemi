"""
ÜniOBS — Veritabanı Kurulum Scripti
Mevcut obs.db'yi siler ve tüm tabloları + örnek verileri yeniden oluşturur.
"""
import sqlite3, os

DB = "obs.db"

# Mevcut DB varsa sil
if os.path.exists(DB):
    os.remove(DB)
    print(f"[✓] Eski {DB} silindi.")

conn = sqlite3.connect(DB)
cur  = conn.cursor()

# ─── Tablolar ────────────────────────────────────────────
cur.executescript("""
    CREATE TABLE users (
        id       INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT    UNIQUE NOT NULL,
        password TEXT    NOT NULL,
        role     TEXT    NOT NULL,
        name     TEXT    NOT NULL
    );

    CREATE TABLE courses (
        id         INTEGER PRIMARY KEY AUTOINCREMENT,
        code       TEXT    NOT NULL,
        name       TEXT    NOT NULL,
        teacher_id INTEGER NOT NULL,
        credits    INTEGER DEFAULT 3
    );

    CREATE TABLE enrollments (
        id         INTEGER PRIMARY KEY AUTOINCREMENT,
        student_id INTEGER NOT NULL,
        course_id  INTEGER NOT NULL,
        absence    INTEGER DEFAULT 0
    );

    CREATE TABLE grades (
        id         INTEGER PRIMARY KEY AUTOINCREMENT,
        student_id INTEGER NOT NULL,
        course_id  INTEGER NOT NULL,
        vize       REAL    DEFAULT 0,
        final      REAL    DEFAULT 0,
        proje      REAL    DEFAULT 0,
        sunum      REAL    DEFAULT 0
    );
""")
print("[✓] Tablolar oluşturuldu.")

# ─── Örnek Kullanıcılar ──────────────────────────────────
users = [
    ("admin",     "admin123", "admin",   "Sistem Yöneticisi"),
    ("hoca1",     "123",      "teacher", "Dr. Ayşe Kaya"),
    ("hoca2",     "123",      "teacher", "Prof. Mehmet Demir"),
    ("ogrenci1",  "123",      "student", "Ali Yılmaz"),
    ("ogrenci2",  "123",      "student", "Fatma Çelik"),
    ("ogrenci3",  "123",      "student", "Burak Şahin"),
]
cur.executemany("INSERT INTO users (username,password,role,name) VALUES (?,?,?,?)", users)
print(f"[✓] {len(users)} kullanıcı eklendi.")

# ─── Örnek Dersler ──────────────────────────────────────
# teacher id: hoca1=2, hoca2=3
courses = [
    ("BIL101", "Programlamaya Giriş",    2, 3),
    ("BIL201", "Veri Yapıları",          2, 4),
    ("BIL301", "Veri Tabanı Yönetimi",   2, 4),
    ("BIL302", "Algoritma Analizi",      3, 3),
    ("BIL401", "Yazılım Mühendisliği",   3, 3),
    ("BIL501", "Yapay Zeka",             3, 3),
]
cur.executemany("INSERT INTO courses (code,name,teacher_id,credits) VALUES (?,?,?,?)", courses)
print(f"[✓] {len(courses)} ders eklendi.")

# ─── Kayıtlar (student_id, course_id, absence) ──────────
# ogrenci1=4, ogrenci2=5, ogrenci3=6
enrollments = [
    (4, 1, 2),   # ogrenci1 → BIL101
    (4, 2, 1),   # ogrenci1 → BIL201
    (4, 3, 3),   # ogrenci1 → BIL301
    (5, 1, 5),   # ogrenci2 → BIL101  (risk)
    (5, 3, 7),   # ogrenci2 → BIL301  (sınır aşıldı!)
    (5, 4, 0),   # ogrenci2 → BIL302
    (6, 1, 0),   # ogrenci3 → BIL101
    (6, 4, 2),   # ogrenci3 → BIL302
    (6, 5, 1),   # ogrenci3 → BIL401
]
cur.executemany("INSERT INTO enrollments (student_id,course_id,absence) VALUES (?,?,?)", enrollments)
print(f"[✓] {len(enrollments)} kayıt eklendi.")

# ─── Notlar (student_id, course_id, vize, final, proje, sunum) ─
grades = [
    (4, 1,  72,  68, 80, 75),   # ogrenci1 BIL101  → ort≈72.2  DC
    (4, 2,  85,  90, 88, 92),   # ogrenci1 BIL201  → ort≈88.7  BA
    (4, 3,  60,  58, 65, 70),   # ogrenci1 BIL301  → ort≈61.5  DD
    (5, 1,  55,  48, 60, 50),   # ogrenci2 BIL101  → ort≈52.3  FD
    (5, 3,  40,  35, 45, 38),   # ogrenci2 BIL301  → ort≈38.7  FF
    (5, 4,  78,  82, 75, 80),   # ogrenci2 BIL302  → ort≈79.4  CB
    (6, 1,  90,  88, 95, 85),   # ogrenci3 BIL101  → ort≈89.9  BA
    (6, 4,  95,  98, 92, 97),   # ogrenci3 BIL302  → ort≈96.1  AA
    (6, 5,  70,  65, 72, 68),   # ogrenci3 BIL401  → ort≈67.8  DC
]
cur.executemany(
    "INSERT INTO grades (student_id,course_id,vize,final,proje,sunum) VALUES (?,?,?,?,?,?)",
    grades
)
print(f"[✓] {len(grades)} not kaydı eklendi.")

conn.commit()
conn.close()

print()
print("=" * 50)
print("  Veritabanı başarıyla kuruldu!  →  obs.db")
print("=" * 50)
print()
print("Demo Hesapları:")
print("  Admin      : admin    / admin123")
print("  Hoca 1     : hoca1    / 123")
print("  Hoca 2     : hoca2    / 123")
print("  Öğrenci 1  : ogrenci1 / 123")
print("  Öğrenci 2  : ogrenci2 / 123")
print("  Öğrenci 3  : ogrenci3 / 123")
