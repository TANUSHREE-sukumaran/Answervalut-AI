
import csv
from pathlib import Path
from datetime import datetime


CHAT_HISTORY_DIR = Path("chat_history")
CHAT_HISTORY_FILE = CHAT_HISTORY_DIR / "conversations.csv"
CHATS_FILE = CHAT_HISTORY_DIR / "chats.csv"


def save_message(
    thread_id: str,
    role: str,
    content: str
):
    """Save a conversation message to CSV."""

    CHAT_HISTORY_DIR.mkdir(parents=True, exist_ok=True)

    file_exists = CHAT_HISTORY_FILE.exists()

    with open(
        CHAT_HISTORY_FILE,
        mode="a",
        newline="",
        encoding="utf-8"
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=["thread_id", "timestamp", "role", "content"]
        )

        if not file_exists:
            writer.writeheader()

        writer.writerow({
            "thread_id": thread_id,
            "timestamp": datetime.now().isoformat(),
            "role": role,
            "content": content
        })


def get_chat_history(thread_id: str) -> list[dict]:
    """Retrieve conversation history for a specific thread."""

    if not CHAT_HISTORY_FILE.exists():
        return []

    messages = []

    with open(
        CHAT_HISTORY_FILE,
        mode="r",
        newline="",
        encoding="utf-8"
    ) as file:

        reader = csv.DictReader(file)

        for row in reader:
            if row["thread_id"] == thread_id:
                messages.append(row)

    return messages


def save_chat(
    thread_id: str,
    document_id: str,
    filename: str
):
    """Save chat details and its uploaded PDF filename."""

    CHAT_HISTORY_DIR.mkdir(parents=True, exist_ok=True)

    file_exists = CHATS_FILE.exists()

    with open(
        CHATS_FILE,
        mode="a",
        newline="",
        encoding="utf-8"
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=[
                "thread_id",
                "document_id",
                "filename",
                "created_at"
            ]
        )

        if not file_exists:
            writer.writeheader()

        writer.writerow({
            "thread_id": thread_id,
            "document_id": document_id,
            "filename": filename,
            "created_at": datetime.now().isoformat()
        })


def get_all_chats() -> list[dict]:
    """Retrieve all saved chats."""

    if not CHATS_FILE.exists():
        return []

    with open(
        CHATS_FILE,
        mode="r",
        newline="",
        encoding="utf-8"
    ) as file:

        reader = csv.DictReader(file)
        chats = list(reader)

    return list(reversed(chats))

