import seaborn as sns
import matplotlib.pyplot as plt

# Sample Data
tips = sns.load_dataset('tips')

# Create a FacetGrid
g = sns.FacetGrid(tips, col="time", hue="smoker")
g.map(sns.histplot, "total_bill")
g.add_legend()
print(plt.axes.get_legend_handles_labels())
# Add Legend Manually


plt.show()