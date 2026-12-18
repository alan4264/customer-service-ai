from collections import defaultdict

# Temporary in-memory conversation storage
conversations = defaultdict(list)


def get_history(session_id: str):
    return conversations[session_id]


def save_message(session_id: str, role: str, content: str):
    conversations[session_id].append({
        "role": role,
        "content": content
    })

    # Keep the most recent 20 messages
    conversations[session_id] = (
        conversations[session_id][-20:]
    )
