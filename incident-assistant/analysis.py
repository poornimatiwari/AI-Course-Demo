"""Incident metrics, recurring issues and suggestions. Plain pandas, no AI."""
import re

import pandas as pd

# ServiceNow exports use either column labels or field names, so accept both.
ALIASES = {
    "number": ["number"],
    "opened": ["opened", "opened_at", "created", "sys_created_on"],
    "resolved": ["resolved", "resolved_at", "closed", "closed_at"],
    "short_description": ["short description", "short_description"],
    "category": ["category"],
    "item": ["configuration item", "cmdb_ci"],
    "priority": ["priority"],
    "group": ["assignment group", "assignment_group"],
    "state": ["state", "incident state", "incident_state"],
    "notes": ["resolution notes", "close notes", "close_notes"],
    "reassignments": ["reassignment count", "reassignment_count"],
    "reopens": ["reopen count", "reopen_count"],
    "made_sla": ["made sla", "made_sla"],
    "contact_type": ["contact type", "contact_type"],
    "csat": ["csat", "csat score", "csat_score", "satisfaction"],
}
REQUIRED = ["number", "opened", "short_description"]
STOPWORDS = set("a an the is are to of in on for with when after and or not my i it from at be".split())


def normalise(raw: pd.DataFrame) -> pd.DataFrame:
    """Rename export columns to our names and fix their types."""
    by_lower = {str(c).strip().lower(): c for c in raw.columns}
    data = pd.DataFrame(index=raw.index)
    for name, options in ALIASES.items():
        source = next((by_lower[o] for o in options if o in by_lower), None)
        data[name] = raw[source] if source is not None else None
    missing = [c for c in REQUIRED if data[c].isna().all()]
    if missing:
        raise ValueError(f"The file is missing these columns: {', '.join(missing)}")
    for column in ("opened", "resolved"):
        data[column] = pd.to_datetime(data[column], errors="coerce")
    for column in ("reassignments", "reopens", "csat"):
        data[column] = pd.to_numeric(data[column], errors="coerce")
    for column in ("short_description", "category", "item", "priority", "group", "state", "notes", "contact_type"):
        data[column] = data[column].fillna("").astype(str).str.strip()
    data["made_sla"] = data["made_sla"].map(
        lambda v: None if pd.isna(v) else str(v).strip().lower() in {"true", "1", "1.0", "yes"})
    data = data.dropna(subset=["opened"]).reset_index(drop=True)
    if data.empty:
        raise ValueError("No rows have a readable opened date.")
    data["ttr_hours"] = (data["resolved"] - data["opened"]).dt.total_seconds() / 3600
    data.loc[data["ttr_hours"] < 0, "ttr_hours"] = None
    return data


def periods(data: pd.DataFrame, days: int = 30) -> tuple[pd.DataFrame, pd.DataFrame]:
    """(last N days, N days before that), counted back from the newest ticket in the file."""
    end = data["opened"].max()
    start = end - pd.Timedelta(days=days)
    current = data[data["opened"] > start]
    previous = data[(data["opened"] <= start) & (data["opened"] > start - pd.Timedelta(days=days))]
    return current, previous


def _mean(series: pd.Series):
    series = series.dropna()
    return None if series.empty else round(float(series.astype(float).mean()), 2)


def metrics(data: pd.DataFrame) -> dict:
    sla = _mean(data["made_sla"])
    reopened = _mean(data["reopens"].dropna() > 0)
    reassigned = _mean(data["reassignments"].dropna() > 0)
    median = data["ttr_hours"].median()
    return {
        "Incidents": len(data),
        "Open": int(data["resolved"].isna().sum()),
        "Mean TTR (hours)": _mean(data["ttr_hours"]),
        "Median TTR (hours)": None if pd.isna(median) else round(float(median), 2),
        "SLA met %": None if sla is None else round(sla * 100, 1),
        "CSAT (1-5)": _mean(data["csat"]),
        "CSAT responses": int(data["csat"].count()),
        "Reopened %": None if reopened is None else round(reopened * 100, 1),
        "Reassigned %": None if reassigned is None else round(reassigned * 100, 1),
    }


def tokens(text: str) -> set[str]:
    return {w for w in re.findall(r"[a-z0-9]+", text.lower()) if w not in STOPWORDS}


def _similarity(a: set, b: set) -> float:
    return len(a & b) / len(a | b) if a and b else 0.0


def add_issue_groups(data: pd.DataFrame) -> pd.DataFrame:
    """Label tickets that describe the same problem: same configuration item, or similar wording."""
    labels, groups = [], []  # groups: (key, token set, label)
    for row in data.itertuples():
        key = (row.category.lower(), row.item.lower())
        words = tokens(row.short_description)
        # With a configuration item, category + item identifies the problem.
        match = next((g for g in groups if g[0] == key and (row.item or _similarity(g[1], words) >= 0.4)), None)
        if match is None:
            label = f"{row.item}: {row.short_description}" if row.item else row.short_description
            match = (key, words, label)
            groups.append(match)
        labels.append(match[2])
    return data.assign(issue=labels)


