import os, re, html, requests, webbrowser, threading
from datetime import datetime, timezone, timedelta
from docx import Document
from flask import Flask, request, render_template_string

GREENHOUSE = ["gitlab", "stripe", "rubrik", "twilio", "hackerrank", "crashplan",
              "nirmata", "enterpret", "prophecysimpledatalabs", "eventsandinterns"]
SMARTRECRUITERS = ["BoschGroup"]
ADZUNA_SEARCHES = ["intern developer", "fresher python", "junior frontend", "data analyst fresher"]
ASHBY = ["interview-kickstart", "composio", "aiprise", "pravah", "harvey"]
WORKABLE = ["richpanel-1"]
LEVER = ["hevodata", "Wayground", "merklescience", "clovirtualfashion",
         "veeva", "weekdayworks", "meesho", "cred", "paytm"]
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

    for c in ASHBY:
        try:
            url = f"https://api.ashbyhq.com/posting-api/job-board/{c}"
            for j in requests.get(url, timeout=30).json()["jobs"]:
                date = datetime.fromisoformat(j["publishedAt"].replace("Z", "+00:00")) if j.get("publishedAt") else datetime.now(timezone.utc)
                jobs.append((j["title"], str(j.get("location", "")),
                             j.get("descriptionPlain", ""), date,
                             j.get("jobUrl") or j.get("applyUrl")))
        except Exception:
            print("Skipped", c)

    for c in WORKABLE:
        try:
            url = f"https://apply.workable.com/api/v1/widget/accounts/{c}?details=true"
            for j in requests.get(url, timeout=30).json()["jobs"]:
                place = " ".join(j.get(k) or "" for k in ("city", "state", "country"))
                raw = j.get("published_on") or j.get("created_at")
                date = datetime.fromisoformat(raw).replace(tzinfo=timezone.utc) if raw else datetime.now(timezone.utc)
                jobs.append((j["title"], place, j.get("description", ""), date,
                             j.get("url") or j.get("application_url")))
        except Exception:
            print("Skipped", c)

    for c in SMARTRECRUITERS:
        try:
            for q in ["intern", "graduate", "junior"]:
                url = f"https://api.smartrecruiters.com/v1/companies/{c}/postings"
                listed = requests.get(url, params={"q": q, "country": "in", "limit": 20}, timeout=30).json()["content"]
                for j in listed:
                    detail = requests.get(f"{url}/{j['id']}", timeout=30).json()
                    sections = detail.get("jobAd", {}).get("sections", {})
                    text = " ".join(sec.get("text", "") for sec in sections.values())
                    loc = j.get("location", {})
                    place = loc.get("city", "") + (" India" if loc.get("country") == "in" else "")
                    date = datetime.fromisoformat(j["releasedDate"].replace("Z", "+00:00"))
                    jobs.append((j["name"], place, html.unescape(text), date,
                                 f"https://jobs.smartrecruiters.com/{c}/{j['id']}"))
        except Exception:
            print("Skipped", c)

    app_id, app_key = os.environ.get("ADZUNA_APP_ID"), os.environ.get("ADZUNA_APP_KEY")
    if app_id and app_key:
        for q in ADZUNA_SEARCHES:
            try:
                params = {"app_id": app_id, "app_key": app_key, "what": q,
                          "results_per_page": 50, "max_days_old": 30, "sort_by": "date"}
                url = "https://api.adzuna.com/v1/api/jobs/in/search/1"
                for j in requests.get(url, params=params, timeout=30).json()["results"]:
                    date = datetime.fromisoformat(j["created"].replace("Z", "+00:00"))
                    jobs.append((re.sub("<[^>]+>", "", j["title"]),
                                 j["location"]["display_name"] + ", India",
                                 j["description"], date, j["redirect_url"]))
            except Exception:
                print("Skipped Adzuna:", q)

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
  .links a { display:inline-block; background:#f3f4f6; color:#1f2937; border-radius:20px;
             padding:6px 14px; margin:0 6px 8px 0; text-decoration:none; font-size:14px; }
  .links a:hover { background:#e5e7eb; }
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

  <div class="box links" style="margin-top:14px">
    <p><b>Big company career pages</b></p>
    {% for name, url in big %}<a href="{{ url }}" target="_blank">{{ name }}</a>{% endfor %}
  </div>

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
    return render_template_string(PAGE, jobs=jobs, searched=searched, mine=mine, big=BIG)

if __name__ == "__main__":
    threading.Timer(2, webbrowser.open, ["http://127.0.0.1:5000/?search=1"]).start()
    app.run()