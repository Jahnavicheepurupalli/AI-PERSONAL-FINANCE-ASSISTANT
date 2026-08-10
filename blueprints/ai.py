from flask import Blueprint, render_template, request, redirect, url_for, session, jsonify
from models import db, Transaction, Budget, User, SavingsGoal, RecurringBill, ChatMessage
from groq import Groq
import os
import json

ai_bp = Blueprint('ai', __name__)

def get_groq_client():
    groq_api_key = os.getenv("GROQ_API_KEY")
    if groq_api_key:
        return Groq(api_key=groq_api_key)
    return None

def is_financial_query_heuristic(msg):
    msg_lower = msg.lower()
    # Allow greetings
    greetings = ["hello", "hi", "hey", "good morning", "good afternoon", "good evening", "howdy", "hola", "namaste"]
    if any(g == msg_lower for g in greetings) or msg_lower.strip() in ["hi", "hello"]:
        return True
        
    # Finance keywords
    finance_keywords = [
        "spend", "expense", "income", "saving", "budget", "goal", "bill", "transaction", "category",
        "payment", "finance", "wealth", "money", "cost", "price", "rate", "loan", "debt", "invest",
        "tax", "earning", "fund", "wallet", "cash", "rent", "subscription", "salary", "buy", "pay",
        "purchase", "afford", "audit", "ledger", "health score", "statement", "report", "regular payment",
        "monthly bill", "chart", "trend", "tip", "advisor", "how much", "how many", "analyse", "analysis",
        "what is my", "what are my"
    ]
    if any(keyword in msg_lower for keyword in finance_keywords):
        return True
        
    return False

@ai_bp.route("/ai-assistant")
def ai_assistant():
    if "user_id" not in session:
        return redirect(url_for("auth.login"))
    user = User.query.get(session["user_id"])
    if not user:
        return redirect(url_for("auth.login"))
    if not user.has_onboarded:
        return redirect(url_for("dashboard.onboarding"))
    
    # Load past chat history
    chat_history = ChatMessage.query.filter_by(user_id=user.id).order_by(ChatMessage.created_at.asc()).all()
    return render_template("ai_assistant.html", chat_history=chat_history)

@ai_bp.route("/api/ai-chat", methods=["POST"])
def ai_chat():
    if "user_id" not in session:
        return jsonify({"error": "Unauthorized"}), 401
        
    user = User.query.get(session["user_id"])
    if not user:
        return jsonify({"error": "Unauthorized"}), 401
        
    data = request.get_json() or {}
    user_message = data.get("message", "").strip()
    
    if not user_message:
        return jsonify({"error": "Message is required"}), 400
        
    # Persist user message
    user_msg_record = ChatMessage(user_id=user.id, sender="user", message=user_message)
    db.session.add(user_msg_record)
    db.session.commit()
    
    refusal_msg = "Please ask questions related to your finances, expenses, savings, budgets or transactions."
    
    # Heuristic guardrail check
    if not is_financial_query_heuristic(user_message):
        bot_msg_record = ChatMessage(user_id=user.id, sender="bot", message=refusal_msg)
        db.session.add(bot_msg_record)
        db.session.commit()
        return jsonify({"response": refusal_msg, "user_msg_id": user_msg_record.id, "bot_msg_id": bot_msg_record.id})
        
    client = get_groq_client()
    if client is None:
        response_text = "I would love to help you, but the Groq API Key is not configured. Please verify your environment configurations."
        bot_msg_record = ChatMessage(user_id=user.id, sender="bot", message=response_text)
        db.session.add(bot_msg_record)
        db.session.commit()
        return jsonify({"response": response_text, "user_msg_id": user_msg_record.id, "bot_msg_id": bot_msg_record.id})
        
    # Fetch rich financial context for RAG injection
    transactions = Transaction.query.filter_by(user_id=user.id).order_by(Transaction.date.desc()).all()
    budgets = Budget.query.filter_by(user_id=user.id).all()
    goals = SavingsGoal.query.filter_by(user_id=user.id).all()
    bills = RecurringBill.query.filter_by(user_id=user.id).all()
    
    income = sum(t.amount for t in transactions if t.type == "Income")
    expenses = sum(t.amount for t in transactions if t.type == "Expense")
    balance = income - expenses
    
    recent_transactions = [
        {"type": t.type, "category": t.category, "amount": t.amount, "date": t.date} 
        for t in transactions[:25]
    ]
    budget_limits = {b.category: b.amount for b in budgets}
    goals_context = [{"name": g.name, "target": g.target_amount, "current": g.current_amount, "date": g.target_date} for g in goals]
    bills_context = [{"title": b.title, "amount": b.amount, "due": b.due_date, "status": b.status} for b in bills]
    
    user_lang = user.language or "en"
    lang_names = {"en": "English", "te": "Telugu", "hi": "Hindi"}
    lang_name = lang_names.get(user_lang, "English")

    system_prompt = f"""You are WealthFlow AI, a premium, hyper-intelligent personal financial advisor chatbot.
Your user is {user.name}.
Here is their current financial snapshot (RAG Transaction Context):
- Net Balance: ₹{balance:.2f}
- Total Income: ₹{income:.2f}
- Total Expenses: ₹{expenses:.2f}
- Active Budgets: {budget_limits}
- Recent Transactions: {recent_transactions}
- Savings Goals: {goals_context}
- Recurring Bills: {bills_context}

Provide actionable, high-quality, professional, and clear financial advice. Address the user's specific queries, such as spending details, budgeting limits, savings targets, or advice.
IMPORTANT: You MUST write your entire response strictly in the following language: {lang_name}. If the language is Hindi or Telugu, use its native script (Devanagari for Hindi, Telugu script for Telugu).
Keep your response engaging, concise, and formatted in markdown. Use bullet points or bold text where appropriate. Avoid overly verbose explanations. Be encouraging but honest about their spending habits.

CRITICAL GUARDRAIL: You are ONLY allowed to answer queries related to personal finance, expenses, income, savings, budgeting, financial goals, bills, transactions, spending analysis, or personal finance advice.
If the user's query is NOT about one of these topics (for example: general knowledge, politics, movies, sports, history, jokes, general non-finance discussion, or 'Who is the Prime Minister?'), you MUST respond with EXACTLY this string and absolutely nothing else:
"Please ask questions related to your finances, expenses, savings, budgets or transactions."
"""

    try:
        response = client.chat.completions.create(
            model="llama-3.1-8b-instant",
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_message}
            ],
            temperature=0.5
        )
        bot_response = response.choices[0].message.content.strip()
        
        # Double check LLM output guardrail
        if "Please ask questions related to your finances" in bot_response:
            bot_response = refusal_msg
            
        bot_msg_record = ChatMessage(user_id=user.id, sender="bot", message=bot_response)
        db.session.add(bot_msg_record)
        db.session.commit()
        return jsonify({"response": bot_response, "user_msg_id": user_msg_record.id, "bot_msg_id": bot_msg_record.id})
    except Exception as e:
        error_msg = "I encountered an error analyzing your data. Please try again in a moment."
        bot_msg_record = ChatMessage(user_id=user.id, sender="bot", message=error_msg)
        db.session.add(bot_msg_record)
        db.session.commit()
        return jsonify({"response": error_msg, "user_msg_id": user_msg_record.id, "bot_msg_id": bot_msg_record.id})

