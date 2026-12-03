"""Shared helpers for the pipeline scripts."""

import csv
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INTER = os.path.join(ROOT, 'intermediate')

# The word and object files of each stage. Later stages read the latest one.
STAGES = {
    'p1': {'words': 'words.tsv', 'objects': 'objects.tsv', 'signs': 'signs.tsv'},
    'p3': {'words': 'words_p3.tsv', 'objects': 'objects_p3.tsv', 'signs': 'signs_p3.tsv'},
    # Phase 4 changes only objects
    'p4': {'words': 'words_p3.tsv', 'objects': 'objects_p4.tsv', 'signs': 'signs_p3.tsv'},
    # Phase 5 adds the lines, sign flags and word dividers from Aḥituv (programs/05_align.py)
    'p5': {'words': 'words_p3.tsv', 'objects': 'objects_p4.tsv', 'signs': 'signs_p3.tsv',
           'lines': 'sign_lines_p5.tsv', 'dividers': 'dividers_p5.tsv'},
    # Phase 6 adds the texts that are not in etcbc/extrabiblical (programs/06_new_texts.py);
    # extras: the signs after a word that belong to no word (dividers and numerals)
    'p6': {'words': 'words_p6.tsv', 'objects': 'objects_p4.tsv', 'signs': 'signs_p6.tsv',
           'lines': 'sign_lines_p6.tsv', 'extras': 'extras_p6.tsv'},
}
LATEST = 'p6'


def stage_path(kind, stage=LATEST):
    return os.path.join(INTER, STAGES[stage][kind])


def has(kind, stage=LATEST):
    return kind in STAGES[stage]


def read_tsv(path):
    with open(path, encoding='utf-8', newline='') as fh:
        return list(csv.DictReader(fh, delimiter='\t', quoting=csv.QUOTE_NONE))


def expand(ranges):
    out = []
    for part in ranges.split(','):
        a, _, b = part.partition('-')
        out.extend(range(int(a), int(b or a) + 1))
    return out


def stage_arg(argv):
    """--stage p1 / p3 / p4 / p5 / p6 from the command line; returns (stage, remaining args)."""
    args = list(argv)
    stage = LATEST
    if '--stage' in args:
        i = args.index('--stage')
        stage = args[i + 1]
        del args[i:i + 2]
    if stage not in STAGES:
        raise SystemExit(f'unknown stage {stage}; choose from {", ".join(STAGES)}')
    return stage, args
