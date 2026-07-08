#!/usr/bin/env python3

import csv
import os
import sys
import requests
from collections import defaultdict, Counter

API_BASE = os.environ.get("OCL_API_BASE", "https://api.openconceptlab.org").rstrip("/")
API_TOKEN = os.environ.get("AUTH_TOKEN") or os.environ.get("OCL_API_TOKEN")
ORG = os.environ.get("OCL_ORG", "intuvance")
COLLECTION = os.environ.get("OCL_COLLECTION", "EXPS")

if not API_TOKEN:
    print(
        "Error: Set the AUTH_TOKEN environment variable with your OCL API token.",
        file=sys.stderr,
    )
    sys.exit(1)

HEADERS = {
    "Accept": "application/json",
    "Authorization": f"Token {API_TOKEN}",
}

COLORS = {
    "reset": "\033[0m",
    "green": "\033[92m",
    "yellow": "\033[93m",
    "blue": "\033[94m",
    "cyan": "\033[96m",
    "red": "\033[91m",
    "magenta": "\033[95m",
}


def cprint(color, msg):
    print(f"{COLORS.get(color, '')}{msg}{COLORS['reset']}", file=sys.stderr)


def fetch_summary():
    url = f"{API_BASE}/orgs/{ORG}/collections/{COLLECTION}/summary/"
    cprint("cyan", f"Fetching collection summary: {url}")
    resp = requests.get(url, headers=HEADERS, timeout=60)
    resp.raise_for_status()
    return resp.json()


def fetch_all_concepts():
    url = f"{API_BASE}/orgs/{ORG}/collections/{COLLECTION}/HEAD/expansions/autoexpand-HEAD/concepts/"
    params = {
        "verbose": "true",
        "includeRetired": "1",
        "limit": "100",
    }
    concepts = []
    page = 0
    while url:
        page += 1
        cprint("blue", f"Fetching page {page}...")
        resp = requests.get(url, headers=HEADERS, params=params, timeout=60)
        resp.raise_for_status()
        data = resp.json()

        if isinstance(data, list):
            concepts.extend(data)
        elif isinstance(data, dict):
            results = data.get("results", data.get("concepts", []))
            concepts.extend(results)

        next_url = resp.headers.get("next")
        if next_url:
            url = next_url
            params = None
        else:
            url = None

    return concepts


def get_preferred_name(names, locale):
    for n in names:
        if n.get("locale") == locale and n.get("locale_preferred"):
            return n.get("name", "")
    for n in names:
        if n.get("locale") == locale:
            return n.get("name", "")
    return ""


def get_short_name(names, locale):
    for n in names:
        if (
            n.get("locale") == locale
            and n.get("name_type")
            and "SHORT" in str(n.get("name_type")).upper()
        ):
            return n.get("name", "")
    return ""


def get_description(descriptions, locale):
    for d in descriptions:
        if d.get("locale") == locale:
            return d.get("description", "")
    return ""


def concept_to_row(concept):
    uuid = concept.get("external_id", "") or concept.get("uuid", "")
    retired = concept.get("retired", False)
    void_retire = "Yes" if retired else ""
    concept_class = concept.get("concept_class", "Unknown")
    datatype = concept.get("datatype", "")
    names = concept.get("names", [])
    descriptions = concept.get("descriptions", [])
    extras = concept.get("extras", {})

    return {
        "Uuid": uuid,
        "Void/Retire": void_retire,
        "Fully specified name:en": get_preferred_name(names, "en"),
        "Fully specified name:fr": get_preferred_name(names, "fr"),
        "Fully specified name:es": get_preferred_name(names, "es"),
        "Short name:en": get_short_name(names, "en"),
        "Short name:fr": get_short_name(names, "fr"),
        "Short name:es": get_short_name(names, "es"),
        "Description:en": get_description(descriptions, "en"),
        "Description:fr": get_description(descriptions, "fr"),
        "Description:es": get_description(descriptions, "es"),
        "Data class": concept_class,
        "Data type": datatype,
        "Same as mappings": "",
        "Complex data handler": "",
        "Answers": "",
        "Members": "",
        "Allow decimals": "Yes" if extras.get("allow_decimal") else ("No" if extras.get("allow_decimal") is not None else ""),
        "Units": extras.get("units", ""),
        "Normal low": extras.get("low_normal", ""),
        "Normal high": extras.get("hi_normal", ""),
        "Absolute low": extras.get("low_absolute", ""),
        "Absolute high": extras.get("hi_absolute", ""),
        "_version:1": "",
        "_order:1000": "",
    }, concept_class


