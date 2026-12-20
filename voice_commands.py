"""Local voice-command routing for ApnaCare."""

# Whole-utterance phrases (so "help me find a doctor" is NOT an emergency)
SOS_EXACT = {"help", "help me", "please help", "please help me", "help help", "i need help", "i need help now",
             "save me", "sos", "emergency", "bachao", "madad", "मदद", "बचाओ"}
# Specific phrases that are safe to match anywhere in a sentence
SOS_PHRASES = ("send sos", "sos alert", "sos now", "emergency help", "medical emergency", "i have fallen",
               "i've fallen", "i fell down", "call ambulance", "need an ambulance", "need ambulance", "एम्बुलेंस")


def route(question, data, current_time):
    text = question.casefold().strip()

    # Emergencies are checked first so nothing else can swallow them.
    if (text.strip(" .!?,") in SOS_EXACT or any(term in text for term in SOS_PHRASES)) and "call 112" not in text:
        secs = data.get("sos_delay", 10)
        return (
            f"Emergency! I am alerting your family and the hospital in {secs} seconds. "
            "Say cancel if you are safe.",
            {"kind": "sos", "reason": "SOS requested by voice"},
        )

    if any(term in text for term in ("what are my reminders", "show my reminders", "list my reminders", "my tasks")):
        tasks = [task for task in data.get("tasks", []) if not task.get("done")]
        if not tasks:
            return "You have no pending reminders.", None
        reminders = [
            f"{task.get('name', 'Reminder')} on {task.get('date', 'an unknown date')} at {task.get('time', 'an unknown time')}"
            for task in tasks
        ]
        return "Your pending reminders: " + "; ".join(reminders) + ".", None

    if any(term in text for term in ("remind me to ", "set a reminder to ", "add a reminder to ")):
        for marker in ("remind me to ", "set a reminder to ", "add a reminder to "):
            if marker in text:
                name = question[text.index(marker) + len(marker):].strip(" .!?")
                if name:
                    return "I can prepare that reminder. Please confirm its date and time.", {
                        "kind": "reminder",
                        "name": name,
                    }
                break

    if any(term in text for term in ("nearest hospital", "hospital near me", "find a hospital", "find hospital")):
        return "I can open a map search for the nearest hospital.", {"kind": "doctor", "query": "hospital near me"}

    if any(term in text for term in ("find a doctor", "find me a doctor", "doctor near me", "find a ", "find an ")):
        query = question.strip()
        for prefix in ("find me ", "find ", "look for "):
            if text.startswith(prefix):
                query = question[len(prefix):].strip(" .!?")
                break
        return "I can open a map search for nearby care.", {"kind": "doctor", "query": query}

    if any(term in text for term in ("call 112", "call emergency")):
        return "If you are in immediate danger, call 112 now. This app cannot dispatch emergency services itself.", {
            "kind": "call"
        }

    if any(term in text for term in ("call family", "call my family", "contact my family")):
        return "You can call your family using the button below.", {"kind": "call"}

    if any(term in text for term in ("tell family i am okay", "tell my family i am okay", "family check-in", "check in with family")):
        return "Please confirm before recording a family check-in.", {"kind": "family"}

    return None
