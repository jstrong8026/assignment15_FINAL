# Project Notes </br>
<p>Creating a FastAPI calculator with user login and BREAD routes. Please use Python v 3.14+ for this project.</p>

<a href="https://github.com/jstrong8026/assignment15_FINAL"><strong>GitHub: Assignment 15 - FINAL</strong></a>
</br></br>

<a href="https://hub.docker.com/r/jstrong8026/601_module15_FINAL"><strong>DockerHub: Assignment 15 - FINAL</strong></a>
</br></br>

# Initial setup
<ul>
  <li>git clone https://github.com/jstrong8026/assignment15_FINAL.git </li>
  <li>cd assignment14 </li>
  <li>python3 -m venv venv </li>
  <li>source venv/bin/activate </li>
  <li>pip install -r requirements.txt </li>
  <li>playwright install chromium </li>
</ul>

# How to test locally with Pytest:</br>
<ul>
<li>Ensure docker desktop is running on your local machine</li>
<li>In vscode, enter the command <i>docker compose up -d</i> </li>
<li>Run <i>DATABASE_URL=postgresql://postgres:postgres@localhost:5432/fastapi_test_db pytest</i>
<ul>
 <li>You need to specify a unique database URL for Pytest as it will delete the database when it's done.</li>
</ul>
</li>
</ul>

# How to test locally using the Web Interface:</br>
<ul>
<li>Ensure docker desktop is running on your local machine</li>
<li>In vscode, run the command <i>docker compose up</i></li>
<li>Open a browser and navigate to <a href="http://localhost:8000/">http://localhost:8000/</a></li>
<li>Click the Register button if you have not created a username</li>
<li>After successfully creating a new account, log in with the credentials you created
  <ul><li>On successful login, the JWT access token is stored in the browser's localStorage and sent as a Bearer token for every calculation request.</li></ul></li>
<li>Utilize the UI to add, subtract, multiply and divide. You can see your calculation history in the 'Calculation History' field.</li>
</ul>


## Using the Calculator (BREAD)

| Operation | Where | How |
|-----------|-------|-----|
| **Browse** | Dashboard | All of your calculations appear in the **Calculation History** table. You only see your own. |
| **Add** | Dashboard | Choose an operation, enter comma-separated numbers (e.g. `10, 5, 2`), click **Calculate**. |
| **Read** | View page | Click **View** on any row to see its type, inputs, result, and created/updated times. |
| **Edit** | Edit page | Click **Edit** (from the dashboard or View page), change the numbers, click **Save Changes**. The result is recalculated and saved. The operation type can't be changed. |
| **Delete** | Dashboard or View page | Click **Delete** and confirm. |

### Input validation
Inputs are checked in the browser before anything is sent, and checked again by the API:
- At least two numbers are required
- All inputs must be valid numbers (e.g. `5, abc` is rejected)
- Division by zero is rejected
- Only addition, subtraction, multiplication and division are allowed

If you are not logged in, or your session expires, you are sent back to the login page.

# Testing with Playwright </br>
<ul>
  <li>Install the browser for Playwright to use: <i>playwright install chromium</i></li>
  <li>Start Docker database:  <i>docker compose up -d</i></li>
  <li>Run Pytest but only target the UI tests:  <i>DATABASE_URL=postgresql://postgres:postgres@localhost:5432/fastapi_test_db pytest tests/e2e/test_ui_auth.py -v</i>
<ul>
   <li>Tests registering with valid data</li>
   <li>Tests registering with a password which is too short</li>
   <li>Tests login with valid credentials</li>
   <li>Tests login with invalid password</li>
</ul></li>

</ul>


## API Endpoints

| Method | Path | Description | Login required? |
|--------|------|-------------|-----------------|
| GET | `/health` | Health check, returns `{"status": "ok"}` | No |
| POST | `/auth/register` | Register a new user | No |
| POST | `/auth/login` | Log in with JSON, returns access + refresh tokens | No |
| POST | `/auth/token` | Log in with form data (used by the Swagger **Authorize** button) | No |
| GET | `/calculations` | **Browse**: list all of your calculations | Yes |
| GET | `/calculations/{id}` | **Read**: get one calculation by id | Yes |
| PUT | `/calculations/{id}` | **Edit**: update a calculation's inputs | Yes |
| POST | `/calculations` | **Add**: create a new calculation | Yes |
| DELETE | `/calculations/{id}` | **Delete**: remove a calculation | Yes |
| GET | `/` | Home page | No |
| GET | `/register` | Registration page (HTML form) | No |
| GET | `/login` | Login page (HTML form) | No |
| GET | `/dashboard` | Calculator dashboard | Yes (uses the token stored at login) |
| GET | `/dashboard/view/{id}` | View one calculation's details (Read page) | Yes |
| GET | `/dashboard/edit/{id}` | Edit form for one calculation (Edit page) | Yes |

<p>Above, /register and /login are the actual web pages, the forms on them send data to the API routes /auth/register and auth/login</p>


# Reflection </br>
<p>Separate reflection document submitted, but key takeaway:</br>
<ul>
  <li>This was my first experience with creating user logins and doing everything through API. I don't feel like I have mastered the technique, but I am much more familiar with it after this assignment.</li>
  <li>It was very useful to dive into the different responses (200, 400, 404, etc.). I was familiar with some through my work, but this assignment gave me a chance to really deep-dive into when they come up and how to better troubleshoot them.</li>
  <li>In assignment 14 I found a divide-by-zero bug that was crashing the application. It was good experience hunting it down and fixing it.
</ul>   
</p>



# 🔥 Useful Commands Cheat Sheet

| Action                         | Command                                          |
| ------------------------------- | ------------------------------------------------ |
| Install Homebrew (Mac)          | `/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"` |
| Install Git                     | `brew install git` or Git for Windows installer |
| Configure Git Global Username  | `git config --global user.name "Your Name"`      |
| Configure Git Global Email     | `git config --global user.email "you@example.com"` |
| Clone Repository                | `git clone <repo-url>`                          |
| Create Virtual Environment     | `python3 -m venv venv`                           |
| Activate Virtual Environment   | `source venv/bin/activate` / `venv\Scripts\activate.bat` |
| Install Python Packages        | `pip install -r requirements.txt`               |
| Build Docker Image              | `docker build -t <image-name> .`                |
| Run Docker Container            | `docker run -it --rm <image-name>`               |
| Push Code to GitHub             | `git add . && git commit -m "message" && git push` |

---

# 📋 Notes

- Install **Homebrew** first on Mac.
- Install and configure **Git** and **SSH** before cloning.
- Use **Python 3.10+** and **virtual environments** for Python projects.
- **Docker** is optional depending on the project.

---

# 📎 Quick Links

- [Homebrew](https://brew.sh/)
- [Git Downloads](https://git-scm.com/downloads)
- [Python Downloads](https://www.python.org/downloads/)
- [Docker Desktop](https://www.docker.com/products/docker-desktop/)
- [GitHub SSH Setup Guide](https://docs.github.com/en/authentication/connecting-to-github-with-ssh)
