# 💼 Job Hunt Assistant

### Your Personal Automated Job Search Assistant

Job Hunt Assistant is a Python-based web application built using Flask and REST APIs that automates the job discovery process.

Instead of manually searching through multiple job portals, the application fetches job listings from **Greenhouse and Lever APIs** and identifies relevant opportunities based on the user's CV.

The goal is to make job hunting easier, faster, and more personalized by bringing relevant job opportunities into one place.

## 🚀 Key Features

- **Personalized Job Matching:** Finds opportunities based on the skills and information extracted from your CV.
- **Flask Web Application:** Displays job search results through a web-based interface.
- **One-Click Startup:** Launch the entire application by double-clicking `morning.bat`.
- **Automatic Browser Launch:** Opens the job search webpage automatically when the application starts.

## 🛠️ Technologies Used

| Technology | Purpose |

| Python | Core programming language |
| Flask | Backend web framework |
| REST APIs | Fetching external job listings |
| HTML | Frontend structure |
| CSS | Frontend styling |
| Batch Script (.bat) | Application startup automation |

## ⚙️ How to Run the Project

### Method 1: One-Click Startup

1. Download or clone the repository.
2. Open the project folder.
3. Double-click `morning.bat`.
4. Wait for the Flask application to start.
5. Your default browser will automatically open the job search webpage.
6. View relevant job opportunities extracted from Greenhouse and Lever.

### Method 2: Manual Startup

Install the required dependencies:

```bash
pip install -r requirements.txt
```

Run the Flask application:

```bash
python app.py
```

Open your browser and navigate to the local Flask application address.

## 🔄 How It Works

1. **CV Processing:** Extracts relevant skills, qualifications, and other information.
2. **Job Extraction:** Fetches available job opportunities from supported platforms.
3. **Job Matching:** Identifies relevant opportunities based on the CV.
4. **Results Display:** Presents the job search results through the Flask web interface.

## 👨‍💻 Developer

**Animesh Singh**

BCA Student | Python Developer | Aspiring Data Scientist

**Project:** Job Hunt Assistant

---

*Built with Python, Flask, REST APIs, and automation to make job hunting smarter and easier.*
