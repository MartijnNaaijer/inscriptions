"""Phase 1: faithful baseline extraction of the inscriptions from etcbc/extrabiblical 0.2.

Reads the Text-Fabric data of etcbc/extrabiblical version 0.2, keeps the eight books that
contain inscriptions, and writes them unchanged to TSV:

* intermediate/words.tsv    one row per word: every word feature, the source node of each
                            object the word lies in, and its edges (functional_parent,
                            distributional_parent)
* intermediate/objects.tsv  one row per non-word object (book ... phrase_atom): its words,
                            every feature it has, and its edges (mother, functional_parent,
                            distributional_parent) as source node numbers
* intermediate/source.tsv   where the data came from (path, git commit, TF version)

Nothing is corrected here. Every later phase is compared against these files.

Usage:
    python programs/01_extract.py [path to extrabiblical/tf/0.2]
"""

import collections
import csv
import os
import subprocess
import sys

from tf.fabric import Fabric

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_SOURCE = os.path.join(os.path.dirname(ROOT), 'extrabiblical', 'tf', '0.2')
OUT = os.path.join(ROOT, 'intermediate')

INSCRIPTION_BOOKS = [
    'Kuntillet_Ajrud', 'Arad', 'Balaam', 'Ketef_Hinnom', 'Lachish',
    'Mesha_Stela', 'Mesad_Hashavyahu', 'Siloam',
]
EXPECTED_WORDS = 1803

# Object types from largest to smallest, as in the source.
OBJECT_TYPES = [
    'book', 'chapter', 'verse', 'half_verse', 'sentence', 'sentence_atom',
    'clause', 'clause_atom', 'phrase', 'phrase_atom', 'subphrase',
]
EDGES = ['mother', 'functional_parent', 'distributional_parent']


def git_commit(path):
    try:
        return subprocess.run(
            ['git', '-C', path, 'rev-parse', 'HEAD'],
            capture_output=True, text=True, check=True,
        ).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return ''


def fmt(value):
    """TSV value: None becomes empty, everything else str. Tabs and newlines must not occur."""
    if value is None:
        return ''
    value = str(value)
    if '\t' in value or '\n' in value:
        raise ValueError(f'tab or newline in value {value!r}')
    return value


