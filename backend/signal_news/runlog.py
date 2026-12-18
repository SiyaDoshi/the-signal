"""A readable record of how each edition was made: what was collected, what was
picked or dropped, and why. Saved with the edition and shown on the website."""
import os


def build(status, items, clusters, decisions, stories, held, usage, minutes, stopped="", caught=0, limit=40):
    rows = []
    for c in clusters[:limit]:
        d = decisions.get(c.id)
        if c.id in stories:
            outcome = "published"
        elif c.id in held:
            outcome = "held: " + held[c.id][:160]
        elif d and d.decision == "noticed":
            outcome = "one-line mention"
        elif d and d.decision in ("essential", "work"):
            outcome = "not written (limit or quota)"
        else:
            outcome = "not selected"
        rows.append({
            "title": c.title[:160],
            "outlets": c.signals.get("outlets", 0),
            "sources": sorted({s.publisher for s in c.sources})[:6],
            "score": c.score,
            "techmeme": bool(c.signals.get("techmeme")),
            "hn_points": c.signals.get("hn_points", 0),
            "momentum": c.signals.get("new_outlets_8h", 0),
            "routine": bool(c.tags.get("routine")),
            "decision": d.decision if d else ("skip (routine)" if c.tags.get("routine") else "not shortlisted"),
            "reason": d.reason if d else "",
            "outcome": outcome,
        })
    failed = sorted(name for name, state in status.items() if state.startswith("failed"))
    return {
        "collected": len(items),
        "feeds_ok": len(status) - len(failed),
        "feeds_failed": failed,
        "events": len(clusters),
        "candidates": rows,
        "published": len(stories),
        "held": len(held),
        "checker_issues_caught": caught,
        "usage": usage,
        "minutes": round(minutes, 1),
        "stopped": stopped,
    }


def markdown(log: dict, title: str) -> str:
    lines = [f"## {title}", "",
             f"Collected {log['collected']} items from {log['feeds_ok']} sources into {log['events']} events. "
             f"Published {log['published']}, held {log['held']}. Fact-checker issues caught: {log.get('checker_issues_caught', 0)}. "
             f"Run time {log['minutes']} min.", ""]
    if log["feeds_failed"]:
        lines += ["Sources that failed: " + ", ".join(log["feeds_failed"]), ""]
    if log.get("stopped"):
        lines += [f"**Stopped early:** {log['stopped']}", ""]
    lines += ["| Score | Event | Outlets | Signals | Decision | Outcome |", "|---:|---|---:|---|---|---|"]
    for r in log["candidates"]:
        sig = ", ".join(x for x in [
            "Techmeme" if r["techmeme"] else "", f"HN {r['hn_points']}" if r["hn_points"] else "",
            f"+{r['momentum']} in 8h" if r["momentum"] else "", "routine" if r["routine"] else ""] if x)
        reason = f" — {r['reason']}" if r["reason"] else ""
        lines.append(f"| {r['score']} | {r['title'].replace('|', '/')} | {r['outlets']} | {sig} | "
                     f"{r['decision']}{reason.replace('|', '/')} | {r['outcome'].replace('|', '/')} |")
    lines += ["", "Model use: " + ", ".join(f"{k}: {v['calls']} calls, {v['tokens']} tokens" for k, v in log["usage"].items())]
    return "\n".join(lines)


def to_job_summary(text: str):
    path = os.getenv("GITHUB_STEP_SUMMARY")
    if path:
        with open(path, "a", encoding="utf-8") as f:
            f.write(text + "\n")
    print(text, flush=True)  # also in the job log, which the API can read