def sanitize_filename(name):
    return "".join(c if c.isalnum() or c in "-_ " else "_" for c in name).strip().replace(" ", "_").lower()


def main():
    summary = {}
    try:
        summary = fetch_summary()
    except requests.exceptions.HTTPError as e:
        cprint("yellow", f"Warning: Could not fetch summary ({e}), continuing without it.")
    except requests.exceptions.RequestException as e:
        cprint("yellow", f"Warning: Network error fetching summary ({e}), continuing without it.")

    locales = ["en", "fr", "es"]
    cprint("green", f"Locales: {', '.join(locales)}")

    concept_classes = list(summary.get("concept_classes", []))
    if not concept_classes:
        concept_classes = ["Unknown"]
    cprint("green", f"Concept classes: {len(concept_classes)}")

    datatypes = list(summary.get("datatypes", []))
    cprint("green", f"Datatypes: {len(datatypes)}")

    mappings_summary = summary.get("mappings", {})
    if mappings_summary:
        cprint("magenta", "Mappings found in summary")

    cprint("cyan", "Fetching all concepts from OCL...")
    try:
        concepts = fetch_all_concepts()
    except requests.exceptions.HTTPError as e:
        print(f"Failed to fetch concepts: {e}", file=sys.stderr)
        sys.exit(1)
    except requests.exceptions.RequestException as e:
        print(f"Network error: {e}", file=sys.stderr)
        sys.exit(1)

    if not concepts:
        cprint("yellow", "No concepts found.")
        sys.exit(0)

    cprint("green", f"Fetched {len(concepts)} concepts total.")

    class_counts = Counter()
    for concept in concepts:
        class_counts[concept.get("concept_class", "Unknown")] += 1

    cprint("cyan", "Data class distribution:")
    for cls, cnt in class_counts.most_common():
        cprint("reset", f"  {cls}: {cnt}")

    output_dir = os.path.join(os.getcwd(), "output")
    os.makedirs(output_dir, exist_ok=True)

    fieldnames = [
        "Uuid",
        "Void/Retire",
        "Fully specified name:en",
        "Fully specified name:fr",
        "Fully specified name:es",
        "Short name:en",
        "Short name:fr",
        "Short name:es",
        "Description:en",
        "Description:fr",
        "Description:es",
        "Data class",
        "Data type",
        "Same as mappings",
        "Complex data handler",
        "Answers",
        "Members",
        "Allow decimals",
        "Units",
        "Normal low",
        "Normal high",
        "Absolute low",
        "Absolute high",
        "_version:1",
        "_order:1000",
    ]

    writers = {}
    files = {}
    for cls in class_counts.keys():
        filename = f"{sanitize_filename(cls)}.csv"
        path = os.path.join(output_dir, filename)
        f = open(path, "w", newline="", encoding="utf-8")
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writers[cls] = writer
        files[cls] = f

    counts = defaultdict(int)
    for concept in concepts:
        row, concept_class = concept_to_row(concept)
        key = concept_class if concept_class in writers else "Unknown"
        writers[key].writerow(row)
        counts[key] += 1

    for f in files.values():
        f.close()

    cprint("cyan", "Concepts per file:")
    for key, cnt in sorted(counts.items(), key=lambda x: x[1], reverse=True):
        cprint("reset", f"  {sanitize_filename(key)}.csv: {cnt}")

    cprint("green", f"CSV files written to: {output_dir}")


if __name__ == "__main__":
    main()