def main():
    source = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else DEFAULT_SOURCE)
    os.makedirs(OUT, exist_ok=True)

    TF = Fabric(locations=source, silent='deep')
    api = TF.loadAll(silent='deep')
    F, Fs, E, Es, L, T = api.F, api.Fs, api.E, api.Es, api.L, api.T

    declared = sorted(
        f for f, obj in TF.features.items()
        if not obj.isEdge and not f.startswith('__') and f not in ('otype', 'otext')
    )
    # In 0.2, g_prs and g_prs_utf8 are config files without data: there is nothing to extract.
    node_features = [f for f in declared if Fs(f) is not None]
    without_data = [f for f in declared if Fs(f) is None]

    books = [b for b in F.otype.s('book') if Fs('book@en').v(b) in INSCRIPTION_BOOKS]
    found = sorted(Fs('book@en').v(b) for b in books)
    if found != sorted(INSCRIPTION_BOOKS):
        sys.exit(f'inscription books not found as expected: {found}')

    words = [w for b in books for w in L.d(b, 'word')]
    word_set = set(words)
    objects = sorted(
        {o for w in words for o in L.u(w) if F.otype.v(o) != 'word'},
        key=lambda o: (OBJECT_TYPES.index(F.otype.v(o)), o),
    )
    object_set = set(objects)

    # Features that have a value on at least one selected word / object.
    word_features = [f for f in node_features if any(Fs(f).v(w) is not None for w in words)]
    object_features = [f for f in node_features if any(Fs(f).v(o) is not None for o in objects)]

    outside = collections.Counter()

    # ---- words.tsv
    with open(os.path.join(OUT, 'words.tsv'), 'w', encoding='utf-8', newline='') as fh:
        out = csv.writer(fh, delimiter='\t', lineterminator='\n', quoting=csv.QUOTE_NONE,
                         escapechar=None)
        header = (['word', 'src_node'] + word_features + [f'in_{t}' for t in OBJECT_TYPES]
                  + EDGES)
        out.writerow(header)
        for i, w in enumerate(words, 1):
            ups = collections.defaultdict(list)
            for o in L.u(w):
                ups[F.otype.v(o)].append(o)
            row = [i, w] + [fmt(Fs(f).v(w)) for f in word_features]
            # subphrases can nest, so a word may lie in several; list them all.
            row += [','.join(str(o) for o in sorted(ups.get(t, []))) for t in OBJECT_TYPES]
            # words have functional_parent and distributional_parent edges in the source
            for e in EDGES:
                targets = sorted(Es(e).f(w) or [])
                for t in targets:
                    if t not in object_set and t not in word_set:
                        outside[e] += 1
                row.append(','.join(str(t) for t in targets))
            out.writerow(row)

    # ---- objects.tsv
    word_index = {w: i for i, w in enumerate(words, 1)}
    with open(os.path.join(OUT, 'objects.tsv'), 'w', encoding='utf-8', newline='') as fh:
        out = csv.writer(fh, delimiter='\t', lineterminator='\n', quoting=csv.QUOTE_NONE,
                         escapechar=None)
        out.writerow(['src_node', 'otype', 'words'] + object_features + EDGES)
        for o in objects:
            ws = [word_index[w] for w in L.d(o, 'word')]
            if not ws or any(w not in word_set for w in L.d(o, 'word')):
                sys.exit(f'object {o} ({F.otype.v(o)}) has words outside the selection')
            row = [o, F.otype.v(o), ranges(ws)] + [fmt(Fs(f).v(o)) for f in object_features]
            for e in EDGES:
                targets = sorted(Es(e).f(o) or [])
                for t in targets:
                    if t not in object_set and t not in word_set:
                        outside[e] += 1
                row.append(','.join(str(t) for t in targets))
            out.writerow(row)

    # ---- source.tsv
    with open(os.path.join(OUT, 'source.tsv'), 'w', encoding='utf-8', newline='') as fh:
        out = csv.writer(fh, delimiter='\t', lineterminator='\n')
        out.writerow(['key', 'value'])
        out.writerow(['dataset', 'etcbc/extrabiblical'])
        out.writerow(['tf_version', os.path.basename(source)])
        out.writerow(['git_commit', git_commit(source)])
        out.writerow(['books', ','.join(INSCRIPTION_BOOKS)])
        out.writerow(['features_without_data', ','.join(without_data)])

    # ---- checks and report
    problems = []
    if len(words) != EXPECTED_WORDS:
        problems.append(f'{len(words)} words, expected {EXPECTED_WORDS}')
    if outside:
        problems.append(f'edges pointing outside the selection: {dict(outside)}')

    # The text rebuilt from words.tsv must equal the source text, verse by verse.
    rebuilt = rebuild_verses(os.path.join(OUT, 'words.tsv'))
    for v in (o for o in objects if F.otype.v(o) == 'verse'):
        if rebuilt[v] != T.text(v, fmt='text-trans-full'):
            problems.append(f'text of verse node {v} differs')

    counts = collections.Counter(F.otype.v(o) for o in objects)
    print(f'source: {source} (commit {git_commit(source)[:7] or "unknown"})')
    print(f'words: {len(words)}')
    for t in OBJECT_TYPES:
        print(f'{t}: {counts[t]}')
    for b in books:
        print(f'  {Fs("book@en").v(b)}: {len(L.d(b, "word"))} words, '
              f'chapters {",".join(str(F.chapter.v(c)) for c in L.d(b, "chapter"))}')
    print(f'word features: {len(word_features)}, object features: {len(object_features)}')
    if without_data:
        print(f'declared without data (skipped): {", ".join(without_data)}')
    if problems:
        print('PROBLEMS:')
        for p in problems:
            print('  ' + p)
        sys.exit(1)
    print('all checks passed')


def ranges(numbers):
    """[1, 2, 3, 7, 8] -> '1-3,7-8'"""
    parts = []
    start = prev = numbers[0]
    for n in numbers[1:]:
        if n == prev + 1:
            prev = n
            continue
        parts.append(f'{start}-{prev}' if start != prev else f'{start}')
        start = prev = n
    parts.append(f'{start}-{prev}' if start != prev else f'{start}')
    return ','.join(parts)


def rebuild_verses(path):
    """Text per verse node from words.tsv, in the source's text-trans-full format."""
    text = collections.defaultdict(str)
    with open(path, encoding='utf-8', newline='') as fh:
        for row in csv.DictReader(fh, delimiter='\t', quoting=csv.QUOTE_NONE):
            text[int(row['in_verse'])] += row['g_word'] + row['g_suffix']
    return text


if __name__ == '__main__':
    main()
