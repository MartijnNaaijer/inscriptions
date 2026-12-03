"""Checks of Phase 5 (lines, sign flags and word dividers from Aḥituv) on intermediate/tf_dev.

1. Every sign lies in exactly one line, and every line in one inscription.
2. Within an inscription the line numbers go up in text order.
3. Every divider sign (type sep) follows the last sign of a word with a trailer, belongs to no
   word, and carries that word's trailer; the word's last sign carries none. From Phase 6 on
   a numeral (type num) can stand there too, and two dividers can follow a word when the text
   between them is lost: the signs after a word that belong to no word (its extras) are
   checked together: the last one carries the word's trailer, and the word's last sign carries
   it only if the first extra is a numeral.
4. The flags unc, rec, cor and sup are only on letters (type cons); unc also on numerals.
5. Every difference between Aḥituv and 0.2 (intermediate/ahituv_mismatches.tsv) has been
   reviewed: it is listed in docs/ahituv_differences.tsv, and nothing else is.

Usage:
    python tests/check_phase5.py
"""

import collections
import csv
import os
import sys

from tf.fabric import Fabric

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TF_DEV = os.path.join(ROOT, 'intermediate', 'tf_dev')
FLAGS = ['unc', 'rec', 'cor', 'sup']


def rows(path, n):
    with open(path, encoding='utf-8', newline='') as fh:
        return [tuple(r[:n]) for r in list(csv.reader(fh, delimiter='\t',
                                                       quoting=csv.QUOTE_NONE))[1:]]


def main():
    api = Fabric(locations=TF_DEV, silent='deep').loadAll(silent='deep')
    F, L = api.F, api.L
    # a flag without any 1 (cor, so far) has no feature file
    flag_values = {f: (api.Fs(f).v if api.isLoaded(f, pretty=False).get(f) else (lambda n: None))
                   for f in FLAGS}
    problems = collections.Counter()
    examples = {}

    def fail(what, node):
        problems[what] += 1
        examples.setdefault(what, node)

    signs = F.otype.s('sign')
    for s in signs:
        if len(L.u(s, 'line')) != 1:
            fail('sign not in exactly one line', s)
    for ln in F.otype.s('line'):
        if len(L.u(ln, 'inscription')) != 1:
            fail('line not in one inscription', ln)
    for ins in F.otype.s('inscription'):
        nums = [F.line.v(ln) for ln in L.d(ins, 'line')]
        if nums != sorted(nums) or len(set(nums)) != len(nums):
            fail('line numbers out of order', ins)

    n_sep = 0
    for s in signs:
        kind = F.type.v(s)
        allowed = FLAGS if kind == 'cons' else ['unc'] if kind == 'num' else []
        if any(flag_values[f](s) for f in FLAGS if f not in allowed):
            fail('flag on a sign that is not a letter', s)
        if kind == 'sep':
            n_sep += 1
        if kind in ('sep', 'num') and L.u(s, 'word'):
            fail('divider or numeral inside a word', s)

    # the extras after each word
    for w in F.otype.s('word'):
        last = L.d(w, 'sign')[-1]
        extras = []
        s = last + 1
        while s <= len(signs) and F.type.v(s) in ('sep', 'num'):
            extras.append(s)
            s += 1
        if not extras:
            continue
        trailer = F.g_suffix.v(w) or ''
        if trailer == '':
            fail('divider or numeral after a proclitic', extras[0])
        if F.after.v(extras[-1]) != trailer or any(F.after.v(x) for x in extras[:-1]):
            fail('trailer not moved to the last divider or numeral', extras[-1])
        on_word = trailer if F.type.v(extras[0]) == 'num' else ''
        if (F.after.v(last) or '') != on_word:
            fail('trailer of the word before a divider or numeral', last)
        seps = [x for x in extras if F.type.v(x) == 'sep']
        if len(seps) > 1 and len(seps) != len(set(F.line.v(L.u(x, 'line')[0]) for x in seps)):
            # two dividers after one word only with lost text between them: in this dataset
            # that text is always at a line end (Arad 21, lines 3-4)
            fail('two dividers after a word on one line', extras[0])
    for s in signs:
        if F.type.v(s) in ('sep', 'num') and (s == 1 or not (L.u(s - 1, 'word')
                                                             or F.type.v(s - 1) in ('sep', 'num'))):
            fail('divider or numeral not after a word', s)

    found = set(rows(os.path.join(ROOT, 'intermediate', 'ahituv_mismatches.tsv'), 5))
    reviewed = set(rows(os.path.join(ROOT, 'docs', 'ahituv_differences.tsv'), 5))
    for r in sorted(found - reviewed):
        fail('difference with Aḥituv not reviewed', ' '.join(r[:4]))
    for r in sorted(reviewed - found):
        fail('reviewed difference no longer found', ' '.join(r[:4]))

    flags = {f: sum(1 for s in signs if flag_values[f](s)) for f in FLAGS}
    print(f'checked {len(signs)} signs ({n_sep} dividers), {len(F.otype.s("line"))} lines; '
          f'flags {flags}; {len(reviewed)} reviewed differences')
    if problems:
        print('PROBLEMS:')
        for what, c in problems.items():
            print(f'  {what}: {c} (e.g. {examples[what]})')
        sys.exit(1)
    print('all checks passed')


if __name__ == '__main__':
    main()
