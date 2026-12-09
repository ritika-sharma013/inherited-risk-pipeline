import requests

OSV_API = "https://api.osv.dev/v1/query"


def get_vulns(package_name, version):
    """Ask OSV: does this exact package version have known vulnerabilities?"""
    payload = {
        "package": {"name": package_name, "ecosystem": "PyPI"},  # PyPI = Python packages
        "version": version,                                      # check this version only
    }
    response = requests.post(OSV_API, json=payload, timeout=30)  # POST sends our question
    response.raise_for_status()
    return response.json().get("vulns", [])                      # empty list = none known


if __name__ == "__main__":
    vulns = get_vulns("jinja2", "2.4.1")          # an old version, so it should have some
    print("Known vulnerabilities:", len(vulns))
    for v in vulns[:5]:                           # show just the first 5
        print(v["id"], "-", v.get("summary", "no summary"))