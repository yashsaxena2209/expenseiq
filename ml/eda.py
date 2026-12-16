"""Exploratory data analysis of the synthetic dataset and its features (T26).

Run from ml/ with the ML environment:
    .venv/Scripts/python eda.py          (Windows)   |   .venv/bin/python eda.py

Writes figures to docs/figures/eda/ and the numbers quoted in docs/anomaly-detection.md
to ml/data/eda_summary.json (regenerated each run, not committed).
"""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use('Agg')
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.colors import LinearSegmentedColormap  # noqa: E402

from preprocessing.dataset import DATA_DIR, ML_DIR, build_feature_table, load_raw, split_by_time  # noqa: E402
from preprocessing.features import FEATURE_NAMES  # noqa: E402

FIG_DIR = ML_DIR.parent / 'docs' / 'figures' / 'eda'

# Reference dataviz palette, light mode (validated): slot 1 blue, slot 2 orange; diverging blue <-> red.
BLUE, ORANGE, RED, MID = '#257de0', '#f47230', '#ec4647', '#efefef'
INK, INK_2, GRID = '#191919', '#666666', '#e6e6e6'

plt.rcParams.update({
    'figure.facecolor': 'white', 'axes.facecolor': 'white', 'savefig.facecolor': 'white',
    'axes.edgecolor': '#cccccc', 'axes.labelcolor': INK_2, 'axes.titlecolor': INK,
    'axes.titlesize': 11, 'axes.titleweight': 'bold', 'axes.labelsize': 9,
    'xtick.color': INK_2, 'ytick.color': INK_2, 'xtick.labelsize': 8, 'ytick.labelsize': 8,
    'axes.grid': True, 'grid.color': GRID, 'grid.linewidth': 0.8, 'axes.axisbelow': True,
    'axes.spines.top': False, 'axes.spines.right': False, 'legend.frameon': False, 'legend.fontsize': 8,
    'font.size': 9,
})


def save(fig, name):
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIG_DIR / name, dpi=144, bbox_inches='tight')
    plt.close(fig)


def inr(x):
    return f'₹{x:,.0f}'


def fig_amounts(raw):
    ordinary = raw[(raw['is_anomaly'] == 0) & (raw['event_type'] == '')]
    fig, ax = plt.subplots(figsize=(7, 3.2))
    bins = np.linspace(0, 5.5, 56)
    ax.hist(np.log10(ordinary['amount']), bins=bins, color=BLUE, edgecolor='white', linewidth=0.6)
    ticks = [1, 10, 100, 1_000, 10_000, 100_000]
    ax.set_xticks(np.log10(ticks), [inr(t) for t in ticks])
    ax.set_xlabel('Amount (log scale)')
    ax.set_ylabel('Expenses')
    ax.set_title('Ordinary expenses: amounts span four orders of magnitude', loc='left')
    ax.grid(axis='x', visible=False)
    save(fig, '01-amount-distribution.png')


def fig_categories(raw):
    ordinary = raw[(raw['is_anomaly'] == 0) & (raw['event_type'] == '')]
    stats = ordinary.groupby('category')['amount'].agg(['count', 'median']).sort_values('count')
    fig, (left, right) = plt.subplots(1, 2, figsize=(9, 3.8), sharey=True)
    left.barh(stats.index, stats['count'], color=BLUE, height=0.6)
    left.set_title('Expenses per category', loc='left')
    left.set_xlabel('Expenses')
    for y, v in enumerate(stats['count']):
        left.text(v, y, f' {v:,}', va='center', fontsize=7, color=INK_2)
    right.barh(stats.index, stats['median'], color=BLUE, height=0.6)
    right.set_xscale('log')
    right.set_title('Median amount (log scale)', loc='left')
    right.set_xlabel('INR')
    for y, v in enumerate(stats['median']):
        right.text(v, y, f' {inr(v)}', va='center', fontsize=7, color=INK_2)
    for ax in (left, right):
        ax.grid(axis='y', visible=False)
        ax.margins(x=0.18)
    save(fig, '02-categories.png')
    return stats


