# Demo sign-in aliases. The `.test` forms are the addresses shown in the demo
# credentials; they resolve to the seeded institutional accounts. The pre-
# VERILEARN `hitl-svf.test` forms stay mapped so older demo material and
# bookmarks keep working.
_DEMO_LOCAL_PARTS = ("student", "supervisor", "admin", "examiner", "coordinator")

DEMO_EMAIL_REWRITES = {
    f"{local}@{domain}": f"{local}@verilearn.edu.my"
    for local in _DEMO_LOCAL_PARTS
    for domain in ("verilearn.test", "hitl-svf.test")
}


def rewrite_demo_email(value: object) -> object:
    if not isinstance(value, str):
        return value
    normalized = value.strip().lower()
    return DEMO_EMAIL_REWRITES.get(normalized, value)
