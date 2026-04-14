def rules_based_response(query, context):
    q = query.lower()

    if "health score" in q or "health" in q:
        return f"The plant health score is {context['health_score']} ({context['health_status']})."

    if "risk" in q:
        return f"The AI-detected risk level is {context['risk']}."

    if "maintenance" in q:
        return f"Maintenance requirement is classified as {context['maintenance']}."

    if "generation" in q or "energy" in q:
        latest = list(context["latest_generation"].values())[0]
        return f"The latest generation recorded is {latest.get('actual_generation_kwh')} kWh."

    if "performance ratio" in q or "pr" in q:
        return f"The average performance ratio is {context['avg_pr']}."

    # IMPORTANT: return None if rule does not match
    return None