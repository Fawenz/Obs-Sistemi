from flask import Flask, render_template, request, redirect, url_for, session, flash
import sqlite3, os

app = Flask(__name__)
app.secret_key = "obs_secret_key_2024"
DB = "obs.db"

# ─── Veritabanı ───────────────────────────────────────────────────────────────

def get_db():
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    db = get_db()
    db.executescript("""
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
    # credits sütunu yoksa ekle (mevcut DB'ler için)
    try:
        db.execute("ALTER TABLE courses ADD COLUMN credits INTEGER DEFAULT 3")
        db.commit()
    except: pass

    # Örnek veriler (sadece ilk açılışta)
    if db.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 0:
        db.executescript("""
            INSERT INTO users VALUES (NULL,'admin','admin123','admin','Sistem Yöneticisi');
            INSERT INTO users VALUES (NULL,'hoca1','123','teacher','Dr. Ayşe Kaya');
            INSERT INTO users VALUES (NULL,'hoca2','123','teacher','Prof. Mehmet Demir');
            INSERT INTO users VALUES (NULL,'ogrenci1','123','student','Ali Yılmaz');
            INSERT INTO users VALUES (NULL,'ogrenci2','123','student','Fatma Çelik');
            INSERT INTO users VALUES (NULL,'ogrenci3','123','student','Burak Şahin');

            INSERT INTO courses VALUES (NULL,'BIL301','Veri Tabanı Yönetimi',2,4);
            INSERT INTO courses VALUES (NULL,'BIL302','Algoritma Analizi',2,3);
            INSERT INTO courses VALUES (NULL,'BIL201','Web Programlama',3,3);

            INSERT INTO enrollments VALUES (NULL,4,1,3);
            INSERT INTO enrollments VALUES (NULL,4,2,1);
            INSERT INTO enrollments VALUES (NULL,5,1,5);
            INSERT INTO enrollments VALUES (NULL,5,3,2);
            INSERT INTO enrollments VALUES (NULL,6,1,0);
            INSERT INTO enrollments VALUES (NULL,6,3,8);

            INSERT INTO grades VALUES (NULL,4,1,72,68,80,75);
            INSERT INTO grades VALUES (NULL,4,2,85,90,88,92);
            INSERT INTO grades VALUES (NULL,5,1,60,55,70,65);
            INSERT INTO grades VALUES (NULL,5,3,78,82,75,80);
            INSERT INTO grades VALUES (NULL,6,1,90,88,95,85);
            INSERT INTO grades VALUES (NULL,6,3,45,50,40,55);
        """)
    db.commit()
    db.close()

# ─── Yardımcı Fonksiyonlar ────────────────────────────────────────────────────

def harf_notu(ort):
    """100'lük sistemi harf notuna çevirir."""
    if ort is None or ort == 0: return "—"
    if ort >= 90: return "AA"
    if ort >= 85: return "BA"
    if ort >= 80: return "BB"
    if ort >= 75: return "CB"
    if ort >= 70: return "CC"
    if ort >= 65: return "DC"
    if ort >= 60: return "DD"
    if ort >= 50: return "FD"
    return "FF"

def harf_puan(ort):
    """Harf notunun katsayısını döndürür (4'lük sistem)."""
    if ort is None or ort == 0: return 0.0
    if ort >= 90: return 4.0
    if ort >= 85: return 3.5
    if ort >= 80: return 3.0
    if ort >= 75: return 2.5
    if ort >= 70: return 2.0
    if ort >= 65: return 1.5
    if ort >= 60: return 1.0
    if ort >= 50: return 0.5
    return 0.0

def gno_hesapla(courses):
    """Ağırlıklı GPA (GNO) hesaplar."""
    toplam_kredi = sum(c["credits"] for c in courses if c["ortalama"] and c["ortalama"] > 0)
    if toplam_kredi == 0: return 0.0
    toplam = sum(harf_puan(c["ortalama"]) * c["credits"]
                 for c in courses if c["ortalama"] and c["ortalama"] > 0)
    return round(toplam / toplam_kredi, 2)

app.jinja_env.globals["harf_notu"] = harf_notu

# ─── Auth ─────────────────────────────────────────────────────────────────────

@app.route("/", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]
        db = get_db()
        user = db.execute("SELECT * FROM users WHERE username=? AND password=?",
                          (username, password)).fetchone()
        db.close()
        if user:
            session["user_id"] = user["id"]
            session["role"]    = user["role"]
            session["name"]    = user["name"]
            return redirect(url_for(user["role"]))
        flash("Kullanıcı adı veya şifre hatalı!")
    return render_template("login.html")

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))

# ─── Şifre Değiştirme (ortak) ────────────────────────────────────────────────

