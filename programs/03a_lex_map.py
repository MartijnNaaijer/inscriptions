"""Phase 3, step 1: map the lexemes of extrabiblical 0.2 to BHSA lexemes.

The source writes lexemes without the BHSA's / (noun) and [ (verb), and its homonym numbering
(=, ==, ...) mostly agrees with the BHSA's. Where a noun and a verb (or a noun and a particle)
share consonants, the source adds a = that the BHSA expresses with / or [ instead
(source CM= "there" = BHSA CM, source CM "name" = BHSA CM/).

Rules, in this order, per (source lex, sp):
1. OVERRIDES below (decided by hand, with the reason).
2. exact: one BHSA lexeme equals the source lex once / and [ are removed, and has that sp.
3. base:  one BHSA lexeme has the same consonants (without = / [) and that sp.
4. new:   a new lexeme in BHSA format: / for nouns, adjectives and names, [ for verbs,
          nothing for other parts of speech. Its = count is the source's, raised until it no
          longer collides with a BHSA lexeme.

Pronominal suffixes (ls = sffx) are not lexemes in the BHSA: they become the prs features of
their host word in 03_morphology.py, and are left out here. The placeholder lex '=' (letters
that were not identified) gets an empty lex.

Glosses come from the BHSA for rules 2 and 3, and from NEW_GLOSSES for rule 4 (to be checked).

Writes docs/lex_map.tsv. Usage:
    python programs/03a_lex_map.py [path to bhsa/tf/2021]
"""

import collections
import csv
import os
import re
import sys

from tf.fabric import Fabric

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WORDS = os.path.join(ROOT, 'intermediate', 'words.tsv')
OUT = os.path.join(ROOT, 'docs', 'lex_map.tsv')
DEFAULT_BHSA = os.path.join(os.path.expanduser('~'), 'text-fabric-data', 'github', 'ETCBC',
                            'bhsa', 'tf', '2021')

# (source lex, sp) -> (BHSA lex or None for a new lexeme, reason)
OVERRIDES = {
    ('QL==', 'subs'): ('QWL/', 'Siloam “the voice of a man”: BHSA QWL/ voice, not QL=/ lightness'),
    ('QRB=', 'subs'): ('QRB/', 'Mesha “in the midst of the town”: BHSA QRB/ interior'),
    ('GBH==', 'subs'): ('GBH=/', 'Siloam “the height of the rock”: BHSA GBH=/ height'),
    ('GD', 'nmpr'): ('GD==/', 'Mesha “the men of Gad”: BHSA GD==/ Gad'),
    ('>T=', 'prep'): ('>T==', '“with” (m>t, >ty): BHSA >T== together with'),
    ('NQBH=', 'subs'): (None, 'Siloam “tunnel, breakthrough”, not BHSA NQBH/ female'),
    ('QR==', 'subs'): (None, 'Mesha qr “town”, not BHSA QR/ cold'),
    ('QRXH=', 'subs'): (None, 'Mesha Qarhoh (sanctuary), not BHSA QRXH/ baldness'),
    ('MLKH==', 'subs'): (None, 'Deir Alla, distinct homonym in the source, not BHSA MLKH/ queen'),
    ('MLK=====', 'subs'): (None, 'Deir Alla, distinct homonym in the source, not BHSA MLK/ king'),
    ('JWN==', 'subs'): (None, 'Deir Alla, distinct homonym in the source, not BHSA JWN/ sediment'),
    ('<J=', 'subs'): (None, 'Mesha, distinct homonym in the source, not BHSA <J/ heap'),
}

