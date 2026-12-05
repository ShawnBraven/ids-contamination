"""Render the website's ROC-AUC figure from the recorded mean-score table."""
import csv
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
DATASETS = [('original', 'CIC-IDS2017 · original'), ('corrected', 'CIC-IDS2017 · corrected'),
            ('cse2018', 'CSE-CIC-IDS2018 · sampled'), ('unsw', 'UNSW-NB15 · TTL removed')]
MODELS = [('autoencoder', 'Autoencoder', '#b84f2f'), ('lof', 'LOF', '#267759'),
          ('isolation_forest', 'Isolation Forest', '#3375ad'), ('kmeans', 'k-means', '#ad7900'),
          ('ocsvm', 'One-Class SVM', '#ac5486'), ('ecod', 'ECOD', '#526d28'), ('hbos', 'HBOS', '#7665ab')]

def main():
    with (ROOT / 'results/tables/summary_mean.csv').open() as f:
        rows = list(csv.DictReader(f))
    fig, axes = plt.subplots(2, 2, figsize=(12, 8), layout='constrained')
    for ax, (dataset, title) in zip(axes.flat, DATASETS):
        for model, label, color in MODELS:
            subset = sorted((r for r in rows if r['dataset'] == dataset and r['model'] == model),
                            key=lambda r: float(r['contamination']))
            if len(subset) != 8:
                raise ValueError(f'Expected eight levels for {dataset}/{model}; got {len(subset)}')
            ax.plot(range(8), [float(r['roc_auc']) for r in subset], label=label, color=color,
                    marker='o', markersize=3, linewidth=1.7)
        ax.axhline(.5, color='#777777', linestyle='--', linewidth=.8)
        ax.set(title=title, ylim=(0, 1.04), ylabel='ROC-AUC', xlabel='Training contamination (%)')
        ax.set_xticks(range(8), ['0', '0.1', '0.25', '0.5', '1', '2', '5', '10'])
        ax.grid(alpha=.2)
        ax.spines[['top', 'right']].set_visible(False)
    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc='outside upper center', ncol=4, frameon=False)
    (ROOT / 'assets').mkdir(exist_ok=True)
    fig.savefig(ROOT / 'assets/roc_auc.png', dpi=160, facecolor='white')
    plt.close(fig)

if __name__ == '__main__':
    main()
