from flask import Flask, render_template, request, redirect, url_for, flash
import sqlite3
from datetime import date, timedelta
from pathlib import Path

app = Flask(__name__)
app.secret_key = "kutuphane-demo-secret-key"
DB = Path(__file__).with_name("kutuphane.db")

def db():
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn

def init_db():
    with db() as c:
        c.executescript("""
        CREATE TABLE IF NOT EXISTS books(
          id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT NOT NULL,
          author TEXT NOT NULL, category TEXT NOT NULL, isbn TEXT,
          total INTEGER NOT NULL DEFAULT 1, available INTEGER NOT NULL DEFAULT 1
        );
        CREATE TABLE IF NOT EXISTS members(
          id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL,
          email TEXT, phone TEXT
        );
        CREATE TABLE IF NOT EXISTS loans(
          id INTEGER PRIMARY KEY AUTOINCREMENT, book_id INTEGER NOT NULL,
          member_id INTEGER NOT NULL, loan_date TEXT NOT NULL,
          due_date TEXT NOT NULL, return_date TEXT,
          FOREIGN KEY(book_id) REFERENCES books(id),
          FOREIGN KEY(member_id) REFERENCES members(id)
        );
        """)
        if c.execute("SELECT COUNT(*) FROM books").fetchone()[0] == 0:
            c.executemany("INSERT INTO books(title,author,category,isbn,total,available) VALUES(?,?,?,?,?,?)", [
              ("Kürk Mantolu Madonna","Sabahattin Ali","Roman","9789753638029",5,4),
              ("Şeker Portakalı","José Mauro de Vasconcelos","Roman","978975073 મૂ",3,3),
              ("Sapiens","Yuval Noah Harari","Tarih","9786055029351",4,4),
              ("Python ile Programlama","Kolektif","Teknoloji","9780000000001",2,2)
            ])
            c.executemany("INSERT INTO members(name,email,phone) VALUES(?,?,?)", [
              ("Ayşe Demir","ayse@example.com","05550000001"),
              ("Mehmet Yılmaz","mehmet@example.com","05550000002")
            ])
init_db()
@app.route("/")
def index():
    with db() as c:
        stats = {
          "books": c.execute("SELECT COALESCE(SUM(total),0) FROM books").fetchone()[0],
          "available": c.execute("SELECT COALESCE(SUM(available),0) FROM books").fetchone()[0],
          "members": c.execute("SELECT COUNT(*) FROM members").fetchone()[0],
          "loans": c.execute("SELECT COUNT(*) FROM loans WHERE return_date IS NULL").fetchone()[0],
          "late": c.execute("SELECT COUNT(*) FROM loans WHERE return_date IS NULL AND due_date < ?", (date.today().isoformat(),)).fetchone()[0]
        }
        recent = c.execute("""SELECT loans.*, books.title, members.name AS member
          FROM loans JOIN books ON books.id=loans.book_id
          JOIN members ON members.id=loans.member_id
          ORDER BY loans.id DESC LIMIT 6""").fetchall()
    return render_template("dashboard.html", stats=stats, recent=recent, today=date.today().isoformat())

@app.route("/books", methods=["GET","POST"])
def books():
    with db() as c:
        if request.method == "POST":
            title=request.form.get("title","").strip()
            author=request.form.get("author","").strip()
            category=request.form.get("category","Genel").strip()
            isbn=request.form.get("isbn","").strip()
            total=max(1,int(request.form.get("total",1)))
            if not title or not author:
                flash("Kitap adı ve yazar alanları zorunludur.","error")
            else:
                c.execute("INSERT INTO books(title,author,category,isbn,total,available) VALUES(?,?,?,?,?,?)",
                          (title,author,category,isbn,total,total))
                flash("Kitap başarıyla eklendi.")
            return redirect(url_for("books"))
        q=request.args.get("q","").strip()
        rows=c.execute("""SELECT * FROM books WHERE title LIKE ? OR author LIKE ? OR category LIKE ?
                          ORDER BY title""",(f"%{q}%",f"%{q}%",f"%{q}%")).fetchall()
    return render_template("books.html", books=rows, q=q)

