"""General tests of the latest release in tf/ (run with: pytest tests/test_general.py).

They need only the release and docs/: not the BHSA, and not the intermediate files of the
pipeline (those are checked by tests/check_*.py during a build).
"""

import csv
import os

import pytest
from tf.fabric import Fabric

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TF_DIR = os.path.join(ROOT, 'tf')
LATEST = sorted(os.listdir(TF_DIR), key=lambda v: tuple(int(p) for p in v.split('.')))[-1]

# Value sets of the BHSA (version 2021), and the extensions this dataset needs (see
# docs/feature_documentation.md).
BHSA_VALUES = {
    'sp': {'adjv', 'advb', 'art', 'conj', 'inrg', 'intj', 'nega', 'nmpr', 'prde', 'prep', 'prin',
           'prps', 'subs', 'verb'},
    'vs': {'NA', 'afel', 'etpa', 'etpe', 'haf', 'hif', 'hit', 'hof', 'hotp', 'hsht', 'htpa',
           'htpe', 'htpo', 'nif', 'nit', 'pael', 'pasq', 'peal', 'peil', 'piel', 'poal', 'poel',
           'pual', 'qal', 'shaf', 'tif'},
    'vt': {'NA', 'impf', 'impv', 'infa', 'infc', 'perf', 'ptca', 'ptcp', 'wayq'},
    'ps': {'NA', 'p1', 'p2', 'p3', 'unknown'},
    'nu': {'NA', 'du', 'pl', 'sg', 'unknown'},
    'gn': {'NA', 'f', 'm', 'unknown'},
    'st': {'NA', 'a', 'c', 'e'},
    'prs': {'H', 'H=', 'HJ', 'HM', 'HN', 'HW', 'HWN', 'J', 'K', 'K=', 'KM', 'KN', 'KWN', 'M', 'MW',
            'N', 'N>', 'NJ', 'NW', 'W', 'absent', 'n/a'},
}
BHSA_PHRASE = {
    'typ': {'AdjP', 'AdvP', 'CP', 'DPrP', 'IPrP', 'InjP', 'InrP', 'NP', 'NegP', 'PP', 'PPrP',
            'PrNP', 'VP'},
    'function': {'Adju', 'Cmpl', 'Conj', 'EPPr', 'ExsS', 'Exst', 'Frnt', 'IntS', 'Intj', 'Loca',
                 'ModS', 'Modi', 'NCoS', 'NCop', 'Nega', 'Objc', 'PrAd', 'PrcS', 'PreC', 'PreO',
                 'PreS', 'Pred', 'PtcO', 'Ques', 'Rela', 'Subj', 'Supp', 'Time', 'Voct'},
}
EXTENSIONS = {
    'sp': {'unknown'},       # unidentified letters and fragments
    'prs': {'KJ', 'WH'},     # suffix spellings not found in the Hebrew Bible
    'function': {'Unkn'},   # phrases of unidentified letters, as in etcbc/extrabiblical
}
NON_WORD_SIGNS = {'sep', 'num'}


@pytest.fixture(scope='module')
def api():
    return Fabric(locations=os.path.join(TF_DIR, LATEST), silent='deep').loadAll(silent='deep')


def read_tsv(name):
    with open(os.path.join(ROOT, 'docs', name), encoding='utf-8', newline='') as fh:
        return list(csv.DictReader(fh, delimiter='\t', quoting=csv.QUOTE_NONE))


def test_version(api):
    assert api.TF.features['otype'].metaData['version'] == LATEST


def test_every_sign_in_one_line_and_inscription(api):
    F, L = api.F, api.L
    for s in F.otype.s('sign'):
        assert len(L.u(s, 'line')) == 1, s
        assert len(L.u(s, 'inscription')) == 1, s


def test_signs_in_words(api):
    F, L = api.F, api.L
    for s in F.otype.s('sign'):
        n = len(L.u(s, 'word'))
        assert n == (0 if F.type.v(s) in NON_WORD_SIGNS else 1), s


def test_words_spell_g_cons(api):
    F, L = api.F, api.L
    for w in F.otype.s('word'):
        signs = L.d(w, 'sign')
        assert signs, w
        assert ''.join(F.sign.v(s) for s in signs) == (F.g_cons.v(w) or ''), w


def test_line_numbers_go_up(api):
    F, L = api.F, api.L
    for ins in F.otype.s('inscription'):
        nums = [F.line.v(ln) for ln in L.d(ins, 'line')]
        assert nums == sorted(nums) and len(set(nums)) == len(nums), F.inscription.v(ins)


def test_inscriptions_as_documented(api):
    F = api.F
    rows = read_tsv('inscriptions.tsv')
    assert [F.inscription.v(i) for i in F.otype.s('inscription')] == \
        [r['inscription'] for r in rows]
    for i, r in zip(F.otype.s('inscription'), rows):
        assert F.annotation.v(i) == r['annotation']
        assert F.site.v(api.L.u(i, 'site')[0]) == r['site']


def test_syntax_only_where_annotated(api):
    F, L = api.F, api.L
    for ins in F.otype.s('inscription'):
        syntax = F.annotation.v(ins) == 'syntax'
        for w in L.d(ins, 'word'):
            for t in ('phrase_atom', 'phrase', 'clause', 'sentence'):
                assert len(L.u(w, t)) == (1 if syntax else 0), (F.inscription.v(ins), w, t)


@pytest.mark.parametrize('feature', sorted(BHSA_VALUES))
def test_word_values_in_bhsa(api, feature):
    allowed = BHSA_VALUES[feature] | EXTENSIONS.get(feature, set())
    found = {api.Fs(feature).v(w) for w in api.F.otype.s('word')}
    assert found <= allowed, found - allowed


@pytest.mark.parametrize('feature', sorted(BHSA_PHRASE))
def test_phrase_values_in_bhsa(api, feature):
    allowed = BHSA_PHRASE[feature] | EXTENSIONS.get(feature, set())
    found = {api.Fs(feature).v(p) for p in api.F.otype.s('phrase')}
    assert found <= allowed, found - allowed


def test_no_suffix_words(api):
    F = api.F
    assert not [w for w in F.otype.s('word') if F.ls.v(w) == 'sffx']


def test_suffix_features_agree(api):
    F = api.F
    for w in F.otype.s('word'):
        has = F.prs.v(w) not in ('absent', 'n/a')
        assert has == bool(F.g_prs.v(w)), w
        assert has == (F.prs_ps.v(w) != 'NA'), w


def test_lexemes_documented(api):
    F = api.F
    known = {r['lex'] for r in read_tsv('lex_map.tsv')} | {r['lex'] for r in read_tsv('new_words.tsv')}
    for w in F.otype.s('word'):
        lex = F.lex.v(w)
        if lex:
            assert lex in known, lex
            assert F.gloss.v(w), lex
        else:
            assert F.sp.v(w) == 'unknown', w
