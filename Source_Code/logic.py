"""Pure business rules from the SRS (no Flask / DB), so they are easy to test."""

def attendance_pct(attended, total):
    return round(attended * 100 / total, 1) if total else 0.0

def is_eligible(attended, total, minimum=75):
    return total > 0 and attended * 100 >= minimum * total

def safe_leaves(attended, total, minimum=75):
    """floor(attended / (min/100) - total); for 75% this is floor(4*A/3 - T)."""
    return max(0, (attended * 100) // minimum - total)

def classes_needed(attended, total, minimum=75):
    """Consecutive classes to attend to reach the minimum; for 75% this is 3T - 4A."""
    if is_eligible(attended, total, minimum) or minimum >= 100:
        return 0
    num = minimum * total - 100 * attended
    den = 100 - minimum
    return -(-num // den)   # ceiling division

def attendance_summary(name, attended, total, minimum=75):
    return {
        "subject": name, "attended": attended, "total": total,
        "pct": attendance_pct(attended, total),
        "eligible": is_eligible(attended, total, minimum),
        "safe_leaves": safe_leaves(attended, total, minimum),
        "needed": classes_needed(attended, total, minimum),
    }

def grade(marks):
    for cut, g in ((85, "A"), (75, "B+"), (65, "B"), (50, "C")):
        if marks >= cut:
            return g
    return "F"

def test_level(pct):
    return "Good" if pct >= 70 else "Average" if pct >= 50 else "Needs practice"

def readiness(aptitude, technical, coding):
    return round((aptitude + technical + coding) / 3)

def readiness_status(score):
    return "Ready" if score >= 70 else "Developing" if score >= 50 else "Needs practice"

def weakest(scores):
    """scores: dict category -> score. Returns the lowest category."""
    return min(scores, key=scores.get)
