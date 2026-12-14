<<<<<<< HEAD
import re, html, requests, webbrowser, threading
from datetime import datetime, timezone, timedelta
from flask import Flask, request, render_template_string

GREENHOUSE = ["gitlab", "postman", "phonepe"]
LEVER = ["meesho", "cred"]
SKILLS = ["javascript", "react", "python", "php", "sql", "node", "html", "css"]
PLACES = ["india", "bengaluru", "bangalore", "pune", "hyderabad", "mumbai",
          "delhi", "gurugram", "gurgaon", "noida", "chennai", "kolkata",
          "jamshedpur", "remote"]

def has(word, text):
    return re.search(rf"\b{word}\b", text.lower())

def find_jobs():
    cv = open("cv.txt", encoding="utf-8").read()
    mine = [s for s in SKILLS if has(s, cv)]
    cutoff = datetime.now(timezone.utc) - timedelta(days=30)
    jobs = []

    for c in GREENHOUSE:
        try:
            url = f"https://boards-api.greenhouse.io/v1/boards/{c}/jobs?content=true"
            for j in requests.get(url, timeout=30).json()["jobs"]:
                date = datetime.fromisoformat(j.get("first_published") or j["updated_at"])
                jobs.append((j["title"], j["location"]["name"],
                             html.unescape(j["content"]), date, j["absolute_url"]))
        except Exception:
            print("Skipped", c)

    for c in LEVER:
        try:
            url = f"https://api.lever.co/v0/postings/{c}?mode=json"
            for j in requests.get(url, timeout=30).json():
                date = datetime.fromtimestamp(j["createdAt"] / 1000, timezone.utc)
                text = j.get("descriptionPlain", "") + str(j.get("lists", ""))
                jobs.append((j["text"], j["categories"].get("location", ""),
                             text, date, j["hostedUrl"]))
        except Exception:
            print("Skipped", c)

    print("Jobs fetched:", len(jobs), "| CV skills:", mine)

    found = []
    for title, place, text, date, link in jobs:
        # DA: treats "analyst" and "analytics" as "analysis"
        words = (title + " " + text).lower().replace("analytics", "analysis").replace("analyst", "analysis")
        match = [s for s in mine if has(s, words)]
        t = title.lower()
        senior = re.search(r"senior|staff|lead|principal|manager|director", t)
        fresher = re.search(r"\b(intern|internship|trainee|fresher|graduate|junior|jr|associate|apprentice|entry.level)\b", t)

        num = r"(\d+)\s*(?:\+|(?:-|–|to)\s*\d+)?\s*(?:years|yrs)"
        low = text.lower()
        years = re.findall(num + r"[^.<]{0,40}experience", low)
        years += re.findall(r"experience[^.<\d]{0,20}" + num, low)
        too_high = any(int(y) > 2 for y in years)
        entry = fresher or years
        local = any(has(p, place) for p in PLACES)

        # FS, frontend, backend, web and DA job titles
        role = re.search(r"front[ -]?end|back[ -]?end|full[ -]?stack|web developer|data analy", t)

        if date > cutoff and local and entry and not too_high and not senior and (match or role):
            found.append((len(match), title, place, ", ".join(match), link))
    return sorted(found, reverse=True)

PAGE = """
<!doctype html>
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>My Job Matches</title>
<style>
  body { margin:0; font-family:'Segoe UI', sans-serif; background:#f4f6f9; color:#1f2937; }
  header { background:#111827; color:white; padding:28px 16px; text-align:center; }
  header h1 { margin:0 0 6px; }
  header p { margin:0; color:#cbd5e1; }
  main { max-width:720px; margin:auto; padding:20px 16px; }
  button, .apply { background:#2563eb; color:white; border:0; border-radius:6px;
                   padding:10px 20px; font-size:15px; cursor:pointer; text-decoration:none; }
  button:hover, .apply:hover { background:#1d4ed8; }
  .card { background:white; border:1px solid #e5e7eb; border-radius:10px;
          padding:18px; margin-top:14px; }
  .card h3 { margin:0 0 4px; }
  .place { color:#6b7280; margin:0 0 10px; }
  .tag { display:inline-block; background:#eff6ff; color:#1d4ed8; border-radius:20px;
         padding:3px 10px; margin:0 4px 8px 0; font-size:13px; }
</style>

<header>
  <h1>My Job Matches</h1>
  <p>Fresher jobs in India, matched to my CV</p>
</header>

<main>
  <form><button name="search" value="1">Search Jobs</button></form>
  {% if searched %}<p><b>{{ jobs|length }}</b> jobs found</p>{% endif %}

  {% for score, title, place, skills, link in jobs %}
    <div class="card">
      <h3>{{ title }}</h3>
      <p class="place">📍 {{ place }}</p>
      {% if skills %}
        {% for s in skills.split(", ") %}<span class="tag">{{ s }}</span>{% endfor %}
      {% endif %}
      <p><a class="apply" href="{{ link }}" target="_blank">Apply Now</a></p>
    </div>
  {% else %}
    {% if searched %}<div class="card">No new matches today. Check again tomorrow.</div>{% endif %}
  {% endfor %}
</main>
"""

app = Flask(__name__)

@app.route("/")
def home():
    searched = "search" in request.args
    jobs = find_jobs() if searched else []
    return render_template_string(PAGE, jobs=jobs, searched=searched)

