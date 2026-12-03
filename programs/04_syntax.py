"""Phase 4: the syntax after the morphology changes of Phase 3.

Reads the Phase 3 words and objects and writes intermediate/objects_p4.tsv and
intermediate/changes_p4.tsv. The words do not change in this phase.

1. number. The source numbers phrases within their clause, and phrase atoms, clause atoms,
   sentence atoms and words consecutively within the source book. Phase 3 removed 34 phrases
   and 34 phrase atoms (suffix-only), which left gaps; phrases and phrase atoms are renumbered.
   The other numbers are checked to have no gaps.
2. Phrases of unidentified letters. The source codes an unidentified fragment as an adverb
   (advb) in an AdvP, mostly with the function Modi (a few Adju), and already uses the
   function Unkn for ten of them. Phase 3 gave these words sp unknown. Every phrase that
   consists only of such words now gets the function Unkn, so that a search for Modi or Adju
   does not find them. Their typ (AdvP) is left as in the source: the BHSA has no phrase type
   for unknown content.
3. Infinitive absolute. The BHSA codes an infinitive absolute that strengthens a finite verb
   (paronomasia, Mesha >BD >BD) as an AdvP with the function Modi (468 times, never otherwise).
   The source has typ VP there; the phrase and its phrase atom become AdvP.
4. Report: combinations of phrase typ and function, and clause typ and kind, that do not occur
   in the BHSA are listed for review (intermediate/syntax_review_p4.tsv). Nothing is changed
   on the basis of this report.

Not changed: domain and txt (ETCBC values, within the BHSA value sets, with ? where the ETCBC
did not decide), dist and dist_unit (source values; their method could not be reproduced from
the data, so they are not recomputed), and all edges.

Usage:
    python programs/04_syntax.py [path to bhsa/tf/2021]
"""

import collections
import csv
import os
import sys

from tf.fabric import Fabric

from common import INTER, expand, read_tsv, stage_path

DEFAULT_BHSA = os.path.join(os.path.expanduser('~'), 'text-fabric-data', 'github', 'ETCBC',
                            'bhsa', 'tf', '2021')
CHECK_SEQUENTIAL = ['sentence_atom', 'clause_atom']   # numbered within the source book
FRAGMENT_FUNCTION = 'Unkn'


def write_tsv(path, header, rows):
    with open(path, 'w', encoding='utf-8', newline='') as fh:
        out = csv.writer(fh, delimiter='\t', lineterminator='\n', quoting=csv.QUOTE_NONE)
        out.writerow(header)
        for r in rows:
            out.writerow([r.get(h, '') for h in header] if isinstance(r, dict) else r)