def recurring(data: pd.DataFrame, days: int = 30, minimum: int = 3) -> list[dict]:
    """Problems seen at least `minimum` times in the window, most frequent first."""
    grouped = add_issue_groups(data)
    current, previous = periods(grouped, days)
    history = grouped[~grouped.index.isin(current.index)]
    before = previous["issue"].value_counts()
    found = []
    for issue, rows in current.groupby("issue"):
        if len(rows) < minimum:
            continue
        # Fixes come from all resolved tickets; those not reopened are preferred.
        solved = grouped[(grouped["issue"] == issue) & (grouped["notes"] != "") & grouped["resolved"].notna()]
        held = solved[solved["reopens"].fillna(0) == 0]
        notes = (held if not held.empty else solved)["notes"].value_counts()
        found.append({
            "Issue": issue,
            "Tickets": len(rows),
            "Previous period": int(before.get(issue, 0)),
            "Mean TTR (hours)": _mean(rows["ttr_hours"]),
            "Historical TTR (hours)": _mean(history[history["issue"] == issue]["ttr_hours"]),
            "CSAT": _mean(rows["csat"]),
            "Reopened": int((rows["reopens"].fillna(0) > 0).sum()),
            "Recommended fix": notes.index[0] if not notes.empty else "No resolution notes yet",
        })
    return sorted(found, key=lambda r: -r["Tickets"])


def suggestions(data: pd.DataFrame, days: int = 30) -> list[str]:
    """Improvement actions, each backed by a number from the data."""
    current, _ = periods(data, days)
    issues = recurring(data, days)
    out = []
    if issues:
        top = issues[:3]
        share = round(100 * sum(i["Tickets"] for i in top) / len(current))
        names = "; ".join(i["Issue"] for i in top)
        out.append(f"Problem management: the top {len(top)} recurring issues are {share}% of tickets ({names}). "
                   "Raise a problem record for each and publish a knowledge article with the recommended fix.")
        slow = max(issues, key=lambda i: (i["Mean TTR (hours)"] or 0) * i["Tickets"])
        if slow["Mean TTR (hours)"]:
            out.append(f"TTR: '{slow['Issue']}' uses the most resolution time "
                       f"({slow['Tickets']} tickets, mean {slow['Mean TTR (hours)']} h). Write a runbook for it first.")
    moved = current[current["reassignments"] > 0]["ttr_hours"].mean()
    direct = current[current["reassignments"] == 0]["ttr_hours"].mean()
    if pd.notna(moved) and pd.notna(direct) and moved > direct * 1.2:
        out.append(f"Routing: reassigned tickets average {moved:.1f} h against {direct:.1f} h for those never "
                   "reassigned. Review assignment rules and the service desk triage checklist.")
    reopened = current[current["reopens"] > 0]["csat"].mean()
    kept = current[current["reopens"] == 0]["csat"].mean()
    if pd.notna(reopened) and pd.notna(kept) and kept - reopened >= 0.3:
        out.append(f"CSAT: reopened tickets score {reopened:.1f} against {kept:.1f} for others. "
                   "Confirm the fix with the user before closing.")
    by_group = current.groupby("group").agg(sla=("made_sla", lambda s: _mean(s)), n=("number", "size"))
    by_group = by_group[(by_group.index != "") & (by_group["n"] >= 5)].dropna()
    if len(by_group) > 1:
        worst = by_group["sla"].astype(float).idxmin()
        out.append(f"SLA: {worst} meets SLA on {float(by_group.loc[worst, 'sla']) * 100:.0f}% of "
                   f"{int(by_group.loc[worst, 'n'])} tickets, the lowest of any group. Review its backlog and escalations.")
    phone = (current["contact_type"].str.lower() == "phone").mean()
    if phone >= 0.35:
        out.append(f"Self-service: {phone:.0%} of tickets arrive by phone. Offer self-service for the "
                   "recurring issues, such as password and account unlock.")
    return out


def similar(data: pd.DataFrame, question: str, limit: int = 3) -> list[dict]:
    """Past resolved tickets whose description or item matches the question, one per distinct fix."""
    wanted = tokens(question)
    solved = data[(data["notes"] != "") & data["resolved"].notna()]
    scored = []
    for row in solved.itertuples():
        overlap = len(wanted & tokens(f"{row.short_description} {row.item}"))
        if overlap:
            score = overlap + _similarity(wanted, tokens(row.short_description))
            scored.append((score, row.reopens != 1, row.opened, row))
    results, seen = [], set()
    for *_, row in sorted(scored, key=lambda s: s[:3], reverse=True):
        if row.notes in seen:
            continue
        seen.add(row.notes)
        results.append({"number": row.number, "problem": row.short_description, "fix": row.notes})
        if len(results) == limit:
            break
    return results
