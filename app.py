import os, re, json, time, html, requests, webbrowser, threading
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone, timedelta
from docx import Document
from flask import Flask, request, render_template

GREENHOUSE = ["gitlab", "stripe", "rubrik", "twilio", "hackerrank", "crashplan",
              "nirmata", "enterpret", "prophecysimpledatalabs", "eventsandinterns"]
SMARTRECRUITERS = ["BoschGroup"]
ADZUNA_SEARCHES = ["intern developer", "fresher python", "junior frontend", "data analyst fresher"]
ASHBY = ["interview-kickstart", "composio", "aiprise", "pravah", "harvey"]
WORKABLE = ["richpanel-1"]
LEVER = ["hevodata", "Wayground", "merklescience", "clovirtualfashion",
         "veeva", "weekdayworks", "meesho", "cred", "paytm"]
SOURCES = [("Greenhouse", GREENHOUSE), ("Lever", LEVER), ("Ashby", ASHBY),
           ("Workable", WORKABLE), ("SmartRecruiters", SMARTRECRUITERS)]
SKILLS = ["javascript", "typescript", "python", "java", "php", "sql", "html", "css",
          "react", "angular", "vue", "bootstrap", "node", "express", "flask", "django",
          "sqlite", "mysql", "postgresql", "mongodb", "rest api", "responsive",
          "numpy", "pandas", "matplotlib", "seaborn", "scikit-learn", "tensorflow",
          "data analysis", "data visualization", "machine learning", "excel",
          "tableau", "power bi", "git", "github", "docker", "aws", "linux"]
BIG = [("TCS", "https://www.tcs.com/careers/india"),
       ("Wipro", "https://careers.wipro.com"),
       ("Dell", "https://jobs.dell.com"),
       ("Infosys", "https://www.infosys.com/careers/"),
       ("HCLTech", "https://www.hcltech.com/careers"),
       ("Cognizant", "https://careers.cognizant.com"),
       ("Capgemini", "https://www.capgemini.com/in-en/careers/"),
       ("Accenture", "https://www.accenture.com/in-en/careers"),
       ("EY", "https://www.ey.com/en_in/careers"),
       ("Internshala", "https://internshala.com/fresher-jobs/"),
       ("Naukri", "https://www.naukri.com/fresher-jobs"),
       ("LinkedIn", "https://www.linkedin.com/jobs/"),
       ("Unstop", "https://unstop.com/jobs")]
DEV = {"name": "Animesh Singh",
       "role": "BCA student | Web development and data analytics",
       "college": "Sikkim Manipal Institute of Technology",
       "city": "Jamshedpur, Jharkhand",
       "github": "https://github.com/animeshgit01",
       "linkedin": "https://www.linkedin.com/in/01animeshsingh",
       "skills": ["Python", "JavaScript", "React", "Flask", "Node.js", "SQL",
                  "Pandas", "Scikit-learn", "Tableau", "Git"]}
SAVE_FILE = "last_search.json"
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

def get_json(url, **kwargs):
    return requests.get(url, timeout=10, **kwargs).json()

def fetch_greenhouse(c):
    jobs = []
    for j in get_json(f"https://boards-api.greenhouse.io/v1/boards/{c}/jobs?content=true")["jobs"]:
        date = datetime.fromisoformat(j.get("first_published") or j["updated_at"])
        jobs.append((j["title"], j["location"]["name"],
                     html.unescape(j["content"]), date, j["absolute_url"]))
    return jobs

def fetch_lever(c):
    jobs = []
    for j in get_json(f"https://api.lever.co/v0/postings/{c}?mode=json"):
        date = datetime.fromtimestamp(j["createdAt"] / 1000, timezone.utc)
        text = j.get("descriptionPlain", "") + str(j.get("lists", ""))
        jobs.append((j["text"], j["categories"].get("location", ""), text, date, j["hostedUrl"]))
    return jobs

def fetch_ashby(c):
    jobs = []
    for j in get_json(f"https://api.ashbyhq.com/posting-api/job-board/{c}")["jobs"]:
        date = datetime.fromisoformat(j["publishedAt"].replace("Z", "+00:00")) if j.get("publishedAt") else datetime.now(timezone.utc)
        jobs.append((j["title"], str(j.get("location", "")), j.get("descriptionPlain", ""),
                     date, j.get("jobUrl") or j.get("applyUrl")))
    return jobs

def fetch_workable(c):
    jobs = []
    for j in get_json(f"https://apply.workable.com/api/v1/widget/accounts/{c}?details=true")["jobs"]:
        place = " ".join(j.get(k) or "" for k in ("city", "state", "country"))
        raw = j.get("published_on") or j.get("created_at")
        date = datetime.fromisoformat(raw).replace(tzinfo=timezone.utc) if raw else datetime.now(timezone.utc)
        jobs.append((j["title"], place, j.get("description", ""), date,
                     j.get("url") or j.get("application_url")))
    return jobs

