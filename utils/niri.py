# Mini intent-based chatbot for MicroPython
import random
from utils.mininix import parse_config

INTENTS = parse_config(open("intents.nix").read())


# --- Intent definitions ---


# --- Intent matching ---

def _tokenize(text):
    # lowercase, strip punctuation, split on whitespace
    cleaned = ""
    for ch in text.lower():
        if ch in "1234567890" or ch == " ":
            cleaned += ch
        else:
            cleaned += " "
    return [w for w in cleaned.split() if w]

def _score(intent_pattern, tokens, raw_text):
    """Score = number of pattern-words present in tokens, plus bonus for phrase match."""
    score = 0
    pattern_words = intent_pattern.split()
    for pw in pattern_words:
        if pw in tokens:
            score += 1
    # Phrase bonus: full phrase substring match
    if intent_pattern in raw_text:
        score += len(pattern_words)
    return score

def detect_intent(text):
    raw = text.lower()
    tokens = _tokenize(text)
    best_intent = None
    best_tag = None
    best_score = 0

    for tag, intent in INTENTS["intents"].items():
        intent_score = 0
        for pattern in intent["patterns"]:
            intent_score += _score(pattern, tokens, raw)
        if intent_score > best_score:
            best_score = intent_score
            best_intent = intent
            best_intent["tag"] = tag

    return best_intent if best_score > 0 else None

# --- Response ---

def get_response(text):
    intent = detect_intent(text)
    if intent is None:
        return random.choice(INTENTS["fallback"])

    reply = random.choice(intent["responses"])

    # Special dynamic responses
    if reply == "__TIME__":
        try:
            import time
            t = time.localtime()
            return "The current Time is {:02d}:{:02d}:{:02d} - right here at  least".format(t[3], t[4], t[5])
        except Exception: # *sometzhing* has gone hilariously wrong, or the world is ending.
            return "I can't tell the time right now."

    return reply

# --- REPL loop ---

def run():
    print("MicroBot ready. Type 'bye' to exit.")
    while True:
        try:
            user = input("you> ")
        except (EOFError, KeyboardInterrupt):
            print("\nBot> Goodbye!")
            break

        if not user.strip():
            continue

        reply = get_response(user)
        print("bot>", reply)

        # Exit if farewell intent triggered
        if detect_intent(user) and detect_intent(user)["tag"] == "goodbye":
            break

if __name__ == "__main__":
    run()