def fig_months(raw):
    monthly = raw.groupby(raw['spent_on'].dt.to_period('M')).agg(
        expenses=('amount', 'size'), spend=('amount', 'sum'))
    labels = [p.strftime('%b %y') for p in monthly.index]
    fig, (top, bottom) = plt.subplots(2, 1, figsize=(8, 4.6), sharex=True)
    top.bar(labels, monthly['expenses'], color=BLUE, width=0.6)
    top.set_title('Expenses per month', loc='left')
    bottom.bar(labels, monthly['spend'] / 1e5, color=BLUE, width=0.6)
    bottom.set_title('Total spend per month (₹ lakh)', loc='left')
    for ax in (top, bottom):
        ax.grid(axis='x', visible=False)
    save(fig, '03-monthly-volume.png')
    return monthly


def fig_users(raw):
    per_user = raw.groupby('user_id').agg(expenses=('amount', 'size'), median_amount=('amount', 'median'),
                                          monthly_spend=('amount', lambda s: s.sum() / 12))
    fig, (left, right) = plt.subplots(1, 2, figsize=(9, 3.2))
    left.hist(per_user['expenses'], bins=25, color=BLUE, edgecolor='white', linewidth=0.6)
    left.set_title('Expenses per user (12 months)', loc='left')
    left.set_xlabel('Expenses')
    left.set_ylabel('Users')
    right.hist(np.log10(per_user['monthly_spend']), bins=25, color=BLUE, edgecolor='white', linewidth=0.6)
    ticks = [10_000, 20_000, 50_000, 100_000, 200_000]
    right.set_xticks(np.log10(ticks), [inr(t) for t in ticks])
    right.set_title('Average monthly spend per user (log scale)', loc='left')
    right.set_xlabel('INR per month')
    for ax in (left, right):
        ax.grid(axis='x', visible=False)
    save(fig, '04-users.png')
    return per_user


def fig_features(scorable):
    normal = scorable[(scorable['is_anomaly'] == 0)]
    anomalous = scorable[scorable['is_anomaly'] == 1]
    fig, axes = plt.subplots(3, 3, figsize=(10, 7.5))
    for ax, name in zip(axes.flat, FEATURE_NAMES):
        values = scorable[name]
        lo, hi = np.nanpercentile(values, [0.5, 99.9])
        if name.startswith('same_day'):
            bins = np.arange(-0.5, min(hi, 8) + 1.5, 1)
        else:
            bins = np.linspace(lo, hi, 40)
        ax.hist(normal[name].clip(bins[0], bins[-1]), bins=bins, density=True, color=BLUE, alpha=0.55,
                label='Normal (incl. legitimate large)')
        ax.hist(anomalous[name].clip(bins[0], bins[-1]), bins=bins, density=True, histtype='step',
                color=ORANGE, linewidth=2, label='Injected anomaly')
        ax.set_title(name, loc='left', fontsize=9)
        ax.set_yticks([])
        ax.grid(visible=False)
    axes.flat[0].legend(loc='upper left', bbox_to_anchor=(0, 1.42), ncol=2)
    fig.suptitle('Feature distributions, normal vs injected anomaly (density; outer 0.1% folded into edge bins)', x=0.02, ha='left',
                 fontweight='bold', y=1.02)
    fig.tight_layout()
    save(fig, '05-feature-distributions.png')


def fig_correlation(scorable):
    corr = scorable[list(FEATURE_NAMES)].corr(method='spearman')
    cmap = LinearSegmentedColormap.from_list('div', [BLUE, MID, RED])
    fig, ax = plt.subplots(figsize=(7, 6))
    ax.imshow(corr.values, cmap=cmap, vmin=-1, vmax=1)
    ax.set_xticks(range(len(FEATURE_NAMES)), FEATURE_NAMES, rotation=45, ha='right')
    ax.set_yticks(range(len(FEATURE_NAMES)), FEATURE_NAMES)
    ax.grid(visible=False)
    for i in range(len(FEATURE_NAMES)):
        for j in range(len(FEATURE_NAMES)):
            v = corr.values[i, j]
            ax.text(j, i, f'{v:.2f}', ha='center', va='center', fontsize=7,
                    color='white' if abs(v) > 0.6 else INK)
    ax.set_title('Spearman correlation between features\n(blue negative, red positive)', loc='left')
    save(fig, '06-feature-correlation.png')
    return corr