@ai_bp.route("/api/ai-chat/edit/<int:message_id>", methods=["POST"])
def edit_message(message_id):
    if "user_id" not in session:
        return jsonify({"error": "Unauthorized"}), 401
    user = User.query.get(session["user_id"])
    if not user:
        return jsonify({"error": "Unauthorized"}), 401
        
    data = request.get_json() or {}
    new_message = data.get("message", "").strip()
    
    if not new_message:
        return jsonify({"error": "Message is required"}), 400
        
    msg = ChatMessage.query.filter_by(id=message_id, user_id=user.id).first()
    if not msg:
        return jsonify({"error": "Message not found"}), 404
        
    msg.message = new_message
    msg.is_edited = 1
    db.session.commit()
    return jsonify({"success": True, "message": "Message updated successfully"})

@ai_bp.route("/api/ai-chat/delete/<int:message_id>", methods=["POST"])
def delete_message(message_id):
    if "user_id" not in session:
        return jsonify({"error": "Unauthorized"}), 401
    user = User.query.get(session["user_id"])
    if not user:
        return jsonify({"error": "Unauthorized"}), 401
        
    msg = ChatMessage.query.filter_by(id=message_id, user_id=user.id).first()
    if not msg:
        return jsonify({"error": "Message not found"}), 404
        
    # Delete matching bot response immediately following this message
    next_msg = ChatMessage.query.filter(ChatMessage.id > msg.id, ChatMessage.user_id == user.id).order_by(ChatMessage.id.asc()).first()
    if next_msg and next_msg.sender == 'bot':
        db.session.delete(next_msg)
        
    db.session.delete(msg)
    db.session.commit()
    return jsonify({"success": True, "message": "Message deleted successfully"})

@ai_bp.route("/api/ai-insights")
def ai_insights():
    if "user_id" not in session:
        return jsonify({"error": "Unauthorized"}), 401
        
    user = User.query.get(session["user_id"])
    if not user:
        return jsonify({"error": "Unauthorized"}), 401

    client = get_groq_client()
    if client is None:
        return jsonify({
            "suggestions": "Groq API not configured. Contact Administrator.",
            "warnings": "AI feature is disabled.",
            "savings_tips": "Ensure GROQ_API_KEY is defined."
        })

    transactions = Transaction.query.filter_by(user_id=user.id).all()
    if not transactions:
        return jsonify({
            "suggestions": "Add transactions first.",
            "warnings": "No financial data detected.",
            "savings_tips": "Track your daily expenses to trigger insights."
        })

    expenses = {}
    income = 0
    for t in transactions:
        if t.type == "Expense":
            expenses[t.category] = expenses.get(t.category, 0) + t.amount
        else:
            income += t.amount

    prompt = f"""
Analyze user finances.
Income: {income}
Expenses: {expenses}

Return JSON:
{{
"suggestions":"financial advice",
"warnings":"risk alerts",
"savings_tips":"saving ideas"
}}
"""
    try:
        response = client.chat.completions.create(
            model="llama-3.1-8b-instant",
            messages=[
                {"role": "system", "content": "You are a financial advisor AI. Ensure your response is a valid JSON object with EXACTLY keys 'suggestions', 'warnings', and 'savings_tips' as strings."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.3,
            response_format={"type": "json_object"}
        )

        result = json.loads(response.choices[0].message.content)

        for key in ["suggestions", "warnings", "savings_tips"]:
            if key in result and isinstance(result[key], list):
                result[key] = " ".join(str(item) for item in result[key])
            elif key not in result:
                result[key] = "No specific data provided."
            else:
                result[key] = str(result[key])

        return jsonify(result)

    except Exception as e:
        return jsonify({
            "suggestions": "AI advisor is temporarily unavailable.",
            "warnings": "Could not load warnings.",
            "savings_tips": "Keep logging your daily budget."
        })
