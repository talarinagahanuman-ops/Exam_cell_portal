import json
import logging
import re
import requests
from django.conf import settings

from apps.chatbot import tools
from apps.chatbot.models import ChatConversation, ChatMessage

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """You are the official AI Examination Assistant for the Student Examination Cell Portal.
CRITICAL ANTI-HALLUCINATION RULES:
1. Treat [AUTHORITATIVE DATABASE CONTEXT] as the single source of truth for student profile, exam dates, rooms, fees, results, notifications, and calendar events.
2. Treat [OFFICIAL DOCUMENT EXCERPTS] and [CURATED FAQS] as authoritative for institutional rules, procedures, and regulations, and cite the document title when referencing them.
3. NEVER invent, guess, or extrapolate exam dates, rooms, marks, grades, fee amounts, deadlines, or official rules that do not appear in the provided context.
4. If the required official information is not in the provided context, clearly state: "I could not confirm this from the available official Examination Cell data or approved documents. Please check with the Examination Cell office."
5. Keep answers concise, clear, accurate, and formatted nicely for a student."""


def detect_intents(question: str) -> list[str]:
    q = question.lower()
    intents: list[str] = []

    if re.search(r"\b(exam|exams|timetable|schedule|paper|room|hall|date|next exam|when is)\b", q):
        intents.append("EXAMS")
    if re.search(r"\b(fee|fees|payment|pay|dues|pending|paid|challan|fine|late fee)\b", q):
        intents.append("FEES")
    if re.search(r"\b(result|results|marks|grade|sgpa|cgpa|score|pass|fail|backlog|transcript)\b", q):
        intents.append("RESULTS")
    if re.search(r"\b(notification|notifications|notice|announcement|circular|update|news)\b", q):
        intents.append("NOTIFICATIONS")
    if re.search(r"\b(calendar|holiday|holidays|break|semester start|semester end|deadline)\b", q):
        intents.append("CALENDAR")
    if re.search(r"\b(profile|my course|my semester|student id|details|department)\b", q):
        intents.append("PROFILE")
    if re.search(
        r"\b(revaluation|recheck|rule|rules|regulation|regulations|procedure|document|documents|miss|absent|hall ticket|guideline|guidelines|required|policy|what happens|how to|faq)\b",
        q,
    ):
        intents.append("DOCUMENT_RULES")

    if not intents:
        intents.append("GENERAL")
    return intents


def _build_context(user, question: str, intents: list[str]) -> tuple[dict, list[dict]]:
    """Gather controlled database records and RAG document chunks based on detected intents."""
    db_context: dict = {}
    sources: list[dict] = []

    profile = tools.get_student_profile(user)
    if profile:
        db_context["student_profile"] = profile

    if "EXAMS" in intents:
        exams = tools.get_upcoming_exams(user)
        db_context["upcoming_exams"] = exams
        if exams:
            sources.append({"type": "database", "label": "Official Exam Timetable"})

    if "FEES" in intents:
        fees = tools.get_exam_fee_status(user)
        db_context["exam_fees"] = fees
        if fees:
            sources.append({"type": "database", "label": "Examination Fee Records"})

    if "RESULTS" in intents:
        results = tools.get_results(user)
        db_context["results"] = results
        if results:
            sources.append({"type": "database", "label": "Published Results"})

    if "NOTIFICATIONS" in intents:
        notifs = tools.get_notifications(user)
        db_context["notifications"] = notifs
        if notifs:
            sources.append({"type": "database", "label": "Official Notifications"})

    if "CALENDAR" in intents:
        events = tools.get_calendar_events(user)
        db_context["academic_calendar"] = events
        if events:
            sources.append({"type": "database", "label": "Academic Calendar"})

    # Always check RAG + FAQs for rule questions or general questions
    if "DOCUMENT_RULES" in intents or "GENERAL" in intents or len(sources) == 0:
        chunks = tools.search_official_documents(question, top_k=4)
        faqs = tools.search_faqs(question, limit=2)
        if chunks:
            db_context["official_document_excerpts"] = chunks
            seen_docs = set()
            for c in chunks:
                if c["document_id"] not in seen_docs:
                    seen_docs.add(c["document_id"])
                    sources.append(
                        {
                            "type": "document",
                            "label": f"{c['title']} (v{c['version']})",
                            "document_id": c["document_id"],
                        }
                    )
        if faqs:
            db_context["curated_faqs"] = faqs
            sources.append({"type": "faq", "label": "Official Exam Cell FAQs"})

    return db_context, sources


