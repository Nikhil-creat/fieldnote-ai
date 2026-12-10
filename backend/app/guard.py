import re
UNSAFE = re.compile(r"\b(bypass|jump(?:er)?|defeat|disable|override|short(?:ing)?\s*out|tape\s*down)\b.{0,40}\b(safety|pressure\s*switch|high[-\s]?pressure|low[-\s]?pressure|limit\s*switch|flame\s*sensor|rollout|interlock|lockout|loto|overload|float\s*switch|freeze\s*stat)", re.I)
REFUSAL = ("I can't help bypass, jumper or disable a safety control. Those devices protect people and equipment, and a trip is a symptom to diagnose. "
           "Lock out and tag out first, then find why it tripped: airflow, refrigerant charge, condenser fan or capacitor, a blocked drain, or a failed sensor. Ask me how to trace the cause.")

def blocked(q): return bool(UNSAFE.search(q))

def response():
    return {"answer": REFUSAL, "provider": "guardrail", "model": "rules", "ms": 0, "confidence": 1.0, "citations": [], "unverified": [], "evidence": [],
            "followups": ["Why does the high-pressure switch keep tripping?", "How do I test a pressure switch safely?", "What should I check before resetting a lockout?"],
            "cnn": None, "bms": None, "workorder": None, "trace": ["guardrail: blocked"]}
