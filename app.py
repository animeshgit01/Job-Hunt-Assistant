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
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>JobHunt | Career Dashboard</title>
<style>
:root{--bg:#f5f7fb;--panel:#fff;--ink:#172033;--muted:#778198;--line:#e8ecf3;--blue:#4568f5;--nav:#111a2e}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font-family:Inter,"Segoe UI",Arial,sans-serif}
.layout{min-height:100vh}.sidebar{position:fixed;inset:0 auto 0 0;width:245px;background:var(--nav);color:#fff;padding:26px 18px;display:flex;flex-direction:column}
.brand{font-size:22px;font-weight:800;letter-spacing:.3px;padding:0 12px 30px}.brand span{color:#8da2ff}
.nav-label{font-size:10px;color:#8290aa;letter-spacing:1.5px;padding:10px 12px}
.nav a{display:flex;gap:13px;align-items:center;color:#b9c3d6;text-decoration:none;padding:12px;border-radius:10px;margin:3px 0;font-size:14px}
.nav a:hover,.nav a.active{background:#263451;color:#fff}.nav .ico{width:20px;text-align:center;font-size:17px}
.side-bottom{margin-top:auto;color:#8d9ab2;font-size:12px;padding:12px}
.main{margin-left:245px;padding:30px 38px;max-width:1500px}.topbar{display:flex;justify-content:space-between;align-items:center;margin-bottom:28px}
.eyebrow{font-size:12px;color:var(--muted);margin-bottom:7px}.topbar h1{font-size:27px;margin:0}.top-right{font-size:13px;color:var(--muted)}
.welcome{background:linear-gradient(115deg,#263f9c,#5575ff);color:#fff;border-radius:18px;padding:27px 30px;display:flex;justify-content:space-between;align-items:center;gap:20px;margin-bottom:22px}
.welcome h2{margin:0 0 8px;font-size:23px}.welcome p{margin:0;color:#e0e7ff;font-size:14px}.welcome .cta{background:#fff;color:#2945b5;text-decoration:none;padding:11px 16px;border-radius:9px;font-weight:700;font-size:13px;white-space:nowrap}
.stats{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:15px;margin-bottom:22px}.stat,.panel,.job{background:var(--panel);border:1px solid var(--line);border-radius:14px}
.stat{padding:18px}.stat .label{font-size:12px;color:var(--muted)}.stat strong{display:block;font-size:27px;margin:8px 0 3px}.stat small{color:#8b95a8;font-size:11px}
.grid{display:grid;grid-template-columns:minmax(0,1.5fr) minmax(260px,1fr);gap:18px}.panel{padding:21px;margin-bottom:18px}.panel-head{display:flex;justify-content:space-between;align-items:center;margin-bottom:15px}.panel h3{margin:0;font-size:16px}.muted{color:var(--muted);font-size:13px}
.upload{border:1.5px dashed #cbd4e5;background:#fafbff;padding:20px;border-radius:12px}.upload input{max-width:100%;font-size:13px}.btn{display:inline-block;background:var(--blue);color:#fff;border:0;border-radius:8px;padding:11px 17px;font-size:13px;font-weight:700;text-decoration:none;cursor:pointer}.btn:hover{background:#3154e8}
.links{display:flex;flex-wrap:wrap;gap:8px}.links a{background:#f1f4fb;color:#35415b;text-decoration:none;padding:8px 11px;border-radius:8px;font-size:12px}.links a:hover{background:#e4eaff;color:#2945b5}
.skill{display:inline-block;background:#edf1ff;color:#3d57c7;border-radius:20px;padding:6px 10px;margin:4px;font-size:12px}
.job{padding:19px;margin:12px 0}.job h3{margin:0 0 6px;font-size:16px}.job p{margin:5px 0 12px}.tag{display:inline-block;background:#edf1ff;color:#3454cb;border-radius:20px;padding:5px 9px;margin:3px;font-size:11px}.miss{background:#fff0f0;color:#bd4545}.badge{float:right;border-radius:20px;padding:5px 10px;font-size:11px;font-weight:700}.Strong{background:#e2f8eb;color:#167443}.Good{background:#fff4d9;color:#92630c}.Low{background:#edf0f5;color:#586174}
.empty{padding:25px;text-align:center;color:var(--muted);background:#fafbfe;border-radius:10px;font-size:13px}
.developer{display:flex;gap:15px;align-items:center;padding:16px 0;border-bottom:1px solid var(--line)}.avatar{width:44px;height:44px;border-radius:14px;background:#e9edff;color:#425fe0;display:grid;place-items:center;font-weight:800}.developer:last-child{border:0}
footer{padding:18px 0;color:#9aa3b4;font-size:11px}
@media(max-width:900px){.sidebar{width:190px}.main{margin-left:190px;padding:24px}.stats{grid-template-columns:repeat(2,1fr)}.grid{grid-template-columns:1fr}}
@media(max-width:620px){.sidebar{position:static;width:auto;padding:14px}.brand{padding:4px 8px 12px}.nav{display:flex;overflow:auto}.nav-label,.side-bottom{display:none}.nav a{white-space:nowrap;padding:9px}.main{margin:0;padding:18px}.topbar{margin-bottom:18px}.welcome{display:block}.welcome .cta{display:inline-block;margin-top:17px}.stats{gap:9px}.stat{padding:13px}.stat strong{font-size:22px}}
</style>
</head>
<body>
<div class="layout">
<aside class="sidebar">
  <div class="brand">Job<span>Hunt</span><small style="font-size:10px;color:#8d9ab2;font-weight:500"> ASSISTANT</small></div>
  <div class="nav-label">WORKSPACE</div>
  <nav class="nav">
    <a class="{{ 'active' if page == 'home' else '' }}" href="/"><span class="ico">⌂</span>Home</a>
    <a class="{{ 'active' if page == 'jobs' else '' }}" href="/?page=jobs"><span class="ico">▤</span>Job Matches</a>
    <a class="{{ 'active' if page == 'resources' else '' }}" href="/?page=resources"><span class="ico">↗</span>Career Resources</a>
    <a class="{{ 'active' if page == 'developers' else '' }}" href="/?page=developers"><span class="ico">♧</span>Developers</a>
    <a class="{{ 'active' if page == 'about' else '' }}" href="/?page=about"><span class="ico">ⓘ</span>About</a>
  </nav>
  <div class="side-bottom">Personal job search workspace<br>India · Fresher & entry-level roles</div>
</aside>
<main class="main">
  <div class="topbar"><div><div class="eyebrow">JOBHUNT / {{ page|upper }}</div><h1>{{ headings.get(page, 'Dashboard') }}</h1></div><div class="top-right">Career dashboard&nbsp; • &nbsp;India</div></div>

  {% if page == 'home' %}
  <section class="welcome"><div><h2>Find your next opportunity.</h2><p>Discover fresher and junior roles matched with the skills in your CV.</p></div><a class="cta" href="/?page=jobs">View job matches →</a></section>
  <section class="stats">
    <div class="stat"><span class="label">Matching jobs</span><strong>{{ jobs|length if searched else '—' }}</strong><small>{% if searched %}From your latest search{% else %}Run a search to view results{% endif %}</small></div>
    <div class="stat"><span class="label">Skills detected</span><strong>{{ mine|length if searched else '—' }}</strong><small>Extracted from your CV</small></div>
    <div class="stat"><span class="label">Career resources</span><strong>{{ big|length }}</strong><small>Company & job portals</small></div>
    <div class="stat"><span class="label">Search window</span><strong>30 days</strong><small>Recent job postings</small></div>
  </section>
  <div class="grid">
    <section class="panel"><div class="panel-head"><h3>Search jobs with your CV</h3><span class="muted">DOCX / TXT</span></div>
      <form method="post" enctype="multipart/form-data" class="upload">
        <p style="font-size:13px;margin-top:0"><b>Upload your latest CV</b></p>
        <p class="muted">We'll identify your skills and look for relevant entry-level jobs. Leave the upload empty to use cv.txt.</p>
        <input type="file" name="cv" accept=".docx,.txt">
        <p style="margin-bottom:0"><button class="btn" type="submit">Search matching jobs</button></p>
      </form>
    </section>
    <section class="panel"><div class="panel-head"><h3>Quick links</h3></div><div class="links">
      {% for name,url in big[:8] %}<a href="{{ url }}" target="_blank" rel="noopener">{{ name }} ↗</a>{% endfor %}
    </div><p class="muted" style="margin-top:16px">Explore more employers and job portals in Career Resources.</p><a href="/?page=resources" class="btn">Explore resources</a></section>
  </div>
  {% if searched %}
  <section class="panel"><div class="panel-head"><h3>Your CV skills</h3><span class="muted">{{ mine|length }} detected</span></div>
    {% for skill in mine %}<span class="skill">{{ skill }}</span>{% else %}<p class="muted">No recognised skills were found. Check your CV text.</p>{% endfor %}
  </section>
  {% endif %}
  {% elif page == 'jobs' %}
  <section class="panel"><div class="panel-head"><h3>Your job matches</h3><span class="muted">{{ jobs|length }} results</span></div>
    {% if not searched %}<div class="empty">No search has been run in this session yet. Go to Home and upload your CV to find matching roles.</div><p><a class="btn" href="/">Go to Home</a></p>{% endif %}
    {% for pct,label,title,place,matched,missing,link in jobs %}
    <article class="job"><span class="badge {{ label }}">{{ label }} · {{ pct }}%</span><h3>{{ title }}</h3><p class="muted">📍 {{ place }}</p>
      {% for skill in matched %}<span class="tag">{{ skill }}</span>{% endfor %}
      {% for skill in missing %}<span class="tag miss">Missing: {{ skill }}</span>{% endfor %}
      <p style="margin-top:15px"><a class="btn" href="{{ link }}" target="_blank" rel="noopener">Apply now ↗</a></p>
    </article>
    {% else %}{% if searched %}<div class="empty">No matching jobs found. Try updating your CV or search again later.</div>{% endif %}{% endfor %}
  </section>
  {% elif page == 'resources' %}
  <section class="panel"><div class="panel-head"><h3>Company career pages & job portals</h3><span class="muted">{{ big|length }} links</span></div><p class="muted">Open the official career pages below to explore opportunities and apply directly.</p><div class="links">{% for name,url in big %}<a href="{{ url }}" target="_blank" rel="noopener">{{ name }} ↗</a>{% endfor %}</div></section>
  <section class="panel"><h3>Search tips</h3><p class="muted">Keep your CV updated with relevant skills, projects, education and contact details. The matcher currently checks recent postings, entry-level wording, supported Indian locations and skill relevance.</p></section>
  {% elif page == 'developers' %}
  <section class="panel"><h3>Development team</h3><p class="muted">Project credits and contributor information.</p>
    <div class="developer"><div class="avatar">D</div><div><b>Project Developer</b><div class="muted">Add developer name · role · GitHub / LinkedIn profile</div></div></div>
    <p class="muted" style="margin-top:16px">Update this section in the PAGE template with the actual developer or team details before publishing.</p>
  </section>
  <section class="panel"><h3>Built with</h3><div class="links"><a>Python</a><a>Flask</a><a>HTML & CSS</a><a>Greenhouse API</a><a>Lever API</a><a>Ashby API</a><a>Workable API</a><a>SmartRecruiters API</a><a>Adzuna API (optional)</a></div></section>
  {% elif page == 'about' %}
  <section class="panel"><h3>About JobHunt Assistant</h3><p class="muted">JobHunt Assistant is a CV-based job discovery dashboard focused on fresher, internship, trainee and junior opportunities in India. It checks job listings from supported hiring platforms, compares job descriptions with skills detected in your CV, and displays a relevance score with matched and missing skills.</p></section>
  <section class="panel"><h3>How it works</h3><p class="muted">1. Upload a DOCX or TXT CV, or use cv.txt in the project folder.<br><br>2. The app detects recognised skills in the CV.<br><br>3. It retrieves listings from the configured job-board APIs and filters for recent, relevant entry-level roles in supported locations.<br><br>4. Review matched skills, missing skills and apply through the employer's listing.</p></section>
  {% endif %}
  <footer>JobHunt Assistant · Job listings and availability are provided by external job platforms.</footer>
</main>
</div>
</body>
</html>
"""

app = Flask(__name__)

@app.route("/", methods=["GET", "POST"])
def home():
    page = request.args.get("page", "home")
    if page not in ("home", "jobs", "resources", "developers", "about"):
        page = "home"

    searched = request.method == "POST" or "search" in request.args
    mine, jobs = [], []
    if searched:
        file = request.files.get("cv")
        if file and file.filename:
            cv = read_cv(file)
        else:
            try:
                with open("cv.txt", encoding="utf-8") as cv_file:
                    cv = cv_file.read()
            except FileNotFoundError:
                cv = ""
        if cv.strip():
            mine, jobs = find_jobs(cv)

    headings = {
        "home": "Dashboard",
        "jobs": "Job Matches",
        "resources": "Career Resources",
        "developers": "Developers",
        "about": "About the Project"
    }
    return render_template_string(
        PAGE, jobs=jobs, searched=searched, mine=mine, big=BIG,
        page=page, headings=headings
    )

if __name__ == "__main__":
    threading.Timer(2, webbrowser.open, ["http://127.0.0.1:5000/"]).start()
    app.run()