def main():
    raw = load_raw()
    table = build_feature_table()
    scorable = table[table['scorable']]
    train, valid, test = split_by_time(table)

    fig_amounts(raw)
    categories = fig_categories(raw)
    monthly = fig_months(raw)
    per_user = fig_users(raw)
    fig_features(scorable)
    corr = fig_correlation(scorable)

    ordinary = raw[(raw['is_anomaly'] == 0) & (raw['event_type'] == '')]
    feature_medians = scorable.assign(
        group=np.where(scorable['is_anomaly'] == 1, scorable['anomaly_type'],
                       np.where(scorable['event_type'] != '', 'planned_large', 'normal'))
    ).groupby('group')[list(FEATURE_NAMES)].median().round(2)
    strong_pairs = [
        (a, b, round(float(corr.loc[a, b]), 2))
        for i, a in enumerate(FEATURE_NAMES) for b in FEATURE_NAMES[i + 1:]
        if abs(corr.loc[a, b]) >= 0.7
    ]
    summary = {
        'rows': len(raw), 'users': int(raw['user_id'].nunique()),
        'missing_values': {c: int(v) for c, v in raw.replace('', np.nan)[
            ['user_id', 'spent_on', 'created_at', 'category', 'amount', 'payment_method', 'description']
        ].isna().sum().items()},
        'exact_duplicate_rows': int(raw.duplicated(subset=['user_id', 'spent_on', 'category', 'amount',
                                                            'payment_method']).sum()),
        'exact_duplicate_rows_injected': int(raw[raw.duplicated(subset=['user_id', 'spent_on', 'category', 'amount',
                                                                         'payment_method'])]['is_anomaly'].sum()),
        'late_logged_share': round(float((raw['created_at'].str[:10] != raw['spent_on'].dt.strftime('%Y-%m-%d')).mean()), 3),
        'amount_ordinary': {k: round(float(v), 2) for k, v in ordinary['amount'].describe(
            percentiles=[0.5, 0.9, 0.99]).items()},
        'amount_skew_raw': round(float(ordinary['amount'].skew()), 1),
        'amount_skew_log': round(float(np.log(ordinary['amount']).skew()), 2),
        'categories': {c: {'count': int(r['count']), 'median': round(float(r['median']), 2)}
                       for c, r in categories.iterrows()},
        'payment_share': raw['payment_method'].value_counts(normalize=True).round(3).to_dict(),
        'expenses_per_month': {str(k): int(v) for k, v in monthly['expenses'].items()},
        'per_user_expenses': {k: round(float(v), 1) for k, v in per_user['expenses'].describe().items()},
        'per_user_monthly_spend': {k: round(float(v), 0) for k, v in per_user['monthly_spend'].describe().items()},
        'scorable_share': round(float(table['scorable'].mean()), 3),
        'unscorable_rows': int((~table['scorable']).sum()),
        'splits': {name: {'rows': len(df), 'anomalies': int(df['is_anomaly'].sum()),
                          'anomaly_rate': round(float(df['is_anomaly'].mean()), 4),
                          'planned_large': int((df['event_type'] != '').sum())}
                   for name, df in (('train', train), ('valid', valid), ('test', test))},
        'feature_nan_after_scoring': {n: int(scorable[n].isna().sum()) for n in FEATURE_NAMES},
        'feature_medians_by_group': feature_medians.to_dict(orient='index'),
        'strong_correlations': strong_pairs,
    }
    out = DATA_DIR / 'eda_summary.json'
    out.write_text(json.dumps(summary, indent=2, default=str))
    print(json.dumps(summary, indent=2, default=str))
    print(f'\nfigures: {FIG_DIR}\nsummary: {out}')


if __name__ == '__main__':
    main()