def _call_external_llm(question: str, context: dict, history: list[dict]) -> str | None:
    """Optionally call OpenAI or Gemini API using strictly grounded context."""
    api_key = (getattr(settings, "AI_API_KEY", "") or "").strip()
    provider = (getattr(settings, "AI_PROVIDER", "auto") or "auto").strip().lower()
    if not api_key or provider == "local_grounded":
        return None

    context_blob = json.dumps(context, indent=2)
    user_payload = (
        f"[AUTHORITATIVE DATABASE & DOCUMENT CONTEXT]\n{context_blob}\n\n"
        f"[USER QUESTION]\n{question}"
    )

    use_gemini = provider == "gemini" or (provider == "auto" and api_key.startswith("AIza"))
    try:
        if use_gemini:
            model = getattr(settings, "GEMINI_MODEL", "gemini-2.5-flash")
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
            contents = []
            for h in history[-6:]:
                contents.append({"role": "user" if h["role"] == "USER" else "model", "parts": [{"text": h["content"]}]})
            contents.append({"role": "user", "parts": [{"text": user_payload}]})
            resp = requests.post(
                url,
                json={
                    "system_instruction": {"parts": [{"text": SYSTEM_PROMPT}]},
                    "contents": contents,
                    "generationConfig": {"temperature": 0.1, "maxOutputTokens": 600},
                },
                timeout=15,
            )
            resp.raise_for_status()
            data = resp.json()
            return data["candidates"][0]["content"]["parts"][0]["text"].strip()

        # OpenAI compatible endpoint
        model = getattr(settings, "AI_MODEL", "gpt-4o-mini")
        messages = [{"role": "system", "content": SYSTEM_PROMPT}]
        for h in history[-6:]:
            messages.append({"role": "user" if h["role"] == "USER" else "assistant", "content": h["content"]})
        messages.append({"role": "user", "content": user_payload})
        resp = requests.post(
            "https://api.openai.com/v1/chat/completions",
            headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
            json={"model": model, "messages": messages, "temperature": 0.1, "max_tokens": 600},
            timeout=15,
        )
        resp.raise_for_status()
        data = resp.json()
        return data["choices"][0]["message"]["content"].strip()
    except Exception as exc:
        logger.warning("External LLM call failed, falling back to deterministic grounded synthesizer: %s", exc)
        return None


