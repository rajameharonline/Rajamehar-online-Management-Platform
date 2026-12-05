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
}


def render(code: str, **ctx) -> tuple[str, str]:
    t = TEMPLATES[code]
    return t["subject"].format(**ctx), t["body"].format(**ctx)
