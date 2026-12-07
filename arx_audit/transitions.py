LEGAL = {
    "unknown": {"pass", "fail", "error"},
    "pass": {"fail", "unknown", "error"},
    "fail": {"pass", "unknown", "error"},
    "error": {"pass", "fail", "unknown"},
}

class IllegalTransition(Exception):
    pass

def proposed(current: str, new: str):
    if current == new:
        return None
    if new not in LEGAL.get(current, set()):
        raise IllegalTransition(f"{current} -> {new}")
    return (current, new)
