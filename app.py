from flask import Flask, render_template, request, redirect, session, jsonify
import sqlite3
import os

app = Flask(__name__)
app.secret_key = "buildspace_secret"

def get_db():
    db = sqlite3.connect("database.db")
    db.row_factory = sqlite3.Row
    return db

# ---------------- AUTH ----------------
@app.route("/", methods=["GET"])
def home():
    return render_template("index.html")

@app.route("/login", methods=["POST"])
def login():
    email = request.form["email"]
    password = request.form["password"]
    db = get_db()
    user = db.execute("SELECT * FROM users WHERE email=? AND password=?",
                      (email, password)).fetchone()
    if user:
        session["user"] = user["name"]
        session["user_id"] = user["id"]
        return redirect("/dashboard")
    return redirect("/?error=1")

@app.route("/register", methods=["POST"])
def register():
    try:
        db = get_db()
        name = request.form["name"]
        email = request.form["email"]
        password = request.form["password"]
        image = request.form.get("image", "")
        bio = request.form.get("bio", "")
        about = request.form.get("about", "")
        skills = request.form.get("skills", "")

        db.execute(
            "INSERT INTO users(name,email,password,image,bio,about,skills) VALUES (?,?,?,?,?,?,?)",
            (name, email, password, image, bio, about, skills)
        )
        db.commit()
        return redirect("/")
    except Exception as e:
        return str(e)

@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")

# ---------------- DASHBOARD ----------------
@app.route("/dashboard")
def dashboard():
    if "user" not in session:
        return redirect("/")
    db = get_db()
    posts = db.execute("SELECT * FROM posts ORDER BY id DESC").fetchall()
    data = [{"user": p["user"], "content": p["content"], "time": p["time"]} for p in posts]
    return render_template("dashboard.html", posts=data)

@app.route("/add_post", methods=["POST"])
def add_post():
    if "user" not in session:
        return redirect("/")
    db = get_db()
    db.execute(
        "INSERT INTO posts(user,content,time) VALUES (?,?,datetime('now'))",
        (session["user"], request.form["content"])
    )
    db.commit()
    return redirect("/dashboard")

# ---------------- PROJECTS ----------------
@app.route("/projects")
def projects():
    if "user" not in session:
        return redirect("/")
    db = get_db()
    data = db.execute("SELECT * FROM projects").fetchall()
    projects = [{"id": p["id"], "title": p["title"], "description": p["description"],
                 "tech": p["tech"], "github": p["github"]} for p in data]
    return render_template("projects.html", projects=projects)

@app.route("/add_project", methods=["POST"])
def add_project():
    if "user" not in session:
        return redirect("/")
    db = get_db()
    db.execute(
        "INSERT INTO projects(title,description,tech,github,user) VALUES (?,?,?,?,?)",
        (request.form["title"], request.form["description"],
         request.form["tech"], request.form.get("github",""), session["user"])
    )
    db.commit()
    return redirect("/projects")

# ---------------- EVENTS ----------------
@app.route("/events")
def events():
    if "user" not in session:
        return redirect("/")
    db = get_db()
    data = db.execute("SELECT * FROM events ORDER BY date ASC").fetchall()
    user_events = []
    if "user_id" in session:
        ue = db.execute("SELECT event_id FROM user_events WHERE user_id=?",
                        (session["user_id"],)).fetchall()
        user_events = [r["event_id"] for r in ue]
    events = [{"id": e["id"], "title": e["title"], "date": e["date"],
               "time": e["time"], "description": e["description"],
               "interested": e["id"] in user_events} for e in data]
    return render_template("events.html", events=events)

@app.route("/event_interest", methods=["POST"])
def event_interest():
    if "user" not in session:
        return redirect("/")
    db = get_db()
    event_id = request.form["event_id"]
    user_id = session.get("user_id")
    existing = db.execute("SELECT id FROM user_events WHERE user_id=? AND event_id=?",
                          (user_id, event_id)).fetchone()
    if existing:
        db.execute("DELETE FROM user_events WHERE user_id=? AND event_id=?", (user_id, event_id))
    else:
        db.execute("INSERT INTO user_events(user_id, event_id) VALUES (?,?)", (user_id, event_id))
    db.commit()
    return redirect("/events")

# ---------------- COMMUNITIES ----------------
@app.route("/communities")
def communities():
    if "user" not in session:
        return redirect("/")
    db = get_db()
    data = db.execute("SELECT * FROM communities").fetchall()
    user_communities = []
    if "user_id" in session:
        uc = db.execute("SELECT community_id FROM user_communities WHERE user_id=?",
                        (session["user_id"],)).fetchall()
        user_communities = [r["community_id"] for r in uc]
    communities = [{"id": c["id"], "name": c["name"], "description": c["description"],
                    "joined": c["id"] in user_communities} for c in data]
    return render_template("communities.html", communities=communities)

@app.route("/join_community", methods=["POST"])
def join_community():
    if "user" not in session:
        return redirect("/")
    db = get_db()
    community_id = request.form["community_id"]
    user_id = session.get("user_id")
    existing = db.execute("SELECT id FROM user_communities WHERE user_id=? AND community_id=?",
                          (user_id, community_id)).fetchone()
    if existing:
        db.execute("DELETE FROM user_communities WHERE user_id=? AND community_id=?",
                   (user_id, community_id))
    else:
        db.execute("INSERT INTO user_communities(user_id, community_id) VALUES (?,?)",
                   (user_id, community_id))
    db.commit()
    return redirect("/communities")

