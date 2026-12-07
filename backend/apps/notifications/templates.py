"""Message templates. Kept in code for now (PRD §10 notifications_template is a DB table with
per-language bodies); move to the DB when staff need to edit them. No emoji (PRD §12.1)."""

TEMPLATES = {
    "alert_opened": {
        "subject": "[অ্যালার্ট] {device} সাড়া দিচ্ছে না",
        "body": (
            "ডিভাইস: {device} ({ip})\nসমস্যা: {message}\nশুরু: {opened_at}\n\n"
            "অ্যালার্ট পেজ থেকে স্বীকার করুন।"
        ),
    },
    "alert_resolved": {
        "subject": "[সমাধান] {device} আবার চালু",
        "body": "ডিভাইস: {device} ({ip})\nশুরু: {opened_at}\nসমাধান: {resolved_at}",
    },
    # customer messages: keep them short (they are also the future SMS text) and never put a
    # pay-link token or any secret in them (bodies are stored in notifications_message)
    "invoice_issued": {
        "subject": "{company}: ইনভয়েস {invoice_no}",
        "body": (
            "প্রিয় {name},\nআপনার {period} সময়ের বিল ৳{total} তৈরি হয়েছে। "
            "শেষ তারিখ {due_date}। মোট বকেয়া ৳{balance}।\n"
            "গ্রাহক কোড: {code}\n{company} {phone}"
        ),
    },
    "payment_received": {
        "subject": "{company}: পেমেন্ট গৃহীত ৳{amount}",
        "body": (
            "প্রিয় {name},\n৳{amount} পেমেন্ট ({method}) পাওয়া গেছে, {paid_at}। "
            "অবশিষ্ট বকেয়া ৳{balance}। ধন্যবাদ।\nগ্রাহক কোড: {code}\n{company} {phone}"
        ),
    },
    "due_reminder": {
        "subject": "{company}: বিল পরিশোধের শেষ তারিখ {due_date}",
        "body": (
            "প্রিয় {name},\nইনভয়েস {invoice_no}-এর ৳{due} বকেয়া, শেষ তারিখ {due_date}। "
            "সময়মতো পরিশোধ করে সংযোগ চালু রাখুন।\nগ্রাহক কোড: {code}\n{company} {phone}"
        ),
    },
    "suspended": {
        "subject": "{company}: সংযোগ সাময়িক বন্ধ",
        "body": (
            "প্রিয় {name},\nবকেয়া ৳{balance} পরিশোধ না হওয়ায় সংযোগ {pppoe} সাময়িক বন্ধ করা হয়েছে। "
            "পরিশোধের পর স্বয়ংক্রিয়ভাবে চালু হবে।\nগ্রাহক কোড: {code}\n{company} {phone}"
        ),
    },
}

CUSTOMER_EVENTS = ("invoice_issued", "payment_received", "due_reminder", "suspended")


def render(code: str, /, **ctx) -> tuple[str, str]:
    t = TEMPLATES[code]
    return t["subject"].format(**ctx), t["body"].format(**ctx)
