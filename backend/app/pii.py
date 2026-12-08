import re
PHONE = re.compile(r"(?<!\d)(?:\+?1[\s.-]?)?\(?\d{3}\)?[\s.-]?\d{3}[\s.-]?\d{4}(?!\d)")
EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
ADDR = re.compile(r"\b\d{1,5}\s+(?:[A-Z][a-z]+\s){1,3}(?:Street|St|Avenue|Ave|Road|Rd|Boulevard|Blvd|Drive|Dr|Lane|Ln|Court|Ct)\b\.?")

def redact(text):
    """Regex redaction of phones, emails and street addresses. Names are NOT detected."""
    text = EMAIL.sub("[EMAIL]", text)
    text = ADDR.sub("[ADDRESS]", text)
    return PHONE.sub("[PHONE]", text)
