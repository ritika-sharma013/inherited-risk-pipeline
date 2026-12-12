import csv       # built into Python: writes spreadsheet-style CSV files
import sys
import time      # built into Python: lets us pause between requests
import requests  # needed here only to catch network errors

# Borrow the functions from your Day 1 and Day 2 files.
# This works without running their test code at the bottom, thanks to
# the  if __name__ == "__main__":  check in each file.
from pypi_lookup import get_pypi_data, find_github_repo, get_dependencies
from scorecard_fetch import get_scorecard
from osv_check import get_vulns

# The 5 packages we'll study (this is your "sample")
PACKAGES = ["requests", "flask", "numpy", "six", "click"]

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

        time.sleep(0.5)                     # short pause so we don't flood the APIs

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

def save_csv(rows, filename="results.csv"):
    """Write a list of dictionaries to a CSV file (opens in Excel)."""
    # newline="" stops Windows from adding blank lines between rows
    with open(filename, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())  # column names come from the dict keys
        writer.writeheader()       # first line: package,version,github_repo,...
        writer.writerows(rows)     # one line per package

if __name__ == "__main__":
    if len(sys.argv) > 1:
        packages_to_run = sys.argv[1:]       # names typed after "python pipeline.py"
        output_file = "custom_results.csv"
    else:
        packages_to_run = PACKAGES           # nothing typed: use the default list
        output_file = "results.csv"

    rows = []

    for name in packages_to_run:
        print(f"Analysing {name}...")
        try:
            row = analyse_package(name)
            rows.append(row)
            print(f"  repo={row['github_repo']}  score={row['scorecard_score']}  "
                  f"weakest_dep={row['weakest_dep_score']}  vulns={row['num_vulns']}")
        except requests.RequestException as e:
            print(f"  FAILED: {e}")

        time.sleep(1)

    if rows:
        save_csv(rows, output_file)
        print(f"\nSaved {len(rows)} rows to {output_file}")