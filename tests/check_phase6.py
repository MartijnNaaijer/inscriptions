"""Checks of Phase 6 (texts that are not in etcbc/extrabiblical) on intermediate/tf_dev.

For every row of docs/inscriptions.tsv without src_book:
1. the inscription is in the dataset, with annotation morphology; the others have syntax;
2. line by line, its letters (signs of type cons) and their flags unc, rec and cor are those of
   the line file, and its dividers and numerals are those of the line file;
3. its words are the rows of docs/new_words.tsv, in order, with the same g_cons, lex, sp, vs,
   vt, ps, nu, gn, st and prs (empty: NA, or absent / n/a for prs), and every word with a lexeme
   has a gloss and a lex_utf8.

Usage:
    python tests/check_phase6.py
"""

import collections
import csv
import os
import sys

from tf.fabric import Fabric

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'programs'))
import lines  # noqa: E402

TF_DEV = os.path.join(ROOT, 'intermediate', 'tf_dev')
FEATURES = ['lex', 'sp', 'vs', 'vt', 'ps', 'nu', 'gn', 'st', 'prs']
PRS_ABSENT = {'adjv', 'inrg', 'intj', 'prep', 'subs', 'verb'}


def read_tsv(path):
    with open(path, encoding='utf-8', newline='') as fh:
        return list(csv.DictReader(fh, delimiter='\t', quoting=csv.QUOTE_NONE))


def expected(r, f):
    if r[f]:
        return r[f]
    if f == 'prs':
        return 'absent' if r['sp'] in PRS_ABSENT else 'n/a'
    if f == 'lex':
        return None
    return 'NA'


def main():
    api = Fabric(locations=TF_DEV, silent='deep').loadAll(silent='deep')
    F, L = api.F, api.L
    flag = {f: (api.Fs(f).v if api.isLoaded(f, pretty=False).get(f) else (lambda n: None))
            for f in ('unc', 'rec', 'cor')}
    problems = []
    inscriptions = {F.inscription.v(i): i for i in F.otype.s('inscription')}
    new_words = collections.defaultdict(list)
    for r in read_tsv(os.path.join(ROOT, 'docs', 'new_words.tsv')):
        new_words[r['inscription']].append(r)

    n_words = n_signs = 0
    for meta in read_tsv(os.path.join(ROOT, 'docs', 'inscriptions.tsv')):
        name = meta['inscription']
        ins = inscriptions.get(name)
        if ins is None:
            problems.append(f'{name}: not in the dataset')
            continue
        want = 'syntax' if meta['src_book'] else 'morphology'
        if F.annotation.v(ins) != want:
            problems.append(f'{name}: annotation {F.annotation.v(ins)}, expected {want}')
        if meta['src_book']:
            continue

        # 2. letters, flags, dividers and numerals per line
        tokens = lines.parse(os.path.join(ROOT, 'source', 'lines', lines.file_name(name)))
        file_lines = collections.defaultdict(list)
        for t in tokens:
            if t[0] == 'L' and t[4] != 'rem':
                file_lines[t[2]].append(('L', t[1], int(t[3]), int(t[4] == 'rec'),
                                         int(t[4] == 'cor')))
            elif t[0] == 'D':
                file_lines[t[1]].append(('D', t[2]))
            elif t[0] == 'N':
                file_lines[t[1]].append(('N', t[2] or '$', int(t[3])))
        tf_lines = {}
        for ln in L.d(ins, 'line'):
            out = []
            for s in L.d(ln, 'sign'):
                kind = F.type.v(s)
                n_signs += 1
                if kind == 'cons':
                    out.append(('L', F.sign.v(s), int(bool(flag['unc'](s))),
                                int(bool(flag['rec'](s))), int(bool(flag['cor'](s)))))
                elif kind == 'sep':
                    out.append(('D', F.sign.v(s)))
                elif kind == 'num':
                    out.append(('N', F.sign.v(s), int(bool(flag['unc'](s)))))
            tf_lines[str(F.line.v(ln))] = out
        file_lines = {k: v for k, v in file_lines.items() if v}
        if set(tf_lines) != set(file_lines):
            problems.append(f'{name}: lines {sorted(tf_lines)} in TF, {sorted(file_lines)} in '
                            f'the line file')
        for k in file_lines:
            if tf_lines.get(k) != file_lines[k]:
                problems.append(f'{name} line {k}: signs differ from the line file')

        # 3. words
        rows = new_words[name]
        ws = L.d(ins, 'word')
        n_words += len(ws)
        if len(ws) != len(rows):
            problems.append(f'{name}: {len(ws)} words, {len(rows)} in docs/new_words.tsv')
        for w, r in zip(ws, rows):
            if (F.g_cons.v(w) or '') != r['g_cons']:
                problems.append(f'{name}: word {F.g_cons.v(w)}, docs/new_words.tsv {r["g_cons"]}')
                break
            for f in FEATURES:
                if api.Fs(f).v(w) != expected(r, f):
                    problems.append(f'{name} word {r["g_cons"]}: {f} {api.Fs(f).v(w)}, '
                                    f'expected {expected(r, f)}')
            if F.lex.v(w) and not (F.gloss.v(w) and F.lex_utf8.v(w)):
                problems.append(f'{name} word {r["g_cons"]}: no gloss or lex_utf8')

    print(f'checked {n_words} words and {n_signs} signs of the texts that are not in '
          f'etcbc/extrabiblical')
    if problems:
        print('PROBLEMS:')
        for p in problems:
            print('  ' + p)
        sys.exit(1)
    print('all checks passed')


if __name__ == '__main__':
    main()