threading.Timer(2, webbrowser.open, ["http://127.0.0.1:5000/?search=1"]).start()
=======
import re, html, requests, webbrowser, threading
from datetime import datetime, timezone, timedelta
from flask import Flask, request, render_template_string

GREENHOUSE = ["gitlab", "postman", "phonepe"]
LEVER = ["meesho", "cred"]
SKILLS = ["javascript", "react", "python", "php", "sql", "node", "html", "css"]
PLACES = ["india", "bengaluru", "bangalore", "pune", "hyderabad", "mumbai",
          "delhi", "gurugram", "gurgaon", "noida", "chennai", "kolkata",
          "jamshedpur", "remote"]

def has(word, text):
    return re.search(rf"\b{word}\b", text.lower())

def find_jobs():
    cv = open("cv.txt", encoding="utf-8").read()
    mine = [s for s in SKILLS if has(s, cv)]
    cutoff = datetime.now(timezone.utc) - timedelta(days=30)
    jobs = []

    for c in GREENHOUSE:
        try:
            url = f"https://boards-api.greenhouse.io/v1/boards/{c}/jobs?content=true"
            for j in requests.get(url, timeout=30).json()["jobs"]:
                date = datetime.fromisoformat(j.get("first_published") or j["updated_at"])
                jobs.append((j["title"], j["location"]["name"],
                             html.unescape(j["content"]), date, j["absolute_url"]))
        except Exception:
            print("Skipped", c)

    for c in LEVER:
        try:
            url = f"https://api.lever.co/v0/postings/{c}?mode=json"
            for j in requests.get(url, timeout=30).json():
                date = datetime.fromtimestamp(j["createdAt"] / 1000, timezone.utc)
                text = j.get("descriptionPlain", "") + str(j.get("lists", ""))
                jobs.append((j["text"], j["categories"].get("location", ""),
                             text, date, j["hostedUrl"]))
        except Exception:
            print("Skipped", c)

    print("Jobs fetched:", len(jobs), "| CV skills:", mine)

    found = []
    for title, place, text, date, link in jobs:
        # DA: treats "analyst" and "analytics" as "analysis"
        words = (title + " " + text).lower().replace("analytics", "analysis").replace("analyst", "analysis")
        match = [s for s in mine if has(s, words)]
        t = title.lower()
        senior = re.search(r"senior|staff|lead|principal|manager|director", t)
        fresher = re.search(r"\b(intern|internship|trainee|fresher|graduate|junior|jr|associate|apprentice|entry.level)\b", t)

        num = r"(\d+)\s*(?:\+|(?:-|–|to)\s*\d+)?\s*(?:years|yrs)"
        low = text.lower()
        years = re.findall(num + r"[^.<]{0,40}experience", low)
        years += re.findall(r"experience[^.<\d]{0,20}" + num, low)
        too_high = any(int(y) > 2 for y in years)
        entry = fresher or years
        local = any(has(p, place) for p in PLACES)

        # FS, frontend, backend, web and DA job titles
        role = re.search(r"front[ -]?end|back[ -]?end|full[ -]?stack|web developer|data analy", t)

        if date > cutoff and local and entry and not too_high and not senior and (match or role):
            found.append((len(match), title, place, ", ".join(match), link))
    return sorted(found, reverse=True)

PAGE = """
<!doctype html>
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>My Job Matches</title>
<style>
  body { margin:0; font-family:'Segoe UI', sans-serif; background:#f4f6f9; color:#1f2937; }
  header { background:#111827; color:white; padding:28px 16px; text-align:center; }
  header h1 { margin:0 0 6px; }
  header p { margin:0; color:#cbd5e1; }
  main { max-width:720px; margin:auto; padding:20px 16px; }
  button, .apply { background:#2563eb; color:white; border:0; border-radius:6px;
                   padding:10px 20px; font-size:15px; cursor:pointer; text-decoration:none; }
  button:hover, .apply:hover { background:#1d4ed8; }
  .card { background:white; border:1px solid #e5e7eb; border-radius:10px;
          padding:18px; margin-top:14px; }
  .card h3 { margin:0 0 4px; }
  .place { color:#6b7280; margin:0 0 10px; }
  .tag { display:inline-block; background:#eff6ff; color:#1d4ed8; border-radius:20px;
         padding:3px 10px; margin:0 4px 8px 0; font-size:13px; }
</style>

<header>
  <h1>My Job Matches</h1>
  <p>Fresher jobs in India, matched to my CV</p>
</header>

<main>
  <form><button name="search" value="1">Search Jobs</button></form>
  {% if searched %}<p><b>{{ jobs|length }}</b> jobs found</p>{% endif %}

  {% for score, title, place, skills, link in jobs %}
    <div class="card">
      <h3>{{ title }}</h3>
      <p class="place">📍 {{ place }}</p>
      {% if skills %}
        {% for s in skills.split(", ") %}<span class="tag">{{ s }}</span>{% endfor %}
      {% endif %}
      <p><a class="apply" href="{{ link }}" target="_blank">Apply Now</a></p>
    </div>
  {% else %}
    {% if searched %}<div class="card">No new matches today. Check again tomorrow.</div>{% endif %}
  {% endfor %}
</main>
"""

app = Flask(__name__)

@app.route("/")
def home():
    searched = "search" in request.args
    jobs = find_jobs() if searched else []
    return render_template_string(PAGE, jobs=jobs, searched=searched)

threading.Timer(2, webbrowser.open, ["http://127.0.0.1:5000/?search=1"]).start()
>>>>>>> 7bcc0e0 (Initial commit)
app.run()