# ---------------- PROFILE ----------------
@app.route("/profile")
def profile():
    if "user" not in session:
        return redirect("/")
    db = get_db()
    user_data = db.execute(
        "SELECT name,image,bio,about,skills FROM users WHERE name=?",
        (session["user"],)
    ).fetchone()
    if not user_data:
        return redirect("/")

    skills_list = []
    if user_data["skills"]:
        skills_list = [s.strip() for s in user_data["skills"].split(",") if s.strip()]

    post_count = db.execute("SELECT COUNT(*) as cnt FROM posts WHERE user=?",
                            (session["user"],)).fetchone()["cnt"]
    project_count = db.execute("SELECT COUNT(*) as cnt FROM projects WHERE user=?",
                               (session["user"],)).fetchone()["cnt"]
    community_count = 0
    if "user_id" in session:
        community_count = db.execute("SELECT COUNT(*) as cnt FROM user_communities WHERE user_id=?",
                                     (session["user_id"],)).fetchone()["cnt"]

    achievements = []
    if post_count >= 1:
        achievements.append({"icon": "✍️", "title": "First Post", "desc": "Shared your first update"})
    if post_count >= 5:
        achievements.append({"icon": "🔥", "title": "Active Builder", "desc": f"{post_count} posts shared"})
    if project_count >= 1:
        achievements.append({"icon": "🚀", "title": "Shipped It", "desc": "Added your first project"})
    if community_count >= 1:
        achievements.append({"icon": "🤝", "title": "Community Member", "desc": f"Joined {community_count} community"})
    if len(skills_list) >= 3:
        achievements.append({"icon": "⭐", "title": "Multi-Skilled", "desc": f"{len(skills_list)} skills listed"})
    if not achievements:
        achievements.append({"icon": "🌱", "title": "Just Started", "desc": "Welcome to BuildSpace!"})

    user = {
        "name": user_data["name"],
        "image": user_data["image"] or "",
        "bio": user_data["bio"] or "",
        "about": user_data["about"] or "",
        "skills": skills_list,
        "achievements": achievements,
        "post_count": post_count,
        "project_count": project_count,
    }
    return render_template("profile.html", user=user)

# ---------------- DB INIT ----------------
@app.route("/init_db")
def init_db():
    db = get_db()
    db.execute("""
    CREATE TABLE IF NOT EXISTS users(
        id INTEGER PRIMARY KEY,
        name TEXT,
        email TEXT UNIQUE,
        password TEXT,
        image TEXT,
        bio TEXT,
        about TEXT,
        skills TEXT
    )""")
    db.execute("CREATE TABLE IF NOT EXISTS posts(id INTEGER PRIMARY KEY, user TEXT, content TEXT, time TEXT)")
    db.execute("CREATE TABLE IF NOT EXISTS projects(id INTEGER PRIMARY KEY, title TEXT, description TEXT, tech TEXT, github TEXT, user TEXT)")
    db.execute("CREATE TABLE IF NOT EXISTS events(id INTEGER PRIMARY KEY, title TEXT, date TEXT, time TEXT, description TEXT)")
    db.execute("CREATE TABLE IF NOT EXISTS communities(id INTEGER PRIMARY KEY, name TEXT, description TEXT)")
    db.execute("CREATE TABLE IF NOT EXISTS user_events(id INTEGER PRIMARY KEY, user_id INTEGER, event_id INTEGER)")
    db.execute("CREATE TABLE IF NOT EXISTS user_communities(id INTEGER PRIMARY KEY, user_id INTEGER, community_id INTEGER)")

    # Seed events
    count = db.execute("SELECT COUNT(*) FROM events").fetchone()[0]
    if count == 0:
        events = [
            ("AI Hackathon 2026", "2026-06-15", "10:00 AM", "Build an AI app in 24 hours. Prizes worth ₹1L+. Open to all students."),
            ("Web Dev Workshop", "2026-05-20", "3:00 PM", "Hands-on session on building full-stack apps with Flask and React."),
            ("Open Source Day", "2026-05-28", "11:00 AM", "Contribute to real open-source projects alongside experienced mentors."),
            ("Resume Roast & Review", "2026-06-05", "5:00 PM", "Get your resume brutally reviewed by senior engineers and recruiters."),
        ]
        db.executemany("INSERT INTO events(title,date,time,description) VALUES (?,?,?,?)", events)

    # Seed communities
    count = db.execute("SELECT COUNT(*) FROM communities").fetchone()[0]
    if count == 0:
        communities = [
            ("AI Builders Circle", "Discuss LLM apps, ML projects, and model deployment tips."),
            ("Web Dev Guild", "Frontend, backend, and portfolio reviews for students."),
            ("Hackathon Squad", "Find teammates, brainstorm ideas, and prep winning demos."),
            ("Open Source Club", "Weekly contributions and code reviews for OSS projects."),
            ("Career Launchpad", "Interview prep, job referrals, and career advice from seniors."),
        ]
        db.executemany("INSERT INTO communities(name,description) VALUES (?,?)", communities)

    db.commit()

    # Add skills column if missing
    try:
        db.execute("ALTER TABLE users ADD COLUMN skills TEXT")
        db.commit()
    except:
        pass

    # Add user column to projects if missing
    try:
        db.execute("ALTER TABLE projects ADD COLUMN user TEXT")
        db.commit()
    except:
        pass

    return "DB Updated & Seeded"

if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
