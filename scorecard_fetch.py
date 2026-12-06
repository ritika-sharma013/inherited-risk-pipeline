import requests  # lets Python call web APIs

# Base address of the Scorecard API (all GitHub projects live under this path)
SCORECARD_API = "https://api.scorecard.dev/projects/github.com"


def get_scorecard(owner, repo):
    """Ask the Scorecard API for one GitHub project's results."""
    url = f"{SCORECARD_API}/{owner}/{repo}"        # e.g. .../psf/requests
    response = requests.get(url, timeout=30)       # send the request; give up after 30s

    if response.status_code == 404:                # 404 = Scorecard has no data for this repo
        return None                                # we return None so the caller can handle it

    response.raise_for_status()                    # any other error (500, etc.) stops the program
    return response.json()                         # convert the JSON text into a Python dict


if __name__ == "__main__":                         # runs only when you execute this file directly
    data = get_scorecard("psf", "requests")

    if data is None:
        print("No Scorecard data for this repo")
    else:
        print("Overall score:", data["score"])     # the 0-10 overall number
        for check in data["checks"]:               # loop over each individual test
            # :<22 -> used for alignment. <22 adds 22 character spaces so the columns line up nicely 
            print(f'{check["name"]:<22} {check["score"]}')