def main():
    bhsa = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_BHSA
    words = {w['word']: w for w in read_tsv(stage_path('words', 'p3'))}
    objects = read_tsv(stage_path('objects', 'p3'))
    changes = []
    problems = []

    def change(o, feature, new, reason):
        if o[feature] != new:
            changes.append(('object', o['src_node'], feature, o[feature], new, reason))
            o[feature] = new

    def first_word(o):
        return next(str(n) for n in expand(o['words']) if str(n) in words)

    def book_of(o):
        return words[first_word(o)]['in_book']

    order = {w: i for i, w in enumerate(words)}

    def position(o):
        return order[first_word(o)]

    by_type = collections.defaultdict(list)
    for o in objects:
        by_type[o['otype']].append(o)
    for t in by_type:
        by_type[t].sort(key=lambda o: (position(o), -len(expand(o['words']))))

    # ---- 1. numbers
    # phrases within their clause
    clause_of_word = {}
    for c in by_type['clause']:
        for n in expand(c['words']):
            clause_of_word[str(n)] = c['src_node']
    per_clause = collections.Counter()
    for p in by_type['phrase']:
        c = clause_of_word[first_word(p)]
        per_clause[c] += 1
        change(p, 'number', str(per_clause[c]), 'renumbered within the clause after Phase 3')
    # phrase atoms within the source book
    per_book = collections.Counter()
    for p in by_type['phrase_atom']:
        b = book_of(p)
        per_book[b] += 1
        change(p, 'number', str(per_book[b]), 'renumbered within the source book after Phase 3')
    # the others must already be gapless
    for t in CHECK_SEQUENTIAL:
        seen = collections.Counter()
        for o in by_type[t]:
            b = book_of(o)
            seen[b] += 1
            if o['number'] != str(seen[b]):
                problems.append(f'{t} {o["src_node"]}: number {o["number"]}, expected {seen[b]}')

    # ---- 2. phrases of unidentified letters
    n_fragment = 0
    for p in by_type['phrase']:
        ws = [str(n) for n in expand(p['words']) if str(n) in words]
        if all(words[w]['sp'] == 'unknown' for w in ws):
            n_fragment += 1
            change(p, 'function', FRAGMENT_FUNCTION, 'phrase of unidentified letters')

    # ---- 3. infinitive absolute with Modi
    for p in by_type['phrase']:
        ws = [words[str(n)] for n in expand(p['words']) if str(n) in words]
        if p['typ'] == 'VP' and p['function'] == 'Modi' and all(w['vt'] == 'infa' for w in ws):
            change(p, 'typ', 'AdvP', 'infinitive absolute with Modi is AdvP in the BHSA')
            for pa in by_type['phrase_atom']:
                if pa['words'] == p['words']:
                    change(pa, 'typ', 'AdvP', 'infinitive absolute with Modi is AdvP in the BHSA')

    if problems:
        print('PROBLEMS:')
        for p in problems:
            print('  ' + p)
        sys.exit(1)

    # ---- 4. review report against the BHSA
    api = Fabric(locations=bhsa, silent='deep').load('otype typ function kind', silent='deep')
    F = api.F
    bhsa_phrase = collections.Counter((F.typ.v(p), F.function.v(p)) for p in F.otype.s('phrase'))
    bhsa_clause = collections.Counter((F.typ.v(c), F.kind.v(c)) for c in F.otype.s('clause'))
    review = []
    ours_phrase = collections.Counter((p['typ'], p['function']) for p in by_type['phrase'])
    for (typ, fun), c in sorted(ours_phrase.items()):
        if (typ, fun) not in bhsa_phrase and fun != FRAGMENT_FUNCTION:
            nodes = [p['src_node'] for p in by_type['phrase'] if (p['typ'], p['function']) == (typ, fun)]
            review.append(('phrase', f'typ={typ} function={fun}', c, ','.join(nodes)))
    ours_clause = collections.Counter((c['typ'], c['kind']) for c in by_type['clause'])
    for (typ, kind), c in sorted(ours_clause.items()):
        if (typ, kind) not in bhsa_clause:
            nodes = [o['src_node'] for o in by_type['clause'] if (o['typ'], o['kind']) == (typ, kind)]
            review.append(('clause', f'typ={typ} kind={kind}', c, ','.join(nodes)))

    write_tsv(os.path.join(INTER, 'objects_p4.tsv'), list(objects[0]), objects)
    write_tsv(os.path.join(INTER, 'changes_p4.tsv'),
              ['kind', 'id', 'feature', 'old', 'new', 'reason'], changes)
    write_tsv(os.path.join(INTER, 'syntax_review_p4.tsv'),
              ['otype', 'combination', 'count', 'src_nodes'], review)

    c = collections.Counter((ch[2], ch[5]) for ch in changes)
    for (f, reason), n in c.items():
        print(f'{f}: {n} changed ({reason})')
    print(f'phrases of unidentified letters: {n_fragment}')
    print(f'combinations not in the BHSA (for review): {len(review)}')
    for r in review:
        print(f'  {r[0]} {r[1]}: {r[2]}')
    print('all checks passed')


if __name__ == '__main__':
    main()
