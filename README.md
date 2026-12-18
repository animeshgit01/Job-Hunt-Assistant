# Job Hunt Assistant

A web dashboard that finds recent fresher jobs in India and ranks them by how well they match your CV.

I built it because checking many company career pages every day was slow, and most listings asked for too much experience or were outside India.

![Screenshot](screenshot.png)

## Features

- **CV reading:** upload a `.docx` or `.txt` CV, or use `cv.txt`. The app finds the skills in it.
- **Many job sources:** collects jobs from the public job board APIs of Greenhouse, Lever, Ashby, Workable and SmartRecruiters. Adzuna is optional and needs a free key.
- **Fresher filter:** keeps jobs in India from the last 30 days and removes senior titles and roles asking for more than 2 years of experience.
- **Match percentage:** shows how many of the skills a job asks for are in your CV, and which skills are missing.
- **Dashboard pages:** Home (last search summary), Jobs, Companies, How it works and Developers.
- **Career page links:** quick links to TCS, Wipro, Infosys and other companies that use their own portals.
- **Faster searches:** sites are fetched at the same time with a thread pool, with a 10-second timeout per site and a 1-hour cache.

## Tech stack

Python, Flask, Jinja2 templates, HTML, CSS, `requests`, `python-docx`, `pytest`.

## How to run

1. Install Python 3.
2. Create and activate a virtual environment:

```bash
python -m venv .venv
.venv\Scripts\activate
```

3. Install the libraries:

```bash
pip install -r requirements.txt
```

4. Save your CV as plain text in `cv.txt`.
5. Start the app:

```bash
python app.py
```

It opens at `http://127.0.0.1:5000`.

## Project structure

```
jobhunt/
├── app.py            # fetching, filtering and matching logic, plus the routes
├── templates/        # HTML pages (base, home, jobs, companies, help, developers)
├── static/style.css  # styling
├── test_app.py       # tests for the filter
├── requirements.txt
└── cv.txt            # your CV as plain text (not uploaded to GitHub)
```

## How the matching works

1. The app checks which skills from a fixed list appear in your CV.
2. For each job, it finds the skills from the same list in its description.
3. Match % = skills you have, divided by skills the job asks for.

The percentage shows skill overlap only. It does not predict whether you will be shortlisted.

## Limitations

- Only the companies listed in `app.py` are checked.
- Skills are matched from a fixed list, so unlisted skills are ignored.
- Experience is detected from the wording of each job, which can miss some jobs.
- Some company feeds may stop working. The app skips them and prints a message.
- Companies with their own career sites (such as TCS and Wipro) are links only.

## What I learned

- Calling public APIs and handling failures
- Running slow network requests in parallel and caching results
- Structuring a Flask app with templates and static files
- Writing tests for filtering logic

## Author

Animesh Singh, BCA student at Sikkim Manipal Institute of Technology.
[GitHub](https://github.com/animeshgit01) | [LinkedIn](https://www.linkedin.com/in/01animeshsingh)
