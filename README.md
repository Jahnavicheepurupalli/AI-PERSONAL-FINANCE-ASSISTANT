# 💎 WealthFlow — AI Personal Finance Assistant

<div align="center">

<img src="screenshots/Landing%20Page.png" width="100%">

### ✨ Track. Understand. Grow.

**WealthFlow** is an AI-powered personal finance assistant designed to help users manage their money smarter.

Track your income and expenses, understand your spending habits, manage savings goals and recurring payments, explore financial analytics, and get intelligent financial guidance with AI.

<br>

![Python](https://img.shields.io/badge/Python-3.10+-3776AB?style=for-the-badge&logo=python&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-Backend-000000?style=for-the-badge&logo=flask&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-Database-003B57?style=for-the-badge&logo=sqlite&logoColor=white)
![Groq](https://img.shields.io/badge/Groq-AI-FF6B35?style=for-the-badge)
![Status](https://img.shields.io/badge/Project-Completed-22C55E?style=for-the-badge)

</div>

---

## 🌊 Why "WealthFlow"?

**WealthFlow** represents the way money moves through our lives.

💰 **Wealth** → Building better financial habits and improving financial awareness.

🌊 **Flow** → Understanding the continuous flow of income, expenses, savings, and payments.

🤖 **AI** → Turning financial data into useful and personalized insights.

The idea behind WealthFlow is simple:

> **Don't just track your money. Understand it.**

Instead of being only an expense tracker, WealthFlow brings financial tracking, analytics, savings planning, recurring payments, and AI assistance together in one platform.

---

# 🚀 What Can WealthFlow Do?

| Feature | Description |
|---|---|
| 🔐 Authentication | Secure user registration and login |
| 🌐 Google Login | Sign in quickly using a Google account |
| 📊 Dashboard | Get an overview of your financial activity |
| 💸 Transactions | Add, edit, delete, and track transactions |
| 📜 History | View previous financial transactions |
| 📈 AI Analytics | Understand spending patterns and financial trends |
| 🤖 AI Assistant | Get AI-powered financial guidance |
| 🎯 Savings Goals | Create and monitor savings targets |
| 🔄 Regular Payments | Track recurring bills and payments |
| 📑 Reports | Generate useful financial reports |
| ⚙️ Settings | Manage account and application preferences |

---

# 🖥️ Application Showcase

## 🏠 Landing Page

<img src="screenshots/Landing%20Page.png" width="100%">

The landing page introduces WealthFlow and its goal of making personal finance easier, smarter, and more understandable.

---

## 🔐 Login & Google Authentication

<img src="screenshots/Login%20page.png" width="100%">

WealthFlow provides a simple authentication experience with support for **Google Sign-In**, allowing users to access their financial dashboard quickly.

---

## 📊 Personal Finance Dashboard

<img src="screenshots/DashBoard%20Page.png" width="100%">

The dashboard provides a centralized view of the user's financial activity, helping them quickly understand their income, expenses, savings, and overall financial position.

---

## 📈 AI Analytics

<img src="screenshots/AI%20Analytics%20Page.png" width="100%">

The analytics section transforms transaction data into meaningful financial insights.

Users can explore spending patterns and understand where their money is going.

---

## 🤖 AI Financial Assistant

<img src="screenshots/AI%20Assistant%20Page.png" width="100%">

The AI Assistant acts as a personal financial companion.

It can help users understand their spending, improve saving habits, and receive personalized financial suggestions.

### 🧠 Powered by Groq AI

WealthFlow uses **Groq-powered AI integration** to provide fast responses and intelligent financial assistance.

---

## 📜 Transaction History

<img src="screenshots/History%20page.png" width="100%">

The history page provides a clear view of previous transactions, making it easier to review financial activity.

---

## 🔄 Regular Payments

<img src="screenshots/Regular%20Payments%20Page.png" width="100%">

Track recurring financial commitments such as subscriptions, bills, and regular payments.

This helps users stay aware of upcoming financial obligations.

---

## 🎯 Savings Goals

<img src="screenshots/Saving%20Goals%20Page.png" width="100%">

Create personal savings targets and monitor progress toward financial goals.

Whether it's an emergency fund, a new device, travel, or another personal goal, WealthFlow helps users stay focused.

---

# 🧠 How WealthFlow Works

```text
                    👤 USER
                       │
                       ▼
              ┌─────────────────┐
              │  Web Interface  │
              │ HTML / CSS / JS │
              └────────┬────────┘
                       │
                       ▼
              ┌─────────────────┐
              │  Flask Backend  │
              └────────┬────────┘
                       │
          ┌────────────┼────────────┐
          │            │            │
          ▼            ▼            ▼
     Transactions   Analytics    Authentication
          │            │            │
          └────────────┼────────────┘
                       │
                       ▼
                ┌─────────────┐
                │   SQLite    │
                │  Database   │
                └──────┬──────┘
                       │
                       ▼
                ┌─────────────┐
                │   Groq AI   │
                │ AI Assistant│
                └─────────────┘
```

---

# 🛠️ Technology Stack

### 🎨 Frontend

- HTML5
- CSS3
- JavaScript
- Responsive UI

### ⚙️ Backend

- Python
- Flask
- Flask Blueprints

### 🗄️ Database

- SQLite

### 🤖 Artificial Intelligence

- Groq API
- AI-powered financial assistance
- AI-based financial insights

### 🔐 Authentication

- User Authentication
- Google Login

### 🧪 Testing

- Pytest

### 🐳 Deployment & Development

- Docker
- Docker Compose
- GitHub Actions

---

# 📂 Project Structure

```text
AI-PERSONAL-FINANCE-ASSISTANT/
│
├── .github/
│   └── workflows/
│       └── ci.yml
│
├── blueprints/
│   ├── ai.py
│   ├── analytics.py
│   ├── auth.py
│   ├── dashboard.py
│   ├── recurring.py
│   ├── settings.py
│   └── transactions.py
│
├── screenshots/
│   ├── AI Analytics Page.png
│   ├── AI Assistant Page.png
│   ├── DashBoard Page.png
│   ├── History page.png
│   ├── Landing Page.png
│   ├── Login page.png
│   ├── Regular Payments Page.png
│   └── Saving Goals Page.png
│
├── static/
│   ├── favicon.svg
│   └── style.css
│
├── templates/
│   ├── dashboard.html
│   ├── analytics.html
│   ├── ai_assistant.html
│   ├── history.html
│   ├── login.html
│   ├── savings_goals.html
│   └── ...
│
├── app.py
├── blueprint_factory.py
├── config.py
├── database.py
├── manage.py
├── models.py
├── translations.py
├── requirements.txt
├── Dockerfile
├── docker-compose.yml
└── README.md
```

---

# ⚙️ Getting Started

## 1️⃣ Clone the Repository

```bash
git clone https://github.com/Jahnavicheepurupalli/AI-PERSONAL-FINANCE-ASSISTANT.git
```

## 2️⃣ Move Into the Project

```bash
cd AI-PERSONAL-FINANCE-ASSISTANT
```

## 3️⃣ Create a Virtual Environment

```bash
python -m venv venv
```

## 4️⃣ Activate the Virtual Environment

### Windows

```bash
venv\Scripts\activate
```

### macOS / Linux

```bash
source venv/bin/activate
```

## 5️⃣ Install Dependencies

```bash
pip install -r requirements.txt
```

---

# 🔑 Environment Variables

Create a `.env` file in the project root.

```env
GROQ_API_KEY=your_groq_api_key
```

If Google authentication is configured, add your Google OAuth credentials as environment variables according to the application's configuration.

⚠️ **Never commit your `.env` file or API keys to GitHub.**

---

# ▶️ Run the Application

```bash
python app.py
```

Then open the local application in your browser.

---

# 🔐 Security

WealthFlow keeps sensitive configuration outside the source code through environment variables.

Important secrets such as:

- Groq API keys
- Google OAuth credentials
- Secret keys
- Database credentials

should never be committed to GitHub.

---

# 🧪 Testing

Run the test suite using:

```bash
pytest
```

---

# 🐳 Docker

Build and run the application using Docker:

```bash
docker compose up --build
```

---

# 🔮 Future Enhancements

WealthFlow can be extended with:

- 📱 Mobile Application
- 🔮 Expense Prediction
- 📊 Advanced Financial Forecasting
- 💹 Investment Tracking
- 🎙️ Voice-Based Financial Assistant
- 🔔 Smart Financial Notifications
- 🌍 Multi-Currency Support
- 🌐 Multi-Language Support
- 🧠 More Personalized AI Recommendations

---

# 💡 Project Vision

Managing money should not feel complicated.

WealthFlow aims to make personal finance:

**Simple → Intelligent → Actionable**

Instead of looking at numbers and wondering what they mean, users can use WealthFlow to understand their financial behavior and make better decisions.

---

# 👩‍💻 Developer

## Cheepurupalli Jahnavi

**B.Tech Final Year Student | AI & Full Stack Development Enthusiast**

Interested in:

- 🤖 Artificial Intelligence
- 🌐 Full Stack Development
- 💻 Software Development
- 📊 Data & Analytics
- 🚀 Building real-world applications

### 🔗 Connect

**GitHub:**  
https://github.com/Jahnavicheepurupalli

**LinkedIn:**  
https://www.linkedin.com/in/cheepurupalli-jahnavi-0b73a92b0/

---

# ⭐ Support

If you like **WealthFlow**, consider giving the repository a ⭐ on GitHub.

It helps support the project and motivates further development.

---

<div align="center">

## 💎 WealthFlow

### **Your Money. Your Goals. Your Flow.**

**Built with ❤️, Python, Flask & AI**

⭐ Star the repository if you found it useful!

</div>