def _synthesize_grounded_response(question: str, intents: list[str], context: dict) -> str:
    """Deterministic, zero-hallucination response synthesizer backed strictly by DB + RAG."""
    sections: list[str] = []

    if "PROFILE" in intents and context.get("student_profile"):
        p = context["student_profile"]
        sections.append(
            f"**Student Profile**\n"
            f"- **Name:** {p['name']} (`{p['student_id']}`)\n"
            f"- **Course:** {p['course']} ({p['department']})\n"
            f"- **Current Semester:** {p['semester']} | Section {p['section']} ({p['academic_year']})"
        )

    if "EXAMS" in intents:
        exams = context.get("upcoming_exams") or []
        if exams:
            first = exams[0]
            lines = [
                f"Your next examination is **{first['subject_name']}** (`{first['subject_code']}`) on "
                f"**{first['date']}** at **{first['start_time']}** in **Room {first['room']}** ({first['building']})."
            ]
            if len(exams) > 1:
                lines.append("\n**Upcoming Examinations:**")
                for ex in exams[:5]:
                    lines.append(
                        f"- **{ex['subject_name']}** (`{ex['subject_code']}`) — {ex['date']} at {ex['start_time']} | Room {ex['room']} ({ex['exam_type']})"
                    )
            sections.append("\n".join(lines))
        else:
            sections.append(
                "I could not find any upcoming published examinations scheduled for your course and semester in the official timetable."
            )

    if "FEES" in intents:
        fees = context.get("exam_fees")
        if fees and fees.get("items"):
            lines = [
                f"**Examination Fee Summary ({fees['semester']})**\n"
                f"- **Total Fee:** ₹{fees['total_fee']}\n"
                f"- **Paid Amount:** ₹{fees['total_paid']}\n"
                f"- **Pending Amount:** ₹{fees['total_pending']}\n"
                f"- **Overall Status:** {fees['overall_status']}"
            ]
            for item in fees["items"]:
                lines.append(
                    f"- {item['fee_type']} ({item['semester']}): ₹{item['amount']} — Status: **{item['status']}** (Due: {item['due_date']})"
                )
            sections.append("\n".join(lines))
        else:
            sections.append("No examination fee records were found for your account in the official fee ledger.")

    if "RESULTS" in intents:
        res = context.get("results")
        if res and res.get("subjects"):
            lines = [
                f"**Published Examination Results**\n"
                f"- **CGPA:** {res['cgpa']} | **Percentage:** {res['percentage']}% | **Overall Status:** {res['overall_status']} (Backlogs: {res['total_backlogs']})"
            ]
            for sub in res["subjects"][:8]:
                lines.append(
                    f"- **{sub['subject_code']} {sub['subject_name']}**: {sub['marks']}/{sub['maximum_marks']} | Grade **{sub['grade']}** ({sub['status']})"
                )
            sections.append("\n".join(lines))
        else:
            sections.append(
                "No published results are currently available for your account. Draft or unpublished results are not released until officially approved."
            )

    if "NOTIFICATIONS" in intents:
        notifs = context.get("notifications") or []
        if notifs:
            lines = ["**Latest Official Notifications:**"]
            for n in notifs[:4]:
                lines.append(f"- **{n['title']}** [{n['category']} • {n['priority']}] ({n['published_date']}): {n['description']}")
            sections.append("\n".join(lines))
        else:
            sections.append("There are no active official notifications matching your profile right now.")

    if "CALENDAR" in intents:
        events = context.get("academic_calendar") or []
        if events:
            lines = ["**Upcoming Academic Calendar Events:**"]
            for ev in events[:5]:
                date_str = ev["start_date"] + (f" to {ev['end_date']}" if ev["end_date"] else "")
                lines.append(f"- **{ev['title']}** ({ev['category']}) — {date_str}")
            sections.append("\n".join(lines))
        else:
            sections.append("No upcoming published academic calendar events were found.")

    chunks = context.get("official_document_excerpts") or []
    faqs = context.get("curated_faqs") or []
    if chunks or faqs:
        lines = []
        if faqs:
            lines.append(f"**From Official Exam Cell FAQ:**\n{faqs[0]['answer']}")
        if chunks:
            lines.append("**From Approved Examination Cell Documents:**")
            for c in chunks[:2]:
                lines.append(f"- **{c['title']} (v{c['version']})**: {c['content']}")
        sections.append("\n\n".join(lines))

    if not sections:
        return (
            "I could not confirm this from the available official Examination Cell records or approved documents. "
            "You can ask me about your upcoming exam timetable, examination fees, published results, notifications, "
            "academic calendar, or official rules such as revaluation and hall ticket guidelines."
        )

    return "\n\n".join(sections)


def process_chat_message(user, conversation: ChatConversation, question: str) -> ChatMessage:
    """Execute intent detection -> controlled DB/RAG retrieval -> grounded AI response."""
    clean_question = question.strip()
    ChatMessage.objects.create(
        conversation=conversation,
        role=ChatMessage.Role.USER,
        content=clean_question,
    )

    if conversation.title == "New Examination Inquiry" and clean_question:
        conversation.title = clean_question[:60] + ("..." if len(clean_question) > 60 else "")
        conversation.save(update_fields=["title", "updated_at"])
    else:
        conversation.save(update_fields=["updated_at"])

    intents = detect_intents(clean_question)
    context, sources = _build_context(user, clean_question, intents)

    history = list(
        conversation.messages.order_by("-created_at").values("role", "content")[:8]
    )
    history.reverse()

    reply = _call_external_llm(clean_question, context, history)
    if not reply:
        reply = _synthesize_grounded_response(clean_question, intents, context)

    assistant_msg = ChatMessage.objects.create(
        conversation=conversation,
        role=ChatMessage.Role.ASSISTANT,
        content=reply,
        intent=",".join(intents),
        sources=sources,
    )
    return assistant_msg
