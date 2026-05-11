# Finance Credit Follow-Up Email Agent

This is an AI-powered system that helps finance teams automatically send follow-up emails for overdue invoices. It checks how late the payment is and writes the email with the correct tone (from a friendly reminder to a strict final notice).

## Features
- **Auto-Escalation:** Changes the email tone automatically based on how many days the invoice is overdue.
- **AI Agent:** Uses LangGraph and Gemini 2.5 to write natural and professional emails.
- **Safe Mode:** Comes with a "Dry-Run" mode by default, so it will not send real emails by mistake.
- **Security:** Hides sensitive data (like phone numbers and emails) before sending it to the AI.
- **Dashboard:** A simple Streamlit dashboard to view analytics and check generated emails.

## Tech Stack
- **Python** 
- **LangGraph & LangChain**
- **Google Gemini 2.5 Flash**
- **Streamlit** (for the UI)
- **SQLite** (for the database)

## How to Run Locally

1. Clone the project and open the folder.
2. Create a virtual environment and activate it:
   ```bash
   python -m venv venv
   venv\Scripts\activate
   ```
3. Install the required packages:
   ```bash
   pip install -r requirements.txt
   ```
4. Create a `.env` file in the main folder and add your Google Gemini API key:
   ```
   GOOGLE_API_KEY=your_api_key_here
   ```
5. Run the Streamlit dashboard:
   ```bash
   streamlit run app.py
   ```
   This will open the dashboard in your web browser.
