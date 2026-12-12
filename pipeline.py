import csv       # built into Python: writes spreadsheet-style CSV files
from datetime import datetime
import sys
import time      # built into Python: lets us pause between requests
import requests  # needed here only to catch network errors
import json 
import os 

# Borrow the functions from your Day 1 and Day 2 files.
# This works without running their test code at the bottom, thanks to
# the  if __name__ == "__main__":  check in each file.
from pypi_lookup import get_pypi_data, find_github_repo, get_dependencies
from scorecard_fetch import get_scorecard
from osv_check import get_vulns

# The 5 packages we'll study (this is your "sample")
# category -> list of package names
PACKAGES_BY_CATEGORY = {
    "web": ["requests", "flask", "django", "fastapi", "aiohttp", "httpx"],
    "data": ["numpy", "pandas", "scipy", "matplotlib", "scikit-learn"],
    "dev tools": ["pytest", "click", "rich", "black", "pydantic", "jinja2"],
    "utilities": ["six", "python-dateutil", "pyyaml", "tqdm", "certifi", "idna", "packaging", "attrs"],
}


def get_dep_score(dep):
    """Return a dependency's Scorecard score, using the cache when possible."""
    key = dep.lower()                     # "Certifi" and "certifi" are the same package

    if key in CACHE:                      # already on a sticky note?
        return CACHE[key]                 # use it: no internet needed

    # Not in the cache: do the slow lookup
    score = None
    dep_data = get_pypi_data(dep)                 # ask PyPI
    dep_repo = find_github_repo(dep_data)         # find the GitHub repo
    if dep_repo is not None:
        dep_owner, dep_repo_name = dep_repo
        dep_scorecard = get_scorecard(dep_owner, dep_repo_name)
        if dep_scorecard is not None:
            score = dep_scorecard["score"]

    CACHE[key] = score                    # write the sticky note (even if it is None)
    time.sleep(0.5)                       # pause only when we really used the internet
    return score

def save_csv(rows, filename="results.csv"):
    """Write a list of dictionaries to a CSV file (opens in Excel)."""
    # newline="" stops Windows from adding blank lines between rows
    with open(filename, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())  # column names come from the dict keys
        writer.writeheader()       # first line: package,version,github_repo,...
        writer.writerows(rows)     # one line per package

CACHE_FILE = "cache.json"       # the "sticky notes" file


def load_cache():
    """Read the saved cache from disk. If there is none yet, start empty."""
    if os.path.exists(CACHE_FILE):                        # does the file exist?
        with open(CACHE_FILE, "r", encoding="utf-8") as f:
            return json.load(f)                           # turn the file text into a dictionary
    return {}                                             # first run: empty cache


def save_cache(cache):
    """Write the cache dictionary to disk so the next run can reuse it."""
    with open(CACHE_FILE, "w", encoding="utf-8") as f:
        json.dump(cache, f, indent=2)                     # indent=2 makes the file readable

CACHE = load_cache() 

def analyse_package(name):
    """Run one package through PyPI -> Scorecard -> OSV and return one row."""
    

    # 1. PyPI: get the package's details
    data = get_pypi_data(name)
    version = data["info"]["version"]   # latest version, e.g. "2.32.3"
    repo = find_github_repo(data)  
    deps = get_dependencies(data)       # ("psf", "requests") or None

   
       # 2b. Check each dependency's Scorecard score
    dep_scores = []                         # collects the scores we manage to find

    for dep in deps:
        result = get_dep_score(dep)        # uses the cache when possible
        if result is not None:
            dep_scores.append(result)
        try:
            dep_data = get_pypi_data(dep)           # PyPI details of the dependency
            dep_repo = find_github_repo(dep_data)   # ("owner", "repo") or None

            if dep_repo is not None:
                dep_owner, dep_repo_name = dep_repo  # unpack the dependency's OWN pair
                dep_scorecard = get_scorecard(dep_owner, dep_repo_name)

                if dep_scorecard is not None:
                    dep_scores.append(dep_scorecard["score"])   # keep the score
        except requests.RequestException:
            pass                            # skip this dependency if the lookup fails

        save_cache(CACHE)

                         
    # lowest score among dependencies; None if we found no scores at all
    weakest_dep_score = min(dep_scores) if dep_scores else None         



    # 2. Scorecard: only possible if we found a GitHub repo
    score = None                        # start as "unknown"
    if repo is not None:
        owner, repo_name = repo         # unpack the pair into two variables
        scorecard = get_scorecard(owner, repo_name)
        if scorecard is not None:       # None means Scorecard never scanned it
            score = scorecard["score"]

    # 3. OSV: any known vulnerabilities in this version?
    vulns = get_vulns(name, version)

    # 4. Pack everything into one dictionary = one row of the CSV
    return {
        "package": name,
        "version": version,
        "github_repo": f"{repo[0]}/{repo[1]}" if repo else "",  # "psf/requests" or empty
        "scorecard_score": score,
        "num_dependencies": len(deps),
        "dependencies": ";".join(deps),   # turn the list into one text cell: "a;b;c"
        "num_vulns": len(vulns),
        "missing_data": score is None,    # True if we couldn't get a score
        "weakest_dep_score": weakest_dep_score,
    }

if __name__ == "__main__":
       if len(sys.argv) > 1:
        # names typed in the terminal: we don't know their category
        packages_to_run = [("custom", name) for name in sys.argv[1:]]
        stamp = datetime.now().strftime("%Y-%m-%d_%H%M")
        output_file = f"custom_results_{stamp}.csv"
       else:
        packages_to_run = []                                  # start with an empty list
        for category, names in PACKAGES_BY_CATEGORY.items():  # go through each category
            for name in names:                                # then each package in it
                packages_to_run.append((category, name))      # store the pair
        output_file = "results.csv"

       rows = []

for category, name in packages_to_run:      # each item is a (category, name) pair
        print(f"Analysing {name}...")
        try:
            row = analyse_package(name)
            row["category"] = category          # add the new column to this row
            rows.append(row)
        except requests.RequestException as e:
            print(f"  FAILED: {e}")

        time.sleep(1)

if rows:
        save_csv(rows, output_file)
        print(f"\nSaved {len(rows)} rows to {output_file}")


