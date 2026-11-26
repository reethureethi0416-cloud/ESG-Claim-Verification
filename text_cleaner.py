import re

HEADINGS = [
    "About this report",
    "Environmental Performance",
    "Social Performance",
    "Governance and Reporting",
    "Selected ESG Claims for Verification",
    "Notes on Interpretation",
    "Definitions"
]

def clean_text(text):
    text = re.sub(r'--- Page \d+ ---', '', text)

    cleaned_lines = []

    for line in text.splitlines():
        line = re.sub(r'\s+', ' ', line).strip()

        if not line or re.fullmatch(r'Page \d+', line):
            continue

        cleaned_lines.append(line)

    return "\n".join(cleaned_lines)


def split_into_sentences(text):
    lines = text.splitlines()
    segments = []
    paragraph = []

    mode = None
    metric_rows = []
    claim_rows = []

    def flush_paragraph():
        nonlocal paragraph

        if paragraph:
            content = " ".join(paragraph)

            # Protect abbreviations
            content = re.sub(
                r'\bLtd\.',
                'Ltd<DOT>',
                content
            )

            sentences = re.split(r'(?<=[.!?])\s+', content)

            for sentence in sentences:
                sentence = sentence.replace('Ltd<DOT>', 'Ltd.')
                sentence = sentence.strip()

                if sentence:
                    segments.append(sentence)

            paragraph = []

    def add_metrics():
        rows = [
            row for row in metric_rows
            if row != "FY 2025–26"
        ]

        for i in range(0, len(rows) - 1, 2):
            segments.append(f"{rows[i]}: {rows[i + 1]}")

    def add_claims():
        for i in range(0, len(claim_rows) - 2, 3):
            claim_id = claim_rows[i]
            claim = claim_rows[i + 1]
            pillar = claim_rows[i + 2]

            if re.fullmatch(r'GH-\d+', claim_id):
                segments.append(
                    f"{claim_id}: {claim} | Pillar: {pillar}"
                )

    for line in lines:
        line = line.strip()

        if not line:
            continue

        if line in ["Environmental metric",
                    "Selected ESG Claims for Verification"]:
            flush_paragraph()
            segments.append(line)

            if line == "Environmental metric":
                mode = "metrics"
            else:
                mode = "claims"

            continue

        if mode == "metrics":
            if line == "Social Performance":
                add_metrics()
                metric_rows = []
                mode = None
            else:
                metric_rows.append(line)
                continue

        if mode == "claims":
            if line == "Notes on Interpretation":
                add_claims()
                claim_rows = []
                mode = None
            elif line in ["Claim ID", "Submitted claim", "Submitted pillar"]:
                continue
            else:
                claim_rows.append(line)
                continue

        if line in HEADINGS or line.startswith("Page "):
            flush_paragraph()
            segments.append(line)
            continue

        if line == "GREENHORIZON FOODS LTD.":
            flush_paragraph()
            segments.append(line)
            continue

        if line == "Sustainability Performance Report":
            flush_paragraph()
            segments.append(line)
            continue

        if line.startswith("Reporting Period:"):
            flush_paragraph()
            segments.append(line)
            continue

        paragraph.append(line)

    flush_paragraph()

    if mode == "metrics":
        add_metrics()

    if mode == "claims":
        add_claims()

    return segments


def preprocess_text(text):
    cleaned_text = clean_text(text)
    sentences = split_into_sentences(cleaned_text)

    return cleaned_text, sentences