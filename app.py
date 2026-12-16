import re, html, requests, webbrowser, threading
from datetime import datetime, timezone, timedelta
from docx import Document
from flask import Flask, request, render_template_string

GREENHOUSE = ["gitlab", "postman", "phonepe", "stripe", "rubrik"]
LEVER = ["meesho", "cred", "weekdayworks", "stable-money1", "drivetrain", "paytm"]
SKILLS = ["javascript", "typescript", "python", "java", "php", "sql", "html", "css",
          "react", "angular", "vue", "bootstrap", "node", "express", "flask", "django",
          "sqlite", "mysql", "postgresql", "mongodb", "rest api", "responsive",
          "numpy", "pandas", "matplotlib", "seaborn", "scikit-learn", "tensorflow",
          "data analysis", "data visualization", "machine learning", "excel",
          "tableau", "power bi", "git", "github", "docker", "aws", "linux"]
PLACES = ["india", "bengaluru", "bangalore", "pune", "hyderabad", "mumbai",
          "delhi", "gurugram", "gurgaon", "noida", "chennai", "kolkata",
          "jamshedpur"]

def has(word, text):
    return re.search(rf"\b{re.escape(word)}\b", text.lower())

def clean(title, text):
    words = (title + " " + text).lower()
    return words.replace("analytics", "analysis").replace("analyst", "analysis")

def check(title, place, text, date, mine, cutoff):
    match = [s for s in mine if has(s, clean(title, text))]
    t = title.lower()
    senior = re.search(r"senior|staff|lead|principal|manager|director", t)
    fresher = re.search(r"\b(intern|internship|trainee|fresher|graduate|junior|jr|associate|apprentice|entry.level)\b", t)
    num = r"(\d+)\s*(?:\+|(?:-|–|to)\s*\d+)?\s*(?:years|yrs)"
    low = text.lower()
    years = re.findall(num + r"[^.<]{0,40}experience", low)
    years += re.findall(r"experience[^.<\d]{0,20}" + num, low)
    too_high = any(int(y) > 2 for y in years)
    local = any(has(p, place) for p in PLACES)
    role = re.search(r"front[ -]?end|back[ -]?end|full[ -]?stack|web developer|data analy", t)
    ok = date > cutoff and local and (fresher or years) and not too_high and not senior and (match or role)
    return match if ok else None

def read_cv(file):
    if file.filename.lower().endswith(".docx"):
        doc = Document(file)
        parts = [p.text for p in doc.paragraphs]
        for table in doc.tables:
            for row in table.rows:
                parts += [cell.text for cell in row.cells]
        return "\n".join(parts)
    return file.read().decode("utf-8", errors="ignore")

def find_jobs(cv):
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
        match = check(title, place, text, date, mine, cutoff)
        if match is None:
            continue
        needed = [s for s in SKILLS if has(s, clean(title, text))]
        missing = [s for s in needed if s not in match]
        percent = round(100 * len(match) / len(needed)) if needed else 0
        label = "Strong" if percent >= 70 else "Good" if percent >= 40 else "Low"
        found.append((percent, label, title, place, match, missing, link))
    found.sort(key=lambda j: (j[0], len(j[4])), reverse=True)
    return mine, found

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
  .box { background:white; border:1px solid #e5e7eb; border-radius:10px; padding:18px; }
  .card { background:white; border:1px solid #e5e7eb; border-radius:10px;
          padding:18px; margin-top:14px; }
  .card h3 { margin:0 0 4px; }
  .place { color:#6b7280; margin:0 0 10px; }
  .tag { display:inline-block; background:#eff6ff; color:#1d4ed8; border-radius:20px;
         padding:3px 10px; margin:0 4px 8px 0; font-size:13px; }
  .miss { background:#fef2f2; color:#b91c1c; }
  .badge { float:right; border-radius:6px; padding:4px 10px; font-size:13px; font-weight:600; }
  .Strong { background:#dcfce7; color:#166534; }
  .Good { background:#fef9c3; color:#854d0e; }
  .Low { background:#f3f4f6; color:#4b5563; }
</style>

<header>
  <h1>My Job Matches</h1>
  <p>Fresher jobs in India, matched to my CV</p>
</header>

<main>
  <form class="box" method="post" enctype="multipart/form-data">
    <p><b>Upload your CV</b> (.docx or .txt), or leave empty to use cv.txt</p>
    <input type="file" name="cv" accept=".docx,.txt">
    <p><button>Search Jobs</button></p>
  </form>

  {% if searched %}
    <p>Skills found in your CV: <b>{{ mine|join(", ") }}</b></p>
    <p><b>{{ jobs|length }}</b> jobs found</p>
  {% endif %}

  {% for pct, label, title, place, matched, missing, link in jobs %}
    <div class="card">
      <span class="badge {{ label }}">{{ label }} match · {{ pct }}%</span>
      <h3>{{ title }}</h3>
      <p class="place">📍 {{ place }}</p>
      {% for s in matched %}<span class="tag">{{ s }}</span>{% endfor %}
      {% for s in missing %}<span class="tag miss">missing: {{ s }}</span>{% endfor %}
      <p><a class="apply" href="{{ link }}" target="_blank">Apply Now</a></p>
    </div>
  {% else %}
    {% if searched %}<div class="card">No new matches today. Check again tomorrow.</div>{% endif %}
  {% endfor %}
</main>
"""

app = Flask(__name__)

@app.route("/", methods=["GET", "POST"])
def home():
    searched = request.method == "POST" or "search" in request.args
    mine, jobs = [], []
    if searched:
        file = request.files.get("cv")
        if file and file.filename:
            cv = read_cv(file)
        else:
            cv = open("cv.txt", encoding="utf-8").read()
        mine, jobs = find_jobs(cv)
    return render_template_string(PAGE, jobs=jobs, searched=searched, mine=mine)

if __name__ == "__main__":
    threading.Timer(2, webbrowser.open, ["http://127.0.0.1:5000/?search=1"]).start()
    app.run()