@app.route("/change_password", methods=["POST"])
def change_password():
    if not session.get("user_id"): return redirect("/")
    old = request.form["old_password"]
    new = request.form["new_password"]
    uid = session["user_id"]
    db  = get_db()
    user = db.execute("SELECT * FROM users WHERE id=?", (uid,)).fetchone()
    if user["password"] != old:
        flash("Mevcut şifre yanlış!")
    elif len(new) < 3:
        flash("Yeni şifre en az 3 karakter olmalı!")
    else:
        db.execute("UPDATE users SET password=? WHERE id=?", (new, uid))
        db.commit()
        flash("Şifre başarıyla güncellendi.")
    db.close()
    return redirect(request.referrer or "/")

# ─── Öğrenci ──────────────────────────────────────────────────────────────────

@app.route("/student")
def student():
    if session.get("role") != "student": return redirect("/")
    db  = get_db()
    sid = session["user_id"]
    courses = db.execute("""
        SELECT c.id, c.code, c.name, c.credits, u.name as teacher, e.absence,
               g.vize, g.final, g.proje, g.sunum,
               ROUND((g.vize*0.3 + g.final*0.4 + g.proje*0.2 + g.sunum*0.1), 1) as ortalama
        FROM enrollments e
        JOIN courses c ON e.course_id = c.id
        JOIN users u ON c.teacher_id = u.id
        LEFT JOIN grades g ON g.student_id=e.student_id AND g.course_id=e.course_id
        WHERE e.student_id=?
    """, (sid,)).fetchall()
    gno = gno_hesapla(courses)
    toplam_kredi = sum(c["credits"] for c in courses)
    db.close()
    return render_template("student.html", courses=courses, gno=gno,
                           toplam_kredi=toplam_kredi)

# ─── Akademisyen ──────────────────────────────────────────────────────────────

@app.route("/teacher")
def teacher():
    if session.get("role") != "teacher": return redirect("/")
    db = get_db()
    courses = db.execute("""
        SELECT c.*,
               (SELECT COUNT(*) FROM enrollments WHERE course_id=c.id) as ogrenci_sayisi
        FROM courses c WHERE teacher_id=?
    """, (session["user_id"],)).fetchall()
    db.close()
    return render_template("teacher.html", courses=courses)

@app.route("/teacher/course/<int:cid>", methods=["GET", "POST"])
def teacher_course(cid):
    if session.get("role") != "teacher": return redirect("/")
    db = get_db()
    if request.method == "POST":
        for key, val in request.form.items():
            if key.startswith("vize_"):  sid=key.split("_")[1]; db.execute("UPDATE grades SET vize=? WHERE student_id=? AND course_id=?", (val,sid,cid))
            if key.startswith("final_"): sid=key.split("_")[1]; db.execute("UPDATE grades SET final=? WHERE student_id=? AND course_id=?", (val,sid,cid))
            if key.startswith("proje_"): sid=key.split("_")[1]; db.execute("UPDATE grades SET proje=? WHERE student_id=? AND course_id=?", (val,sid,cid))
            if key.startswith("sunum_"): sid=key.split("_")[1]; db.execute("UPDATE grades SET sunum=? WHERE student_id=? AND course_id=?", (val,sid,cid))
            if key.startswith("abs_"):   sid=key.split("_")[1]; db.execute("UPDATE enrollments SET absence=? WHERE student_id=? AND course_id=?", (val,sid,cid))
        db.commit()
        flash("Notlar başarıyla kaydedildi.")

    course = db.execute("SELECT * FROM courses WHERE id=?", (cid,)).fetchone()
    students = db.execute("""
        SELECT u.id, u.name, e.absence, g.vize, g.final, g.proje, g.sunum,
               ROUND((g.vize*0.3 + g.final*0.4 + g.proje*0.2 + g.sunum*0.1), 1) as ortalama
        FROM enrollments e
        JOIN users u ON e.student_id = u.id
        LEFT JOIN grades g ON g.student_id=e.student_id AND g.course_id=e.course_id
        WHERE e.course_id=?
    """, (cid,)).fetchall()

    # Sınıf istatistikleri
    avgs = [s["ortalama"] for s in students if s["ortalama"]]
    stats = {
        "sinif_ort":  round(sum(avgs)/len(avgs), 1) if avgs else 0,
        "en_yuksek":  max(avgs) if avgs else 0,
        "en_dusuk":   min(avgs) if avgs else 0,
        "gecen":      sum(1 for a in avgs if a >= 60),
        "kalan":      sum(1 for a in avgs if a < 60),
        "devamsizlik_riski": sum(1 for s in students if s["absence"] >= 4),
    }

    db.close()
    return render_template("teacher_course.html", course=course,
                           students=students, stats=stats)