@app.post("/books/<int:book_id>/delete")
def delete_book(book_id):
    with db() as c:
        active=c.execute("SELECT COUNT(*) FROM loans WHERE book_id=? AND return_date IS NULL",(book_id,)).fetchone()[0]
        if active:
            flash("Ödünçte olan kitap silinemez.","error")
        else:
            c.execute("DELETE FROM books WHERE id=?",(book_id,))
            flash("Kitap silindi.")
    return redirect(url_for("books"))

@app.route("/members", methods=["GET","POST"])
def members():
    with db() as c:
        if request.method=="POST":
            name=request.form.get("name","").strip()
            if name:
                c.execute("INSERT INTO members(name,email,phone) VALUES(?,?,?)",
                          (name,request.form.get("email","").strip(),request.form.get("phone","").strip()))
                flash("Üye eklendi.")
            else: flash("Üye adı zorunludur.","error")
            return redirect(url_for("members"))
        rows=c.execute("SELECT * FROM members ORDER BY name").fetchall()
    return render_template("members.html", members=rows)

@app.post("/members/<int:member_id>/delete")
def delete_member(member_id):
    with db() as c:
        active=c.execute("SELECT COUNT(*) FROM loans WHERE member_id=? AND return_date IS NULL",(member_id,)).fetchone()[0]
        if active: flash("Aktif ödünç kaydı olan üye silinemez.","error")
        else:
            c.execute("DELETE FROM members WHERE id=?",(member_id,))
            flash("Üye silindi.")
    return redirect(url_for("members"))

@app.route("/loans", methods=["GET","POST"])
def loans():
    with db() as c:
        if request.method=="POST":
            book_id=request.form.get("book_id")
            member_id=request.form.get("member_id")
            book=c.execute("SELECT * FROM books WHERE id=?",(book_id,)).fetchone()
            if not book or book["available"] < 1:
                flash("Bu kitaptan ödünç verilebilecek kopya yok.","error")
            else:
                today=date.today()
                due=today+timedelta(days=14)
                c.execute("INSERT INTO loans(book_id,member_id,loan_date,due_date) VALUES(?,?,?,?)",
                          (book_id,member_id,today.isoformat(),due.isoformat()))
                c.execute("UPDATE books SET available=available-1 WHERE id=?",(book_id,))
                flash("Ödünç işlemi kaydedildi. İade tarihi: "+due.strftime("%d.%m.%Y"))
            return redirect(url_for("loans"))
        active=c.execute("""SELECT loans.*,books.title,members.name AS member
          FROM loans JOIN books ON books.id=loans.book_id JOIN members ON members.id=loans.member_id
          WHERE return_date IS NULL ORDER BY due_date""").fetchall()
        history=c.execute("""SELECT loans.*,books.title,members.name AS member
          FROM loans JOIN books ON books.id=loans.book_id JOIN members ON members.id=loans.member_id
          WHERE return_date IS NOT NULL ORDER BY return_date DESC LIMIT 12""").fetchall()
        available=c.execute("SELECT * FROM books WHERE available>0 ORDER BY title").fetchall()
        people=c.execute("SELECT * FROM members ORDER BY name").fetchall()
    return render_template("loans.html", active=active, history=history, books=available, members=people, today=date.today().isoformat())

@app.post("/loans/<int:loan_id>/return")
def return_book(loan_id):
    with db() as c:
        loan=c.execute("SELECT * FROM loans WHERE id=? AND return_date IS NULL",(loan_id,)).fetchone()
        if loan:
            c.execute("UPDATE loans SET return_date=? WHERE id=?",(date.today().isoformat(),loan_id))
            c.execute("UPDATE books SET available=available+1 WHERE id=?",(loan["book_id"],))
            flash("Kitap iade alındı.")
        else: flash("Aktif ödünç kaydı bulunamadı.","error")
    return redirect(url_for("loans"))

@app.route("/reports")
def reports():
    with db() as c:
        categories=c.execute("SELECT category,COUNT(*) AS count,SUM(total) AS copies FROM books GROUP BY category ORDER BY category").fetchall()
        overdue=c.execute("""SELECT loans.*,books.title,members.name AS member
          FROM loans JOIN books ON books.id=loans.book_id JOIN members ON members.id=loans.member_id
          WHERE return_date IS NULL AND due_date < ? ORDER BY due_date""",(date.today().isoformat(),)).fetchall()
    return render_template("reports.html", categories=categories, overdue=overdue, today=date.today().isoformat())

if __name__ == "__main__":
    init_db()
    app.run(debug=True, host="0.0.0.0", port=5000)
