import pandas as pd
from matplotlib.ticker import MultipleLocator, MaxNLocator

import argparse
import matplotlib.pyplot as plt

parser = argparse.ArgumentParser()
parser.add_argument("chunks_csv", help="CSV containing year and work_name columns")
args = parser.parse_args()
data = pd.read_csv(args.chunks_csv)

# --- Ensure your year column is numeric ---
data["year"] = pd.to_numeric(data["year"], errors="coerce")

# --- Count unique works per year ---
works_per_year = (
    data.groupby("year")["work_name"]
        .nunique()  # counts unique works, not chunks
        .reset_index(name="num_works")
        .sort_values("year")
)

# --- Plot ---
fig, ax = plt.subplots()
ax.bar(works_per_year["year"], works_per_year["num_works"])

ax.set_xlabel("Year")
ax.set_ylabel("Number of Works")
ax.set_title("Number of Unique Works per Year")

# ✅ Force integer ticks on y-axis
ax.yaxis.set_major_locator(MaxNLocator(integer=True))
ax.xaxis.set_major_locator(MultipleLocator(1))   # tick every 1 year

plt.xticks(rotation=45)
plt.tight_layout()
plt.show()