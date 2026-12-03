"""Checks on the built dataset after Phase 3 (intermediate/tf_dev): BHSA conventions.

* the letters are those of the source: per inscription of etcbc/extrabiblical, the signs
  spell the same consonants as the Phase 1 build (intermediate/tf_dev_p1)
* every word has at least one sign, and its signs spell g_cons
* no suffix words are left (ls = sffx), and the suffix features agree with each other
* word, phrase and clause values are within the BHSA value sets, apart from the documented
  extensions below
* every lexeme is a BHSA lexeme or a documented new one (docs/lex_map.tsv; for the texts of
  Phase 6, docs/new_words.tsv with a gloss)
* every word of an inscription with syntax (annotation: syntax) lies in exactly one
  phrase_atom, phrase, clause and sentence

Usage:
    python tests/check_phase3.py [bhsa tf folder]
"""

import collections
import csv
import os
import sys

from tf.fabric import Fabric

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NEW = os.path.join(ROOT, 'intermediate', 'tf_dev')
P1 = os.path.join(ROOT, 'intermediate', 'tf_dev_p1')
BHSA = os.path.join(os.path.expanduser('~'), 'text-fabric-data', 'github', 'ETCBC', 'bhsa',
                    'tf', '2021')
LEX_MAP = os.path.join(ROOT, 'docs', 'lex_map.tsv')
NEW_WORDS = os.path.join(ROOT, 'docs', 'new_words.tsv')

# Values that the BHSA does not have, and why.
EXTENSIONS = {
    'sp': {'unknown'},     # unidentified letters
    'pdp': {'unknown'},
    'prs': {'KJ', 'WH'},   # suffix spellings not found in the Hebrew Bible
    'function': {'Unkn'},  # phrases of unidentified letters, as in the source (see Phase 4)
}
WORD_FEATURES = ['sp', 'pdp', 'vs', 'vt', 'ps', 'nu', 'gn', 'st', 'ls', 'prs',
                 'prs_ps', 'prs_nu', 'prs_gn']
PHRASE_FEATURES = ['typ', 'function', 'rela', 'det']
CLAUSE_FEATURES = ['typ', 'rela', 'kind']


def load(path, features='', all_features=False):
    TF = Fabric(locations=path, silent='deep')
    return TF.loadAll(silent='deep') if all_features else TF.load(features, silent='deep')


def main():
    bhsa_path = sys.argv[1] if len(sys.argv) > 1 else BHSA
    n = load(NEW, all_features=True)
    p1 = load(P1, 'otype sign inscription')
    b = load(bhsa_path, 'otype lex sp pdp vs vt ps nu gn st ls prs prs_ps prs_nu prs_gn '
                        'typ function rela det kind')
    F, L = n.F, n.L
    problems = collections.Counter()
    examples = {}

    def fail(what, node):
        problems[what] += 1
        examples.setdefault(what, node)

    # letters unchanged
    old_ins = {p1.F.inscription.v(i): i for i in p1.F.otype.s('inscription')}
    with_syntax = set()
    for ins_new in F.otype.s('inscription'):
        if F.annotation.v(ins_new) == 'syntax':
            with_syntax.add(ins_new)
        ins_old = old_ins.pop(F.inscription.v(ins_new), None)
        if ins_old is None:
            if F.src_book.v(ins_new):
                fail('inscription of etcbc/extrabiblical not in Phase 1', ins_new)
            continue
        new = ''.join(F.sign.v(s) for s in L.d(ins_new, 'sign')
                      if F.type.v(s) not in ('sep', 'num'))
        old = ''.join(p1.F.sign.v(s) for s in p1.L.d(ins_old, 'sign'))
        if new != old:
            fail('letters differ from Phase 1', ins_new)
    if old_ins:
        fail('inscriptions of Phase 1 missing', next(iter(old_ins.values())))

    # words and signs
    for w in F.otype.s('word'):
        signs = L.d(w, 'sign')
        if not signs:
            fail('word without signs', w)
        if ''.join(F.sign.v(s) for s in signs) != (F.g_cons.v(w) or ''):
            fail('signs do not spell g_cons', w)
        if F.ls.v(w) == 'sffx':
            fail('suffix word left', w)
        has = F.prs.v(w) not in ('absent', 'n/a')
        if has != bool(F.g_prs.v(w)):
            fail('prs and g_prs disagree', w)
        if has != (F.prs_ps.v(w) != 'NA'):
            fail('prs and prs_ps disagree', w)
        syntax = L.u(w, 'inscription')[0] in with_syntax
        for t in ('phrase_atom', 'phrase', 'clause', 'sentence'):
            if len(L.u(w, t)) != (1 if syntax else 0):
                fail(f'word not in exactly one {t}' if syntax else f'word without syntax in a {t}',
                     w)

    # value sets
    def values(api, kind, feature):
        return {api.Fs(feature).v(x) for x in api.F.otype.s(kind)}

    for kind, features in (('word', WORD_FEATURES), ('phrase', PHRASE_FEATURES),
                           ('clause', CLAUSE_FEATURES)):
        for f in features:
            allowed = values(b, kind, f) | EXTENSIONS.get(f, set())
            for x in F.otype.s(kind):
                if n.Fs(f).v(x) not in allowed:
                    fail(f'{kind} {f} = {n.Fs(f).v(x)} not in the BHSA', x)

    # lexemes
    bhsa_lex = values(b, 'word', 'lex')
    with open(LEX_MAP, encoding='utf-8', newline='') as fh:
        new_lex = {r['lex'] for r in csv.DictReader(fh, delimiter='\t', quoting=csv.QUOTE_NONE)
                   if r['method'] in ('new', 'placeholder')}
    with open(NEW_WORDS, encoding='utf-8', newline='') as fh:
        new_lex |= {r['lex'] for r in csv.DictReader(fh, delimiter='\t', quoting=csv.QUOTE_NONE)
                    if r['gloss']}
    for w in F.otype.s('word'):
        lex = F.lex.v(w) or ''
        if lex not in bhsa_lex and lex not in new_lex:
            fail(f'lexeme {lex} neither BHSA nor documented', w)

    print(f'checked {len(F.otype.s("word"))} words, {len(F.otype.s("phrase"))} phrases, '
          f'{len(F.otype.s("clause"))} clauses')
    if problems:
        print('PROBLEMS:')
        for what, c in problems.items():
            ex = examples[what]
            print(f'  {what}: {c} (e.g. node {ex}, {n.T.text(ex)[:40]!r})')
        sys.exit(1)
    print('all checks passed')


if __name__ == '__main__':
    main()
