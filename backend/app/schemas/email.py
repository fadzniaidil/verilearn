DEMO_EMAIL_REWRITES = {
    "student@hitl-svf.test": "student@hitlsvf.edu.my",
    "supervisor@hitl-svf.test": "supervisor@hitlsvf.edu.my",
    "admin@hitl-svf.test": "admin@hitlsvf.edu.my",
    "examiner@hitl-svf.test": "examiner@hitlsvf.edu.my",
    "coordinator@hitl-svf.test": "coordinator@hitlsvf.edu.my",
}


def rewrite_demo_email(value: object) -> object:
    if not isinstance(value, str):
        return value
    normalized = value.strip().lower()
    return DEMO_EMAIL_REWRITES.get(normalized, value)