def fetch_smartrecruiters(c):
    jobs = []
    url = f"https://api.smartrecruiters.com/v1/companies/{c}/postings"
    for q in ["intern", "graduate", "junior"]:
        for j in get_json(url, params={"q": q, "country": "in", "limit": 20})["content"]:
            detail = get_json(f"{url}/{j['id']}")
            sections = detail.get("jobAd", {}).get("sections", {})
            text = " ".join(sec.get("text", "") for sec in sections.values())
            loc = j.get("location", {})
            place = loc.get("city", "") + (" India" if loc.get("country") == "in" else "")
            date = datetime.fromisoformat(j["releasedDate"].replace("Z", "+00:00"))
            jobs.append((j["name"], place, html.unescape(text), date,
                         f"https://jobs.smartrecruiters.com/{c}/{j['id']}"))
    return jobs

def fetch_adzuna(q):
    jobs = []
    params = {"app_id": os.environ["ADZUNA_APP_ID"], "app_key": os.environ["ADZUNA_APP_KEY"],
              "what": q, "results_per_page": 50, "max_days_old": 30, "sort_by": "date"}
    for j in get_json("https://api.adzuna.com/v1/api/jobs/in/search/1", params=params)["results"]:
        date = datetime.fromisoformat(j["created"].replace("Z", "+00:00"))
        jobs.append((re.sub("<[^>]+>", "", j["title"]), j["location"]["display_name"] + ", India",
                     j["description"], date, j["redirect_url"]))
    return jobs

def safe(func, name):
    try:
        return func(name)
    except Exception:
        print("Skipped", name)
        return []

CACHE = {"time": 0, "jobs": []}

def fetch_all():
    if time.time() - CACHE["time"] < 3600:      # reuse results for 1 hour
        return CACHE["jobs"]
    tasks = [(fetch_greenhouse, c) for c in GREENHOUSE] + [(fetch_lever, c) for c in LEVER]
    tasks += [(fetch_ashby, c) for c in ASHBY] + [(fetch_workable, c) for c in WORKABLE]
    tasks += [(fetch_smartrecruiters, c) for c in SMARTRECRUITERS]
    if os.environ.get("ADZUNA_APP_ID") and os.environ.get("ADZUNA_APP_KEY"):
        tasks += [(fetch_adzuna, q) for q in ADZUNA_SEARCHES]
    with ThreadPoolExecutor(max_workers=12) as pool:   # fetch many sites at once
        results = pool.map(lambda t: safe(t[0], t[1]), tasks)
    CACHE["jobs"] = [job for result in results for job in result]
    CACHE["time"] = time.time()
    return CACHE["jobs"]

def find_jobs(cv):
    mine = [s for s in SKILLS if has(s, cv)]
    cutoff = datetime.now(timezone.utc) - timedelta(days=30)
    jobs = fetch_all()
    print("Jobs fetched:", len(jobs), "| CV skills:", mine)

    found = []
    seen = set()
    for title, place, text, date, link in jobs:
        if link in seen:
            continue
        seen.add(link)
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

def save_summary(mine, jobs):
    data = {"time": datetime.now().strftime("%d %b %Y, %I:%M %p"),
            "skills": mine, "total": len(jobs),
            "strong": sum(1 for j in jobs if j[1] == "Strong"),
            "top": [{"title": j[2], "place": j[3], "pct": j[0], "link": j[6]} for j in jobs[:5]]}
    with open(SAVE_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f)

def load_summary():
    try:
        with open(SAVE_FILE, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return None

NAV = [("home", "/", "🏠 Home"), ("jobs", "/jobs", "🔍 Jobs"),
       ("companies", "/companies", "🏢 Companies"), ("help", "/help", "❓ How it works"),
       ("devs", "/developers", "👨‍💻 Developers")]

app = Flask(__name__)

@app.context_processor
def shared():
    return {"dev": DEV, "big": BIG, "nav": NAV}

@app.route("/")
def home():
    total = sum(len(names) for _, names in SOURCES)
    return render_template("home.html", active="home", last=load_summary(), total_companies=total)

@app.route("/jobs", methods=["GET", "POST"])
def jobs_page():
    searched = request.method == "POST" or "search" in request.args
    mine, jobs = [], []
    if searched:
        file = request.files.get("cv")
        if file and file.filename:
            cv = read_cv(file)
        else:
            cv = open("cv.txt", encoding="utf-8").read()
        mine, jobs = find_jobs(cv)
        save_summary(mine, jobs)
    return render_template("jobs.html", active="jobs", jobs=jobs, searched=searched, mine=mine)

@app.route("/companies")
def companies():
    return render_template("companies.html", active="companies", sources=SOURCES)

@app.route("/help")
def help_page():
    return render_template("help.html", active="help")

@app.route("/developers")
def developers():
    return render_template("developers.html", active="devs")

if __name__ == "__main__":
    threading.Timer(2, webbrowser.open, ["http://127.0.0.1:5000/jobs?search=1"]).start()
    app.run()