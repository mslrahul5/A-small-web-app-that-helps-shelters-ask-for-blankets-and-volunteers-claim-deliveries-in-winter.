import os
import sqlite3
from html import escape
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs

db = sqlite3.connect("blankets.db")
db.execute("""CREATE TABLE IF NOT EXISTS requests (
    id INTEGER PRIMARY KEY, shelter TEXT, count INTEGER, volunteer TEXT)""")


def page(message=""):
    rows = ""
    for rid, shelter, count, volunteer in db.execute("SELECT * FROM requests ORDER BY id DESC"):
        if volunteer:
            action = "Claimed by " + escape(volunteer)
        else:
            action = f"""<form method="post" action="/claim">
<input type="hidden" name="id" value="{rid}">
<input name="volunteer" placeholder="Your name" required>
<button>Claim</button></form>"""
        rows += f"<li><b>{escape(shelter)}</b> needs {count} blankets. {action}</li>"
    return f"""<!doctype html><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Blanket Run</title>
<style>body{{font-family:sans-serif;max-width:34rem;margin:auto;padding:1rem}}
input,button{{font:inherit;padding:.4rem;margin:.2rem}}li{{margin:1rem 0}}</style>
<h1>Blanket Run</h1><p>{message}</p>
<h2>Ask for blankets</h2>
<form method="post" action="/add">
<input name="shelter" placeholder="Shelter name" required>
<input name="count" type="number" min="1" placeholder="How many" required>
<button>Add request</button></form>
<h2>Requests</h2><ul>{rows}</ul>"""


class App(BaseHTTPRequestHandler):
    def show(self, message=""):
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.end_headers()
        self.wfile.write(page(message).encode())

    def do_GET(self):
        self.show()

    def do_POST(self):
        size = int(self.headers.get("Content-Length", 0))
        form = {k: v[0].strip() for k, v in parse_qs(self.rfile.read(size).decode()).items()}
        message = "Please fill in all boxes correctly."
        with db:
            if self.path == "/add" and form.get("shelter") and form.get("count", "").isdigit():
                db.execute("INSERT INTO requests (shelter, count) VALUES (?, ?)",
                           (form["shelter"], int(form["count"])))
                message = "Request added."
            elif self.path == "/claim" and form.get("volunteer"):
                done = db.execute("UPDATE requests SET volunteer=? WHERE id=? AND volunteer IS NULL",
                                  (form["volunteer"], form.get("id")))
                message = "Thank you!" if done.rowcount else "Someone already claimed it."
        self.show(message)


server = HTTPServer(("localhost", 8001), App)
print("Running at http://localhost:8001")
os.startfile("http://localhost:8001")
server.serve_forever()