NEW_GLOSSES = {
    '<CTR': 'Ashtar', '<CTR=': 'Ashtar', '>CJHW': 'Ashyahu', '>CWX': 'reservoir',
    '>MRJW': 'Amaryau', '>SM=': 'store', '>SM==': 'Asam', 'B<LM<N': 'Baal-meon',
    'CDJN': 'Shadday-gods', 'CXRT': 'dawn', 'DBLTN': 'Diblathan', 'DJBNJ': 'Dibonite',
    'DJBWN': 'Dibon', 'HWC<JHW': 'Hoshayahu', 'J>WC': 'Yaush', 'JW<FH': 'Yoasah',
    'KMCJT': 'Kemoshyat', 'MHDB>': 'Medeba', 'NQBH=': 'tunnel', 'NXMJHW': 'Nahmiyahu',
    'QR==': 'town', 'QRJTN': 'Kiriathan', 'QRXH=': 'Qarhoh', 'XWRNN': 'Horonen',
    'XYB=': 'hewer',
}
UNCERTAIN = '<uncertain>'
NAME_SUFFIX = {'subs': '/', 'adjv': '/', 'nmpr': '/', 'verb': '['}


def strip_marks(lex):
    return re.sub(r'[/\[]', '', lex)


def consonants(lex):
    return re.sub(r'[/\[=]', '', lex)


def main():
    bhsa = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_BHSA
    api = Fabric(locations=bhsa, silent='deep').load('otype lex sp gloss language', silent='deep')
    F = api.F
    sp_of = collections.defaultdict(collections.Counter)
    for w in F.otype.s('word'):
        if F.language.v(w) == 'Hebrew':
            sp_of[F.lex.v(w)][F.sp.v(w)] += 1
    gloss = {F.lex.v(n): F.gloss.v(n) for n in F.otype.s('lex') if F.language.v(n) == 'Hebrew'}
    by_cons = collections.defaultdict(list)
    for lex in sp_of:
        by_cons[consonants(lex)].append(lex)
    all_bhsa = set(sp_of)

    with open(WORDS, encoding='utf-8', newline='') as fh:
        words = list(csv.DictReader(fh, delimiter='\t', quoting=csv.QUOTE_NONE))
    pairs = collections.Counter((w['lex'], w['sp']) for w in words if w['ls'] != 'sffx')
    forms = collections.defaultdict(collections.Counter)
    for w in words:
        forms[(w['lex'], w['sp'])][w['g_word']] += 1

    rows = []
    for (lex, sp), n in sorted(pairs.items()):
        if lex == '=':
            rows.append((lex, sp, n, '', 'placeholder', '', 'unidentified letters'))
            continue
        cands = [c for c in by_cons.get(consonants(lex), []) if sp_of[c][sp] > 0]
        exact = [c for c in cands if strip_marks(c) == lex]
        if (lex, sp) in OVERRIDES:
            target, reason = OVERRIDES[(lex, sp)]
            method = 'manual' if target else 'new'
        elif len(exact) == 1:
            target, method, reason = exact[0], 'exact', ''
        elif len(cands) == 1:
            target, method, reason = cands[0], 'base', ''
        else:
            target, method, reason = None, 'new', ''
        if target is None:
            m = re.match(r'^(.*?)(=*)$', lex)
            stem, eq = m.group(1), m.group(2)
            suffix = NAME_SUFFIX.get(sp, '')
            target = stem + eq + suffix
            while target in all_bhsa:
                eq += '='
                target = stem + eq + suffix
            g = NEW_GLOSSES.get(lex, UNCERTAIN)
        else:
            g = gloss.get(target, '')
        rows.append((lex, sp, n, target, method, g, reason))

    with open(OUT, 'w', encoding='utf-8', newline='') as fh:
        out = csv.writer(fh, delimiter='\t', lineterminator='\n', quoting=csv.QUOTE_NONE)
        out.writerow(['src_lex', 'sp', 'occurrences', 'lex', 'method', 'gloss', 'note',
                      'forms'])
        for r in rows:
            out.writerow(list(r) + [','.join(sorted(forms[(r[0], r[1])]))])

    c = collections.Counter(r[4] for r in rows)
    print(f'{len(rows)} (lex, sp) pairs: {dict(c)}')
    targets = collections.Counter(r[3] for r in rows if r[3])
    clashes = {t: n for t, n in targets.items() if n > 1}
    if clashes:
        print('several source lexemes map to one BHSA lexeme (check):')
        for t in clashes:
            print('  ', t, [(r[0], r[1]) for r in rows if r[3] == t])


if __name__ == '__main__':
    main()
