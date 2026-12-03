"""Phase 2: sites and inscriptions instead of books and chapters.

Reads docs/inscriptions.tsv (written by hand: one row per inscription, keyed on the source's
book@en and chapter) and the Phase 1 words (all word numbers, merged suffixes included, so
that the spans hold for every stage), and writes
intermediate/inscriptions.tsv: one row per inscription, in text order, with its site, its
metadata and its words.

The order of the dataset is the order of the rows in docs/inscriptions.tsv, not the source
order: in extrabiblical, Siloam and Ketef Hinnom (both Jerusalem) lie far apart. The rows follow
Aḥituv's order (Judah, Israel, Moab, Deir ʿAlla). The word numbers of Phase 1 stay the keys
(after Phase 3 the merged suffixes are gone, and the build skips them); the TF build puts the
words in this order.

The source chapter of every word must map to exactly one row of docs/inscriptions.tsv, every
row must be used, and each inscription must be a continuous stretch of words. Rows of the
same site must be adjacent, so that a site can be a node.

Rows without src_book are texts that are not in etcbc/extrabiblical (Phase 6): their words
come from programs/06_new_texts.py (intermediate/signs_new.tsv and sign_lines_new.tsv give the
inscription of each word), and they are keyed on their inscription label. Run 06_new_texts.py
before this program when there are such rows.

Usage:
    python programs/02_sections.py
"""

import collections
import csv
import os
import sys

from common import ROOT, stage_path

META = os.path.join(ROOT, 'docs', 'inscriptions.tsv')
WORDS = stage_path('words', 'p1')
OBJECTS = stage_path('objects', 'p1')
OUT = os.path.join(ROOT, 'intermediate', 'inscriptions.tsv')

META_FIELDS = ['site', 'inscription', 'object', 'language', 'languageISO', 'ref_kai',
               'ahituv_page', 'date', 'annotation']
NEW_SIGNS = os.path.join(ROOT, 'intermediate', 'signs_new.tsv')
NEW_LINES = os.path.join(ROOT, 'intermediate', 'sign_lines_new.tsv')


def key_of(r):
    return (r['src_book'], r['src_chapter']) if r['src_book'] else ('', r['inscription'])


def read_tsv(path):
    with open(path, encoding='utf-8', newline='') as fh:
        return list(csv.DictReader(fh, delimiter='\t', quoting=csv.QUOTE_NONE))


def add_new_words(meta, spans, problems):
    """Spans of the texts that are not in etcbc/extrabiblical, from Phase 6."""
    ins_of_sign = {r['sign_node']: r['inscription'] for r in read_tsv(NEW_LINES)}
    new_words = collections.defaultdict(set)
    for sg in read_tsv(NEW_SIGNS):
        new_words[('', ins_of_sign[sg['sign_node']])].add(int(sg['word']))
    for key, ws in new_words.items():
        if key not in meta:
            problems.append(f'new words of {key[1]}, which has no row without src_book')
            continue
        if sorted(ws) != list(range(min(ws), max(ws) + 1)):
            problems.append(f'the new words of {key[1]} are not continuous')
        spans[key] = [min(ws), max(ws)]


def main():
    meta_rows = read_tsv(META)
    meta = {key_of(r): r for r in meta_rows}
    if len(meta) != len(meta_rows):
        sys.exit('docs/inscriptions.tsv has duplicate (src_book, src_chapter) rows or labels')
    words = read_tsv(WORDS)
    objects = {r['src_node']: r for r in read_tsv(OBJECTS)}

    problems = []
    spans = {}           # key -> [first word, last word] in Phase 1 numbering
    last_index = {}      # key -> position of its last word in the file
    for i, w in enumerate(words):
        book = objects[w['in_book']]['book@en']
        chapter = objects[w['in_chapter']]['chapter']
        key = (book, chapter)
        if key not in meta:
            problems.append(f'word {w["word"]}: no row in docs/inscriptions.tsv for {key}')
            continue
        n = int(w['word'])
        if key not in spans:
            spans[key] = [n, n]
        elif last_index[key] != i - 1:
            problems.append(f'inscription {key} is not continuous at word {n}')
        else:
            spans[key][1] = n
        last_index[key] = i

    # texts that are not in etcbc/extrabiblical
    if any(not r['src_book'] for r in meta_rows):
        if not os.path.exists(NEW_SIGNS):
            print('WARNING: rows without src_book, but no intermediate/signs_new.tsv yet: '
                  'those texts are left out; run programs/06_new_texts.py and then this '
                  'program again')
            for r in meta_rows:
                if not r['src_book']:
                    del meta[key_of(r)]
        else:
            add_new_words(meta, spans, problems)

    order = [key_of(r) for r in meta_rows if key_of(r) in spans]
    unused = set(meta) - set(spans)
    if unused:
        problems.append(f'rows in docs/inscriptions.tsv without words: {sorted(unused)}')

    sites_seen = []
    for key in order:
        site = meta[key]['site']
        if site in sites_seen and sites_seen[-1] != site:
            problems.append(f'site {site} is not continuous (at {key})')
        if not sites_seen or sites_seen[-1] != site:
            sites_seen.append(site)

    labels = [meta[k]['inscription'] for k in order]
    if len(set(labels)) != len(labels):
        problems.append('inscription labels are not unique')
    for k in order:
        for f in ('site', 'inscription', 'language', 'annotation'):
            if not meta[k][f]:
                problems.append(f'{k}: {f} is empty')

    if problems:
        print('PROBLEMS:')
        for p in problems:
            print('  ' + p)
        sys.exit(1)

    with open(OUT, 'w', encoding='utf-8', newline='') as fh:
        out = csv.writer(fh, delimiter='\t', lineterminator='\n', quoting=csv.QUOTE_NONE)
        out.writerow(['src_book', 'src_chapter'] + META_FIELDS + ['first_word', 'last_word'])
        for key in order:
            out.writerow([meta[key][f] for f in ['src_book', 'src_chapter'] + META_FIELDS]
                         + spans[key])

    print(f'sites: {len(sites_seen)} ({", ".join(sites_seen)})')
    print(f'inscriptions: {len(order)}')
    for key in order:
        first, last = spans[key]
        print(f'  {meta[key]["site"]:18} {meta[key]["inscription"]:22} '
              f'words {first}-{last}')
    print('all checks passed')


if __name__ == '__main__':
    main()
