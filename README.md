# Inherited Risk Pipeline - 

**Does a well-scored open-source package still depend on weak ones?**

We use many built-in software tools/packages in our day to day life in order to make our own projects. But have you ever wondered how much safe are these packages?.Your project might look safe but it uses dependencies & packages. Are those safe too ? Hence, I built an application which takes a PyPI package name, finds its GitHub repo, reads its OpenSSF Scorecard score, scores its direct dependencies the same way, checks OSV for known vulnerabilities, and tells you which dependency is the weakest link.

**Live app:** [https://inherited-risk-pipelinegit-twklalwf8amghvhc26chzz.streamlit.app/](https://inherited-risk-pipelinegit-twklalwf8amghvhc26chzz.streamlit.app/)

![Scorecard vs weakest dependency score](chart.png)

## Why I made this

OpenSSF Scorecard rates a repository on its own security habits, like branch protection, signed releases and dependency pinning. It doesn't look at what that repo depends on. A package can score well and still pull in code from projects with much weaker practices.

Think of a restaurant with a spotless kitchen that buys vegetables from a dirty farm. Scorecard inspects the kitchen. I wanted to inspect the farms too.

## What it does

1. **Resolves the package.** The PyPI JSON API gives the latest version, the list of project links and `requires_dist` (the direct dependencies). I parse the GitHub owner and repo out of the project URLs. PyPI doesn't guarantee that field, so some packages come back with no repo.
2. **Scores the repo.** The Scorecard API returns an overall score from 0 to 10 plus individual checks. A check scored `-1` means "could not be measured", so I treat it as unknown, not as a failure.
3. **Scores each dependency.** For every direct dependency, the pipeline repeats the PyPI lookup and the Scorecard lookup, then keeps the lowest score together with the dependency's name.
4. **Checks for known vulnerabilities.** The OSV API is queried with the package name, the ecosystem (`PyPI`) and the exact version, so only vulnerabilities that affect that release are counted.
5. **Writes one row per package** to `results.csv`, which `make_chart.py` turns into a scatter plot.

## Architecture

```mermaid
flowchart TD
    A["Package name<br/>(e.g. flask)"] --> B["pypi_lookup.py<br/>PyPI API"]
    B -->|"GitHub owner/repo"| C["scorecard_fetch.py<br/>Scorecard API"]
    B -->|"name + version"| G["osv_check.py<br/>OSV API"]
    B -->|"dependency names"| D{"In cache.json?"}
    D -->|yes| F["Dependency scores"]
    D -->|no| E["For each dependency:<br/>PyPI, repo, Scorecard"]
    E -->|"save answer"| F
    C --> H["pipeline.py<br/>one row per package"]
    G --> H
    F -->|"lowest score + name"| H
    H --> I[("results.csv")]
    I --> J["make_chart.py"]
    J --> K[/"chart.png"/]
    H --> L["app.py<br/>Streamlit UI"]
```

`pipeline.py` is the orchestrator. `analyse_package(name)` runs the whole chain for one package and returns a dictionary. The batch run, the chart script and the Streamlit app all call that same function.

| File | Job |
|---|---|
| `pypi_lookup.py` | Fetches package metadata, extracts the GitHub repo and the dependency names |
| `scorecard_fetch.py` | Fetches a repo's Scorecard result, returns `None` on a 404 |
| `osv_check.py` | Queries OSV for vulnerabilities in one package version |
| `pipeline.py` | Orchestrates the lookups, caches dependency scores, writes the CSV |
| `make_chart.py` | Reads the CSV with pandas and draws the chart with matplotlib |
| `app.py` | Streamlit front end around `analyse_package` |

## Design decisions

- **Cache dependency lookups.** Many packages share dependencies (`colorama`, `idna` and `certifi` show up in several places). Each answer is stored in `cache.json`, keyed by package name, so a dependency is looked up once. Results that came back empty are cached too, using `None`, so a missing score isn't fetched again on every run.
- **Don't cache failures.** If a network call raises an error, nothing is written to the cache, so the next run tries again.
- **Missing data is counted, not hidden.** A package with no GitHub link, or a repo Scorecard hasn't scanned, gets an empty score and a `missing_data` flag.
- **One level deep.** Only direct dependencies are scored. A full dependency tree multiplies the number of requests and I wanted a result I could verify by hand first.
- **Latest version only.** Vulnerability checks use each package's newest release.
- **Rate limiting.** The code pauses between live requests so it doesn't hammer the public APIs.

## Sample

25 popular PyPI packages in four groups, so the sample isn't all one type of package:

| Category | Packages |
|---|---|
| web | requests, flask, django, fastapi, aiohttp, httpx |
| data | numpy, pandas, scipy, matplotlib, scikit-learn |
| dev tools | pytest, click, rich, black, pydantic, jinja2 |
| utilities | six, python-dateutil, pyyaml, tqdm, certifi, idna, packaging, attrs |

## Findings

From one run in December 2026. Scorecard scores change over time, so a rerun can differ.

- **14 of 25 packages** had both their own score and a dependency score, so only those could be plotted. The other 11 were left out: 6 had no dependency score, 3 had no score of their own and 2 had neither.
- **11 of those 14** depend on something that scores lower than they do.
- Using a stricter rule, **5 of the 8 packages that score 7 or higher** depend on something at least a full point lower: flask, matplotlib, scikit-learn, pytest and black.
- The biggest gaps: `scikit-learn` scores about 9.4 but its weakest dependency, `threadpoolctl`, scores about 5.1. `matplotlib` scores about 9.1 and its weakest dependency, `cycler`, about 4.6.
- The lowest dependency score in the sample is `async-timeout` (under `aiohttp`) at about 3.6.
- `colorama` is the weakest dependency for both `pytest` and `tqdm`. It's the only dependency that repeats as the weakest link in this sample.

One more thing I noticed: a single overall score can hide weak spots. When I ran Scorecard on `requests`, it scored 7.7 overall, yet two of its checks were at 0 and one couldn't be measured.

## Limitations

- **Small sample.** 25 packages is a prototype, not a statement about all of PyPI.
- **Direct dependencies only.** Transitive dependencies aren't scored.
- **Latest versions only.** Older releases, which are more likely to have known vulnerabilities, aren't checked.
- **Missing data is common.** Some packages list no GitHub repo on PyPI and Scorecard has no score for some repos. These cases are reported, not filled in.
- **A low Scorecard score is not a known flaw.** It means fewer recommended security practices, not that the package is exploitable.
- **"Lower than the package" can mean a tiny gap.** That's why I also report the stricter one-point rule.

## Run it locally

Requires Python 3.1 or newer.

```bash
git clone https://github.com/ritika-sharma013/inherited-risk-pipeline
cd inherited-risk-pipeline
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt

python pipeline.py               # full sample -> results.csv
python make_chart.py             # results.csv -> chart.png
python pipeline.py flask django  # specific packages -> timestamped CSV
streamlit run app.py             # the web app
```

The first full run takes a few minutes. After that, cached answers make reruns fast.

## Data sources and responsible use

All data is public: the [PyPI JSON API](https://docs.pypi.org/api/json/), the [OpenSSF Scorecard API](https://api.scorecard.dev) and [OSV](https://osv.dev). The project only reads vulnerabilities that are already published. It doesn't scan or test any software. The results describe patterns across packages and aren't meant to blame maintainers.

## How I built it

I started by reading the OpenSSF Scorecard documentation to understand what each check measures and what the scores mean, including why a check can come back as `-1`.

Then I went brute force. I opened the Scorecard API for `psf/requests` in the browser and read the raw JSON, then did the same with PyPI's JSON for the same package. That's where I found the gap the whole project depends on: Scorecard scores GitHub repos, but a PyPI package is only a name. The bridge is hidden in `project_urls`, and the dependencies are in `requires_dist`. I also found that Scorecard returns a 404 for repos it hasn't scanned, including my own, so missing data had to be part of the design.

Once I understood the raw responses, I automated one step at a time: one package, then five, then 25. Along the way I added a JSON cache after noticing that shared dependencies like `colorama` were being looked up again and again. I also added the weakest dependency's name to the output, because a score with no name behind it couldn't answer the shared weak points question. The last step was wrapping the pipeline in a Streamlit app and deploying it.

## What's next

- Score the full dependency tree, not just direct dependencies.
- Check older versions as well as the latest.
- Use a more careful sampling method, for example stratifying by how widely a package is used.
- Show a per-dependency breakdown in the app.
