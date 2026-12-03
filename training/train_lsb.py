"""Train and evaluate a lightweight detector on category-separated covers.

Run with the bundled Python + NumPy + Pillow. Dataset: Caltech-101 archive.
Each source photo is split before synthetic variants are created; all members
of an image category stay in one split. Metrics are for this synthetic task.
"""
import hashlib
import io
import json
import random
import sys
import tarfile
import zipfile
from pathlib import Path

import numpy as np
from PIL import Image
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from backend.lsb_features import features
ARCHIVE = ROOT.parent / 'caltech-101.zip'
OUT = ROOT.parent / 'lsb-experiment'
EXPECTED_MD5 = '3138e1922a9193bfa496528edbbc45d0'
SEED = 42
MAX_PER_CATEGORY = 35
RATES = (0.005, 0.05, 0.5)


def transform(source, rate, seed):
    rgb = np.array(source, dtype=np.uint8, copy=True)
    red = rgb.reshape(-1, 3)[:, 0]
    n = max(96, min(len(red), int(len(red) * rate)))
    random_bits = np.random.default_rng(seed).integers(0, 2, size=n, dtype=np.uint8)
    red[:n] = (red[:n] & 254) | random_bits
    return rgb


def fit(x, y):
    mean, std = x.mean(axis=0), x.std(axis=0)
    std = np.maximum(std, 1e-5)
    z = np.clip((x - mean) / std, -8, 8)
    z = np.column_stack((z, np.ones(len(z))))
    weights = np.zeros(z.shape[1])
    # Inverse-frequency weighting: clean and stego each contribute 50%.
    class_weight = np.where(y == 0, 0.5 / np.sum(y == 0), 0.5 / np.sum(y == 1))
    for _ in range(700):
        logits = np.clip(z @ weights, -30, 30)
        pred = 1 / (1 + np.exp(-logits))
        grad = z.T @ ((pred - y) * class_weight)
        grad[:-1] += 0.03 * weights[:-1]
        weights -= 0.15 * grad
    return mean, std, weights


def predict(x, params):
    mean, std, weights = params
    z = np.clip((x - mean) / std, -8, 8)
    return 1 / (1 + np.exp(-np.clip(z @ weights[:-1] + weights[-1], -30, 30)))


def metrics(y, score, threshold):
    p = score >= threshold
    tn = int(np.sum((y == 0) & ~p)); fp = int(np.sum((y == 0) & p))
    fn = int(np.sum((y == 1) & ~p)); tp = int(np.sum((y == 1) & p))
    return {'tn': tn, 'fp': fp, 'fn': fn, 'tp': tp,
            'specificity': tn / (tn + fp), 'recall': tp / (tp + fn),
            'balanced_accuracy': 0.5 * (tn / (tn + fp) + tp / (tp + fn))}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    md5 = hashlib.md5(ARCHIVE.read_bytes()).hexdigest()
    if md5 != EXPECTED_MD5:
        raise RuntimeError('Dataset checksum mismatch: ' + md5)
    print('Dataset checksum verified', flush=True)
    with zipfile.ZipFile(ARCHIVE) as archive:
        compressed = archive.read('caltech-101/101_ObjectCategories.tar.gz')
    records = {}
    with tarfile.open(fileobj=io.BytesIO(compressed), mode='r:gz') as tar:
        for item in tar:
            parts = item.name.split('/')
            if item.isfile() and item.name.lower().endswith('.jpg') and len(parts) >= 3:
                category = parts[-2]
                if category in ('Faces_easy', 'BACKGROUND_Google'):
                    continue
                records.setdefault(category, []).append((item.name, tar.extractfile(item).read()))
    categories = sorted(records)
    random.Random(SEED).shuffle(categories)
    splits = {'train': categories[:70], 'validation': categories[70:85], 'test': categories[85:]}
    print('Categories:', {k: len(v) for k, v in splits.items()}, flush=True)
    collected = {}
    seen_hash = set()
    for split, groups in splits.items():
        x, y, rates, paths = [], [], [], []
        for group in groups:
            entries = sorted(records[group])
            random.Random(SEED + sum(map(ord, group))).shuffle(entries)
            count = 0
            for name, raw in entries:
                if count >= MAX_PER_CATEGORY:
                    break
                try:
                    with Image.open(io.BytesIO(raw)) as source:
                        image = np.asarray(source.convert('RGB'))
                except (OSError, ValueError):
                    continue
                if image.shape[0] * image.shape[1] < 4096:
                    continue
                digest = hashlib.sha256(image.tobytes()).hexdigest()
                if digest in seen_hash:
                    continue
                seen_hash.add(digest); count += 1
                x.append(features(image)); y.append(0); rates.append(0); paths.append(name)
                for rate_index, rate in enumerate(RATES):
                    seed = int.from_bytes(hashlib.sha256((name + str(rate_index)).encode()).digest()[:8], 'big')
                    x.append(features(transform(image, rate, seed))); y.append(1); rates.append(rate); paths.append(name)
            print(f'{split}: {group}: {count} covers', flush=True)
        collected[split] = (np.asarray(x), np.asarray(y), np.asarray(rates), paths)
    train_x, train_y, _, _ = collected['train']
    params = fit(train_x, train_y)
    vx, vy, vr, _ = collected['validation']
    vs = predict(vx, params)
    # Choose threshold on validation only, targeting at most 5% clean false alarms.
    threshold = float(np.quantile(vs[vy == 0], 0.95, method='higher'))
    tx, ty, tr, _ = collected['test']; ts = predict(tx, params)
    report = {'dataset': 'Caltech-101', 'dataset_md5': md5, 'seed': SEED,
              'split_categories': splits, 'threshold': threshold,
              'threshold_rule': '95th percentile of validation clean scores',
              'counts': {k: {'covers': len(v[1]) // 4, 'samples': len(v[1])} for k,v in collected.items()},
              'validation': metrics(vy, vs, threshold), 'test': metrics(ty, ts, threshold),
              'test_by_payload': {str(r): metrics(ty[(tr == 0) | (tr == r)], ts[(tr == 0) | (tr == r)], threshold) for r in RATES},
              'scope': 'Synthetic sequential red-channel LSB replacement, JPEG source decoded to RGB; category-held-out test. Not general steganalysis.'}
    mean, std, weights = params
    (OUT / 'lsb_model.json').write_text(json.dumps({'mean':mean.tolist(),'std':std.tolist(),'weights':weights.tolist(),'threshold':threshold}), encoding='utf-8')
    (OUT / 'report.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    print(json.dumps(report, indent=2), flush=True)


if __name__ == '__main__':
    main()
