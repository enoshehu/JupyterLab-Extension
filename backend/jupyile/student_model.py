"""Student model: Performance Factors Analysis (PFA).

Source: Pavlik, Cen & Koedinger (2009), "Performance Factors Analysis - A New
Alternative to Knowledge Tracing".

In plain words
--------------
Every exercise practises a few skills (e.g. "for_loop" and "functions").
For each skill we count how often this learner already got a Check right
(successes) and how often wrong (failures). The model turns these counts into
one number: the probability that the learner gets the NEXT attempt right.

    logit = sum over the exercise's skills k of
                beta_k                    how easy skill k is to begin with
              + gamma_k * successes_k     how much a success helps
              + rho_k   * failures_k      how a failure changes the chance (placeholder: negative, see below)
    p_correct = 1 / (1 + exp(-logit))     squashes the logit into 0..1

If p_correct is below the threshold of the learner's help setting, we offer a
hint ("Hinweise" button highlighted). A higher help setting = higher threshold
= hints are offered earlier.

Counting rules (team protocol): one count per Check; "passed" = success;
"failed" and "timeout" = failure; "syntax_error" is NOT a failure (and not a
success) because it says nothing about the skill itself. The current Check is
included in the counts, so p_correct is about the next attempt.
"""

import math

# PLACEHOLDER parameters, set by hand. They must be refitted on our own logs
# (or a DataShop dataset) before we claim anything about them.
#   beta:  easiness of the skill for a beginner (negative = hard)
#   gamma: gain per success (~0.3)
#   rho:   change per failure. Placeholder -0.25 (29.11): with a positive rho a failed
#          Check RAISES the predicted chance, so hints would stop being offered after
#          repeated failures. Refit on our logs / DataShop; the fitted value decides.
# Note: beta of the harder skills is set slightly below 0 so that a fresh
# learner on a loop/elif exercise starts below 0.5 (otherwise the "normal"
# setting would never offer a hint).
PARAMS = {
    "variables":  {"beta": 0.2,  "gamma": 0.3, "rho": -0.25},
    "if_else":    {"beta": 0.2,  "gamma": 0.3, "rho": -0.25},
    "elif_chain": {"beta": -0.2, "gamma": 0.3, "rho": -0.25},
    "for_loop":   {"beta": -0.3, "gamma": 0.3, "rho": -0.25},
    "functions":  {"beta": -0.1, "gamma": 0.3, "rho": -0.25},
}
DEFAULT_PARAMS = {"beta": 0.0, "gamma": 0.3, "rho": -0.25}

# help_level -> threshold. "off" never offers a hint.
THRESHOLDS = {"off": None, "little": 0.35, "normal": 0.5, "lots": 0.7}

SUCCESS_STATUSES = {"passed"}
FAILURE_STATUSES = {"failed", "timeout"}


def skill_counts(log_entries, student_id, skills, extra_status=None):
    """Successes/failures per skill for one student, from the log.

    extra_status: status of the current Check (not yet in the log), counted too.
    """
    counts = {skill: {"successes": 0, "failures": 0} for skill in skills}
    statuses = [
        (e.get("status"), e.get("skills") or [])
        for e in log_entries
        if "event" not in e and e.get("student_id") == student_id
    ]
    if extra_status is not None:
        statuses.append((extra_status, skills))
    for status, entry_skills in statuses:
        for skill in entry_skills:
            if skill not in counts:
                continue
            if status in SUCCESS_STATUSES:
                counts[skill]["successes"] += 1
            elif status in FAILURE_STATUSES:
                counts[skill]["failures"] += 1
    return counts


def p_correct(counts):
    """PFA probability from {skill: {"successes", "failures"}}."""
    logit = 0.0
    for skill, c in counts.items():
        par = PARAMS.get(skill, DEFAULT_PARAMS)
        logit += par["beta"] + par["gamma"] * c["successes"] + par["rho"] * c["failures"]
    return 1.0 / (1.0 + math.exp(-logit))


def threshold_for(help_level):
    return THRESHOLDS.get(help_level, THRESHOLDS["normal"])


def predict(student_id, skills, help_level="normal", log_entries=None,
            current_status=None):
    """Return the contract's student_model block.

    student_id, skills: who and which skills (from the exercise's meta.json)
    help_level: off | little | normal | lots (unknown values -> normal)
    log_entries: parsed log lines (read from the log file if None)
    current_status: status of the Check being answered right now
    """
    if log_entries is None:
        from . import logger
        log_entries = logger.read_all()
    counts = skill_counts(log_entries, student_id, skills, current_status)
    p = p_correct(counts)
    threshold = threshold_for(help_level)
    offer = threshold is not None and p < threshold and current_status != "passed"
    return {
        "p_correct": round(p, 3),
        "threshold": threshold if threshold is not None else 0.0,
        "offer_hint": bool(offer),
        "skills": counts,
    }
