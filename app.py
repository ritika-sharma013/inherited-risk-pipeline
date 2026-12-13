import streamlit as st                  # turns Python into a web page
import requests                         # needed to catch network errors

# Borrow your work from pipeline.py (the "__main__" door keeps the loop from running)
from pipeline import analyse_package, save_cache, CACHE




def show(value):
    """Show 'n/a' instead of None when a score is missing."""
    return "n/a" if value is None else value


st.title("Inherited risk checker")
st.write("Type a PyPI package name to see its Scorecard score and its weakest dependency.")

name = st.text_input("Package name", placeholder="e.g. flask")   # the text box

if st.button("Check") and name:                                  # runs only when clicked
    with st.spinner("Looking it up... this can take a minute for big packages"):
        try:
            row = analyse_package(name.strip().lower())          # your function, unchanged
            save_cache(CACHE)                                    # remember the answers for next time
        except requests.RequestException:
            st.error(f"Could not check '{name}'. Is the name exactly as it is on PyPI?")
            st.stop()                                            # stop here, show nothing more

    st.subheader(f"{row['package']} {row['version']}")

    col1, col2, col3 = st.columns(3)                             # three boxes side by side
    col1.metric("Own score", show(row["scorecard_score"]))
    col2.metric("Weakest dependency", show(row["weakest_dep_score"]))
    col3.metric("Known vulnerabilities", row["num_vulns"])

    st.write(f"GitHub repo: {row['github_repo'] or 'not found'}")
    st.write(f"Weakest dependency: {row['weakest_dep_name'] or 'n/a'}")
    st.write(f"Dependencies checked: {row['num_dependencies']}")