import re
import requests


def get_pypi_data(package_name):  #Code snippet to fetch package details from PyPI
    """Fetch a package's details from PyPI (the Python package index)."""
    url = f"https://pypi.org/pypi/{package_name}/json"
    response = requests.get(url, timeout=30)
    response.raise_for_status()
    return response.json()


def find_github_repo(data):
    """Find the GitHub (owner, repo) in the package's listed links."""
    info = data["info"]
    links = list((info.get("project_urls") or {}).values())  #It is a list that contains project urls inside info dictionary.
    links.append(info.get("home_page") or "")    # here, we add home_page information in the existing list of links. 

    for link in links:        #loops over each link in the list. 
        if "github.com/" in link:
            # "https://github.com/psf/requests/" -> ["psf", "requests"]
            parts = link.split("github.com/")[1].strip("/").split("/")
            if len(parts) >= 2:
                # removesuffix drops a trailing ".git" if present
                return parts[0], parts[1].removesuffix(".git")
    return None                                              # no GitHub link found = missing data


def get_dependencies(data):
    """List the package's direct dependencies (names only)."""
    names = []
    for dep in data["info"].get("requires_dist") or []:
        if "extra ==" in dep:          # skip optional add-ons; we want required ones
            continue
        # "urllib3<3,>=1.21.1" -> "urllib3" (cut at the first version symbol)
        names.append(re.split(r"[ ;<>=!~(\[]", dep)[0])
    return names


if __name__ == "__main__":
    data = get_pypi_data("requests")
    print("Latest version:", data["info"]["version"])
    print("GitHub repo:", find_github_repo(data))
    print("Dependencies:", get_dependencies(data))