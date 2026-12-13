import pandas as pd                # reads and cleans tables
import matplotlib.pyplot as plt    # draws charts

# Read the CSV into a "DataFrame" (a table you can filter and count)
df = pd.read_csv("results.csv")

print(df.shape)                    # (number of rows, number of columns)
print(df[["package", "category", "scorecard_score", "weakest_dep_score","weakest_dep_name"]])


# Drop rows where either score is empty (no dependencies, or no score found)
plot_df = df.dropna(subset=["scorecard_score", "weakest_dep_score"])

for cat in plot_df["category"].unique(): 
    subset = plot_df[plot_df["category"] == cat]  # only the rows for this category
    plt.scatter(
        subset["scorecard_score"], 
        subset["weakest_dep_score"], 

        label=cat,
    )
    for _, row in subset.iterrows():          # go through each package in this category
        plt.annotate(
            row["package"],                   # the text to show
            (row["scorecard_score"], row["weakest_dep_score"]),   # where to put it
            fontsize=8,
            xytext=(4, 4),                    # nudge the text slightly off the dot
            textcoords="offset points",
        )
    

print(f"{len(plot_df)} of {len(df)} packages have both scores")



plt.plot([0, 10], [0, 10])               # the diagonal line
plt.xlabel("Scorecard score")
plt.ylabel("Weakest dependency score")
plt.title("Scorecard vs Weakest Dependency Score")
plt.legend()                             # shows which colour is which category
plt.savefig("chart.png", dpi=150, bbox_inches="tight")
plt.show()


# True when the weakest dependency scores lower than the package itself
hidden_risk = plot_df["weakest_dep_score"] < plot_df["scorecard_score"]
print(f"{hidden_risk.sum()} of {len(plot_df)} packages depend on something weaker than themselves")

print(df["weakest_dep_name"].value_counts())

well_scored = plot_df[plot_df["scorecard_score"] >= 7]                    # packages scoring 7+
gap = well_scored["scorecard_score"] - well_scored["weakest_dep_score"]   # how far the weakest part is below
print(f"{(gap >= 1).sum()} of {len(well_scored)} well-scored packages have a dependency 1+ point lower")