@app.route("/teacher/student/<int:sid>")
def teacher_student(sid):
    if session.get("role") != "teacher": return redirect("/")
    db = get_db()
    student = db.execute("SELECT * FROM users WHERE id=?", (sid,)).fetchone()
    courses = db.execute("""
        SELECT c.code, c.name, c.credits, e.absence, g.vize, g.final, g.proje, g.sunum,
               ROUND((g.vize*0.3 + g.final*0.4 + g.proje*0.2 + g.sunum*0.1), 1) as ortalama
        FROM enrollments e
        JOIN courses c ON e.course_id = c.id
        LEFT JOIN grades g ON g.student_id=e.student_id AND g.course_id=e.course_id
        WHERE e.student_id=?
    """, (sid,)).fetchall()
    gno = gno_hesapla(courses)
    db.close()
    return render_template("teacher_student.html", student=student,
                           courses=courses, gno=gno)

# ─── Admin ────────────────────────────────────────────────────────────────────

@app.route("/admin", methods=["GET", "POST"])
def admin():
    if session.get("role") != "admin": return redirect("/")
    db = get_db()
    if request.method == "POST":
        action = request.form.get("action")
        if action == "add_user":
            try:
                db.execute("INSERT INTO users VALUES (NULL,?,?,?,?)",
                    (request.form["username"], request.form["password"],
                     request.form["role"], request.form["name"]))
                db.commit(); flash("Kullanıcı eklendi.")
            except: flash("Bu kullanıcı adı zaten mevcut!")
        elif action == "add_course":
            db.execute("INSERT INTO courses VALUES (NULL,?,?,?,?)",
                (request.form["code"], request.form["cname"],
                 request.form["teacher_id"], request.form.get("credits", 3)))
            db.commit(); flash("Ders eklendi.")
        elif action == "enroll":
            sid, cid = request.form["student_id"], request.form["course_id"]
            existing = db.execute("SELECT id FROM enrollments WHERE student_id=? AND course_id=?", (sid,cid)).fetchone()
            if not existing:
                db.execute("INSERT INTO enrollments VALUES (NULL,?,?,0)", (sid,cid))
                db.execute("INSERT INTO grades VALUES (NULL,?,?,0,0,0,0)", (sid,cid))
                db.commit(); flash("Öğrenci derse kaydedildi.")
            else: flash("Öğrenci zaten bu derse kayıtlı!")
        elif action == "edit_user":
            uid = request.form["user_id"]
            try:
                db.execute("UPDATE users SET name=?, username=?, password=?, role=? WHERE id=?",
                           (request.form["edit_name"], request.form["edit_username"],
                            request.form["edit_password"], request.form["edit_role"], uid))
                db.commit(); flash("Kullanıcı güncellendi.")
            except: flash("Bu kullanıcı adı zaten mevcut!")
        elif action == "delete_user":
            uid = request.form["user_id"]
            db.execute("DELETE FROM enrollments WHERE student_id=?", (uid,))
            db.execute("DELETE FROM grades WHERE student_id=?", (uid,))
            db.execute("DELETE FROM users WHERE id=?", (uid,))
            db.commit(); flash("Kullanıcı silindi.")
        elif action == "delete_course":
            cid = request.form["course_id"]
            db.execute("DELETE FROM enrollments WHERE course_id=?", (cid,))
            db.execute("DELETE FROM grades WHERE course_id=?", (cid,))
            db.execute("DELETE FROM courses WHERE id=?", (cid,))
            db.commit(); flash("Ders silindi.")

    users    = db.execute("SELECT * FROM users WHERE role != 'admin'").fetchall()
    courses  = db.execute("SELECT c.*, u.name as tname FROM courses c JOIN users u ON c.teacher_id=u.id").fetchall()
    teachers = db.execute("SELECT * FROM users WHERE role='teacher'").fetchall()
    students = db.execute("SELECT * FROM users WHERE role='student'").fetchall()

    # Admin istatistikleri
    toplam_kayit  = db.execute("SELECT COUNT(*) FROM enrollments").fetchone()[0]
    toplam_not    = db.execute("SELECT COUNT(*) FROM grades WHERE vize>0 OR final>0").fetchone()[0]
    devamsizlik_r = db.execute("SELECT COUNT(*) FROM enrollments WHERE absence>=4").fetchone()[0]

    db.close()
    return render_template("admin.html", users=users, courses=courses,
                           teachers=teachers, students=students,
                           toplam_kayit=toplam_kayit, toplam_not=toplam_not,
                           devamsizlik_r=devamsizlik_r)

# ─── Başlat ───────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    init_db()
    app.run(debug=True)
