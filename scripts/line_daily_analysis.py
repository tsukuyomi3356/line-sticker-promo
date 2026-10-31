"""Offline LINE promotion analysis. No login, Buffer calls, or estimated metrics.

Work saves observed screens to data/line-observations/YYYY-MM-DD.json, runs
this script, reviews evidence, then records applied changes in the daily request.
"""
import argparse
import json
from collections import defaultdict
from datetime import datetime
from pathlib import Path
from statistics import median

ACCOUNTS = {'threads': 'tsukuyomi3356', 'x': 'netasama5'}
BUCKETS = ((24, 48), (48, 72), (72, 168))


def timestamp(value):
    dt = datetime.fromisoformat(value.replace('Z', '+00:00'))
    if dt.tzinfo is None:
        raise ValueError('Timezone required')
    return dt


def number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and value >= 0


def analyse(day, snapshots):
    latest = {}
    missing = []
    sources = []
    for path, doc in snapshots:
        sources.append(str(path))
        for source in doc.get('sources', []):
            if source.get('status') != 'available':
                missing.append(source)
        for row in doc.get('posts', []):
            service = row.get('service')
            if service not in ACCOUNTS or row.get('account') != ACCOUNTS[service]:
                raise ValueError('Wrong LINE promotion account')
            if not row.get('post_url') or not row.get('source_url'):
                raise ValueError('Post and metric source URLs required')
            observed = timestamp(row['observed_at'])
            published = timestamp(row['published_at'])
            if observed < published:
                raise ValueError('Observation precedes publication')
            for field in ('views', 'likes', 'replies', 'reposts', 'bookmarks'):
                if row.get(field) is not None and not number(row[field]):
                    raise ValueError('Invalid measured metric')
            key = (service, row['post_url'])
            if key not in latest or observed > timestamp(latest[key]['observed_at']):
                latest[key] = row
    groups = defaultdict(list)
    for row in latest.values():
        # Compare each platform separately at comparable measured post ages.
        # Observation age never increases just because this script runs tomorrow.
        age = (timestamp(row['observed_at']) - timestamp(row['published_at'])).total_seconds()/3600
        bucket = next((f'{a}-{b}h' for a, b in BUCKETS if a <= age < b), None)
        if bucket is None or row.get('views') is None:
            continue
        for dimension in ('genre', 'copy_pattern', 'time_bucket'):
            if row.get(dimension):
                groups[(row['service'], bucket, dimension, row[dimension])].append(row)
    comparisons = defaultdict(list)
    summaries = []
    for (service, age, dimension, value), rows in sorted(groups.items()):
        item = {'service': service, 'age_bucket': age, 'dimension': dimension,
                'value': value, 'n': len(rows), 'median_views': median(r['views'] for r in rows),
                'evidence': [r['post_url'] for r in rows]}
        summaries.append(item)
        if len(rows) >= 5:
            comparisons[(service, age, dimension)].append(item)
    candidates = []
    for key, items in sorted(comparisons.items()):
        if len(items) < 2:
            continue
        best = max(items, key=lambda i: i['median_views'])
        rest = [i for i in items if i is not best]
        baseline = median(i['median_views'] for i in rest)
        if baseline > 0 and best['median_views'] >= baseline * 1.2:
            candidates.append({'service': key[0], 'dimension': key[2], 'value': best['value'],
                'age_bucket': key[1], 'evidence': best['evidence'],
                'baseline_median_views': baseline, 'candidate_median_views': best['median_views'],
                'interpretation': 'association_only_not_causal_or_sales_attribution'})
    # At most one change candidate per platform/day. Work chooses ONE existing
    # slot for an experiment; all sale/season/rotation/spacing rules still win.
    experiments = []
    for service in ('threads',):  # X history may be read, but never generates future experiments.
        choices = [c for c in candidates if c['service'] == service]
        if choices:
            experiments.append(dict(choices[0], max_changed_slots=1))
    return {'schema_version': 1, 'date': day, 'sources': sorted(set(sources)),
        'missing_sources': missing, 'measured_posts': len(latest), 'groups': summaries,
        'decision': 'small_experiment_candidates' if experiments else 'keep_baseline_insufficient_evidence',
        'experiments': experiments, 'daily_counts': {'threads': 10, 'x': 0},
        'sales_policy': 'Use observed LINE item revenue separately; never infer sales from revenue/52 or assign to an SNS post.',
        'external_policy': 'Optional structural inspiration only; no fabricated views, copied text/images, or assumed sales.',
        'applied_changes': []}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('date')
    parser.add_argument('--root', default='.')
    args = parser.parse_args()
    datetime.strptime(args.date, '%Y-%m-%d')
    root = Path(args.root)
    docs = [(p.relative_to(root), json.loads(p.read_text()))
            for p in sorted((root/'data/line-observations').glob('????-??-??.json'))
            if p.stem <= args.date]
    result = analyse(args.date, docs)
    folder = root/'data/line-optimization'
    folder.mkdir(parents=True, exist_ok=True)
    for name in (args.date, 'latest'):
        (folder/(name+'.json')).write_text(json.dumps(result, ensure_ascii=False, indent=2)+'\n')
    print(json.dumps({'date': args.date, 'decision': result['decision'],
                      'measured_posts': result['measured_posts'],
                      'experiment_candidates': len(result['experiments'])}))


if __name__ == '__main__':
    main()
