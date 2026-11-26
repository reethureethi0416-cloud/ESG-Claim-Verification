import re


# ==================================================
# 1. TEXT NORMALIZATION
# ==================================================

def normalize_text(text):

    text = str(text).lower()
    text = text.replace("–", "-")
    text = text.replace("—", "-")
    text = re.sub(r"[^a-z0-9.%\s-]", " ", text)
    text = re.sub(r"\s+", " ", text)

    return text.strip()


# ==================================================
# 2. ESG PILLAR DETECTION
# ==================================================

def detect_pillar(claim):

    text = normalize_text(claim)

    environmental_keywords = [
        "electricity", "renewable", "energy",
        "emissions", "carbon", "water",
        "waste", "recycled", "recycling",
        "recovered", "pollution", "climate",
        "greenhouse", "environment", "process water"
    ]

    social_keywords = [
        "employee", "employees", "women",
        "workforce", "training", "safety",
        "volunteer", "community", "health",
        "workers", "briefings", "human rights"
    ]

    governance_keywords = [
        "board", "committee", "audit",
        "ethics", "governance", "supplier code",
        "compliance", "independent directors",
        "anti-bribery"
    ]

    scores = {
        "Environmental": sum(
            1 for word in environmental_keywords
            if word in text
        ),

        "Social": sum(
            1 for word in social_keywords
            if word in text
        ),

        "Governance": sum(
            1 for word in governance_keywords
            if word in text
        )
    }

    if max(scores.values()) == 0:
        return "Unknown"

    return max(scores, key=scores.get)


# ==================================================
# 3. ESG CLAIM EXTRACTION
# ==================================================

def extract_claims(text):

    claims = []
    seen_ids = set()

    lines = [
        line.strip()
        for line in text.splitlines()
        if line.strip()
    ]

    valid_pillars = [
        "Environmental",
        "Social",
        "Governance"
    ]

    # FORMAT 1:
    # GH-01: Claim text | Pillar: Environmental

    inline_pattern = re.compile(
        r"(GH-\d+)\s*:\s*(.*?)\s*\|\s*Pillar:\s*"
        r"(Environmental|Social|Governance)",
        re.IGNORECASE
    )

    for line in lines:

        match = inline_pattern.search(line)

        if match:

            claim_id = match.group(1).upper()

            if claim_id in seen_ids:
                continue

            pillar = match.group(3).lower().capitalize()

            claims.append({
                "id": claim_id,
                "claim": match.group(2).strip(),
                "pillar": pillar
            })

            seen_ids.add(claim_id)

    # FORMAT 2:
    # GH-01
    # Claim text
    # Environmental

    i = 0

    while i < len(lines):

        id_match = re.fullmatch(
            r"(GH-\d+)\s*:?",
            lines[i],
            re.IGNORECASE
        )

        if not id_match:
            i += 1
            continue

        claim_id = id_match.group(1).upper()

        if claim_id in seen_ids:
            i += 1
            continue

        if i + 2 >= len(lines):
            i += 1
            continue

        claim_text = lines[i + 1].strip()

        pillar_text = (
            lines[i + 2].strip().lower().capitalize()
        )

        if (
            claim_text
            and pillar_text in valid_pillars
            and not claim_text.startswith("GH-")
        ):

            claims.append({
                "id": claim_id,
                "claim": claim_text,
                "pillar": pillar_text
            })

            seen_ids.add(claim_id)
            i += 3

        else:
            i += 1

    return claims


# ==================================================
# 4. REPORT BODY EXTRACTION
# ==================================================

def get_report_body(text):

    match = re.search(
        r"Selected ESG Claims for Verification",
        text,
        re.IGNORECASE
    )

    if match:
        return text[:match.start()].strip()

    return text.strip()


# ==================================================
# 5. IMPROVED EVIDENCE IDENTIFICATION
# ===================================================
def find_evidence(claim, report_body):

    claim_words = set(
        normalize_text(claim).split()
    )

    stop_words = {
        "the", "is", "was", "were", "a", "an",
        "of", "to", "in", "and", "for", "with",
        "that", "this", "all", "their", "has",
        "have", "had", "by", "during", "its",
        "company", "reported", "represented",
        "supplied", "offered"
    }

    claim_words -= stop_words

    if not claim_words:
        return [], 0

    # Preserve paragraph boundaries and join wrapped lines
    lines = report_body.splitlines()

    paragraphs = []
    current = ""

    for line in lines:

        line = line.strip()

        if not line:
            if current:
                paragraphs.append(current)
                current = ""
            continue

        if not current:
            current = line

        elif current.endswith((".", "!", "?")):
            paragraphs.append(current)
            current = line

        elif line[0].islower():
            current += " " + line

        else:
            paragraphs.append(current)
            current = line

    if current:
        paragraphs.append(current)

    candidates = []

    # Split paragraphs into complete sentences
    for paragraph in paragraphs:

        parts = re.split(
            r"(?<=[.!?])\s+",
            paragraph
        )

        for part in parts:

            part = part.strip()

            if len(part.split()) < 4:
                continue

            sentence_words = set(
                normalize_text(part).split()
            )

            sentence_words -= stop_words

            overlap = claim_words.intersection(
                sentence_words
            )

            score = (
                len(overlap) / len(claim_words)
            )

            if score >= 0.50:

                candidates.append({
                    "sentence": part,
                    "score": score
                })

    # Sort by relevance
    candidates.sort(
        key=lambda item: (
            -item["score"],
            len(item["sentence"])
        )
    )

    evidence = []
    seen = set()

    for item in candidates:

        sentence = item["sentence"]

        if sentence not in seen:

            evidence.append(sentence)
            seen.add(sentence)

        if len(evidence) == 3:
            break

    best_score = (
        candidates[0]["score"]
        if candidates else 0
    )

    return evidence, best_score

