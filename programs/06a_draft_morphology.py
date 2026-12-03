"""Phase 6, step 1: a draft of the words and morphology of the texts that are not in
etcbc/extrabiblical (docs/inscriptions.tsv rows without src_book).

For every graphical word of such a text (letters between dividers, spaces, gaps and line ends;
a line that ends in - goes on in the next line) the draft looks for the same consonants
    1. among the graphical words of the inscriptions from etcbc/extrabiblical (Phase 3/4, with
       the same spelling conventions), and else
    2. among the graphical words of the BHSA (a word with an empty trailer is joined to the next),
and takes the most frequent analysis: its division into words and their lex, sp, vs, vt, ps,
nu, gn, st and prs. Graphical words that are not found get one row with lex ? (to do by hand).

Writes intermediate/new_words_draft.tsv, in the format of docs/new_words.tsv, with three more
columns: source (own n/total, bhsa n/total, none), alternatives, and partial (the graphical
word touches a gap). docs/new_words.tsv is the reviewed version; it is written by hand from
this draft and is never overwritten by a program.

Usage:
    python programs/06a_draft_morphology.py [bhsa tf folder]
"""

import collections
import csv
import os
import sys

from tf.fabric import Fabric

import lines
from common import INTER, ROOT, read_tsv, stage_path

BHSA = os.path.join(os.path.expanduser('~'), 'text-fabric-data', 'github', 'ETCBC', 'bhsa',
                    'tf', '2021')
FEATURES = ['lex', 'sp', 'vs', 'vt', 'ps', 'nu', 'gn', 'st', 'prs']
COLUMNS = ['inscription', 'g_cons'] + FEATURES + ['gloss', 'note']
OUT = os.path.join(INTER, 'new_words_draft.tsv')


def graphical_words(tokens):
    """(letters, line, partial) for every graphical word, in order."""
    out = []
    cur, line, partial = '', None, False

    def close(after_gap=False):
        nonlocal cur, partial
        if cur:
            out.append((cur, line, partial or after_gap))
        cur, partial = '', False

    prev_gap = False
    for t in tokens:
        kind = t[0]
        if kind == 'L':
            if not cur:
                line = t[2]
                partial = prev_gap
            if t[4] != 'rem':
                cur += t[1]
            prev_gap = False
        elif kind == 'G':
            close(after_gap=True)
            prev_gap = True
        elif kind in ('D', 'S', 'N'):
            close()
            prev_gap = False
        elif kind == 'E':
            if not t[2]:
                close()
                prev_gap = False
    close()
    return out


def own_units():
    units = collections.defaultdict(collections.Counter)
    cur = []
    for w in read_tsv(stage_path('words', 'p5')):
        cur.append(w)
        if w['g_suffix'] != '':
            key = ''.join(x['g_cons'] for x in cur)
            units[key][tuple(tuple((x['g_cons'],) + tuple(x[f] for f in FEATURES)) for x in cur)] += 1
            cur = []
    return units


def bhsa_units(path):
    api = Fabric(locations=path, silent='deep').load('g_cons trailer gloss ' + ' '.join(FEATURES),
                                                     silent='deep')
    F, L = api.F, api.L
    units = collections.defaultdict(collections.Counter)
    cur = []
    for w in F.otype.s('word'):
        cur.append(w)
        if F.trailer.v(w):
            key = ''.join(F.g_cons.v(x) for x in cur)
            units[key][tuple(tuple((F.g_cons.v(x),) + tuple(api.Fs(f).v(x) for f in FEATURES))
                             for x in cur)] += 1
            cur = []
    gloss = {}
    for lx in F.otype.s('lex'):
        gloss[F.lex.v(lx)] = F.gloss.v(lx)
    return units, gloss


def main():
    bhsa = sys.argv[1] if len(sys.argv) > 1 else BHSA
    own = own_units()
    bh, gloss = bhsa_units(bhsa)
    rows = []
    stats = collections.Counter()
    for ins in read_tsv(os.path.join(ROOT, 'docs', 'inscriptions.tsv')):
        if ins['src_book']:
            continue
        tokens = lines.parse(os.path.join(ROOT, 'source', 'lines', lines.file_name(ins['inscription'])))
        for unit, line, partial in graphical_words(tokens):
            found = None
            for name, table in (('own', own), ('bhsa', bh)):
                if unit in table:
                    found = name, table[unit]
                    break
            if not found:
                stats['none'] += 1
                rows.append({'inscription': ins['inscription'], 'g_cons': unit, 'lex': '?',
                             'line': line, 'source': 'none', 'partial': int(partial)})
                continue
            name, counter = found
            (best, n), total = counter.most_common(1)[0], sum(counter.values())
            stats[name] += 1
            alts = '; '.join(' + '.join(f'{a[0]}:{a[1]}:{a[2]}' for a in seg) + f' ({c})'
                             for seg, c in counter.most_common(4)[1:])
            for a in best:
                row = {'inscription': ins['inscription'], 'g_cons': a[0], 'line': line,
                       'source': f'{name} {n}/{total}', 'alternatives': alts,
                       'partial': int(partial)}
                row.update(dict(zip(FEATURES, a[1:])))
                row['gloss'] = gloss.get(row['lex'], '')
                rows.append(row)
    with open(OUT, 'w', encoding='utf-8', newline='') as fh:
        out = csv.writer(fh, delimiter='\t', lineterminator='\n', quoting=csv.QUOTE_NONE,
                         escapechar='\\')
        header = COLUMNS + ['line', 'source', 'alternatives', 'partial']
        out.writerow(header)
        for r in rows:
            out.writerow([r.get(h, '') for h in header])
    print(f'graphical words: own {stats["own"]}, bhsa {stats["bhsa"]}, not found {stats["none"]}')
    print(f'written to {OUT}')


if __name__ == '__main__':
    main()
