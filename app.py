from flask import Flask, request, render_template, redirect, url_for, flash
from werkzeug.utils import secure_filename
from werkzeug.security import generate_password_hash
from pathlib import Path
import sqlite3, os

ROOT = Path(__file__).resolve().parent
UPLOADS = ROOT / "static" / "uploads"
UPLOADS.mkdir(parents=True, exist_ok=True)
app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "local-demo-change-before-publishing")
app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024
DB = ROOT / "students.db"
ALLOWED = {"png", "jpg", "jpeg", "gif", "webp"}

def connect():
    c = sqlite3.connect(DB)
    c.row_factory = sqlite3.Row
    return c

def init_db():
    with connect() as c:
        c.execute("""CREATE TABLE IF NOT EXISTS students (
        id INTEGER PRIMARY KEY AUTOINCREMENT, username TEXT, realname TEXT,
        password_hash TEXT, email TEXT, firstname TEXT, lastname TEXT,
        gender TEXT, colors TEXT, city TEXT, birthdate TEXT, photo TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)""")

@app.route("/")
def home():
    return render_template("form.html")

@app.post("/register")
def register():
    required = ("username","realname","password","email","firstname","lastname","gender","city","birthdate")
    if any(not request.form.get(k, "").strip() for k in required):
        flash("لطفاً همه فیلدهای ضروری را تکمیل کنید.", "error")
        return redirect(url_for("home"))
    if len(request.form["password"]) < 6:
        flash("رمز عبور باید حداقل ۶ کاراکتر باشد.", "error")
        return redirect(url_for("home"))
    photo_name = None
    photo = request.files.get("photo")
    if photo and photo.filename:
        ext = photo.filename.rsplit(".", 1)[-1].lower() if "." in photo.filename else ""
        if ext not in ALLOWED:
            flash("فرمت تصویر مجاز نیست.", "error")
            return redirect(url_for("home"))
        photo_name = os.urandom(8).hex() + "_" + secure_filename(photo.filename)
        photo.save(UPLOADS / photo_name)
    values = [request.form[k].strip() for k in ("username","realname")]
    values += [generate_password_hash(request.form["password"]), request.form["email"].strip(),
               request.form["firstname"].strip(), request.form["lastname"].strip(),
               request.form["gender"], ",".join(request.form.getlist("colors")),
               request.form["city"], request.form["birthdate"], photo_name]
    with connect() as c:
        c.execute("""INSERT INTO students
        (username,realname,password_hash,email,firstname,lastname,gender,colors,city,birthdate,photo)
        VALUES (?,?,?,?,?,?,?,?,?,?,?)""", values)
    flash("اطلاعات با موفقیت ذخیره شد.", "success")
    return redirect(url_for("home"))

@app.route("/students")
def students():
    with connect() as c:
        rows = c.execute("""SELECT id,username,realname,email,firstname,lastname,gender,
        colors,city,birthdate,photo,created_at FROM students ORDER BY id DESC""").fetchall()
    return render_template("students.html", students=rows)

@app.errorhandler(413)
def too_large(_):
    flash("حجم تصویر نباید بیشتر از ۵ مگابایت باشد.", "error")
    return redirect(url_for("home"))

if __name__ == "__main__":
    init_db()
    app.run(host="127.0.0.1", port=5000, debug=True)