# ==================================================
# 6. CONTRADICTION DETECTION
# ==================================================

def check_contradiction(claim, report_body):

    claim_text = normalize_text(claim)

    report_text = normalize_text(report_body)

    absolute_waste_claim = (
        "all" in claim_text
        and "waste" in claim_text
        and (
            "recycled" in claim_text
            or "recycling" in claim_text
        )
    )

    if absolute_waste_claim:

        percentage_match = re.search(
            r"(\d+(?:\.\d+)?)\s*%\s*"
            r"(?:of\s*(?:the\s*)?(?:non-hazardous\s*)?waste\s*)?"
            r"(?:was\s*)?recycled",
            report_text
        )

        if percentage_match:

            percentage = float(
                percentage_match.group(1)
            )

            disposal_exists = (
                "disposal" in report_text
                or "remainder" in report_text
            )

            if percentage < 100 and disposal_exists:

                return True, (
                    f"The report states that only {percentage}% "
                    "of non-hazardous waste was recycled or recovered. "
                    "The remaining waste was sent for disposal. "
                    "Therefore, the claim that all waste was recycled "
                    "is contradicted."
                )

    return False, ""


# ==================================================
# 7. INDIVIDUAL CLAIM VERIFICATION
# ==================================================

def verify_claim(claim_data, report_body):

    claim = claim_data["claim"]

    submitted_pillar = claim_data["pillar"]

    predicted_pillar = detect_pillar(claim)

    mismatch = (
        predicted_pillar != "Unknown"
        and submitted_pillar != predicted_pillar
    )

    evidence, evidence_score = find_evidence(
        claim,
        report_body
    )

    contradicted, contradiction_reason = check_contradiction(
        claim,
        report_body
    )

    if contradicted:

        status = "Contradicted"

        reason = contradiction_reason

        risk = "High"

    elif evidence_score >= 0.50:

        status = "Supported"

        reason = (
            "Relevant supporting information was found "
            "in the sustainability report."
        )

        risk = "Medium" if mismatch else "Low"

    else:

        status = "Insufficient Evidence"

        reason = (
            "Sufficient supporting evidence was not found "
            "in the sustainability report."
        )

        risk = "High"

    if mismatch:

        reason += (
            f" Submitted pillar: {submitted_pillar}. "
            f"Suggested pillar: {predicted_pillar}."
        )

    return {
        "id": claim_data["id"],
        "claim": claim,
        "status": status,
        "submitted_pillar": submitted_pillar,
        "predicted_pillar": predicted_pillar,
        "mismatch": mismatch,
        "evidence": evidence,
        "reason": reason,
        "risk": risk
    }


# ==================================================
# 8. VERIFY ALL ESG CLAIMS
# ==================================================

def verify_claims(cleaned_text):

    claims = extract_claims(cleaned_text)

    report_body = get_report_body(cleaned_text)

    results = []

    for claim_data in claims:

        result = verify_claim(
            claim_data,
            report_body
        )

        results.append(result)

    return results


# ==================================================
# 9. GREENWASHING RISK DETECTOR
# ==================================================

def calculate_greenwashing_risk(results):

    total = len(results)

    if total == 0:

        return {
            "risk_level": "Not Available",
            "risk_score": 0,
            "reason": "No ESG claims found."
        }

    contradicted = sum(
        1 for r in results
        if r.get("status") == "Contradicted"
    )

    insufficient = sum(
        1 for r in results
        if r.get("status") == "Insufficient Evidence"
    )

    mismatches = sum(
        1 for r in results
        if r.get("mismatch", False)
    )

    score = int(
        (contradicted / total * 60)
        + (insufficient / total * 25)
        + (mismatches / total * 15)
    )

    score = min(100, score)

    if score >= 50:
        level = "High"

    elif score >= 20:
        level = "Medium"

    else:
        level = "Low"

    return {
        "risk_level": level,
        "risk_score": score,
        "reason": (
            f"{contradicted} contradicted claims, "
            f"{insufficient} insufficient-evidence claims, "
            f"{mismatches} pillar mismatches among "
            f"{total} total claims."
        )
    }


# ==================================================
# 10. ESG TRUST SCORE
# ==================================================

def calculate_esg_trust_score(results):

    if not results:

        return {
            "trust_score": 0,
            "rating": "Not Available"
        }

    score = 100

    for result in results:

        if result.get("status") == "Contradicted":

            score -= 25

        elif result.get("status") == "Insufficient Evidence":

            score -= 10

        if result.get("mismatch", False):

            score -= 5

    score = max(0, min(100, score))

    if score >= 80:
        rating = "High Trust"

    elif score >= 60:
        rating = "Moderate Trust"

    else:
        rating = "Low Trust"

    return {
        "trust_score": score,
        "rating": rating
    }