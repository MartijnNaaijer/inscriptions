"""Parser for the line files in source/lines/ (format: source/lines/README.md).

parse(path) returns the tokens of a file, in text order:

    ('L', letter, line, unc, kind)   a letter; kind: plain, rec ([ ]), cor (« »), rem ({ }),
                                     sup (( )); unc: a dot above it (?)
    ('G', line)                      a gap of unknown length (... inside brackets)
    ('N', line, value, unc)          a numeral or measure sign ($, or $50 with its value)
    ('D', line, mark)                a word divider: . (dot) or | (stroke)
    ('S', line)                      a space: a word boundary without a divider (also / vacat)
    ('E', line, continued)           the end of a line; continued: the line ends in -, the
                                     word goes on in the next line

and pages(path) the printed page of each line (from the @page lines).
"""

LETTERS = set('>BGDHWZXVJKLMNS<PYQRCFT')
OPEN = {'[': 'rec', '«': 'cor', '{': 'rem', '(': 'sup'}
CLOSE = {']', '»', '}', ')'}


def file_name(inscription):
    return inscription.replace('ʿ', '').replace(' ', '_') + '.txt'


def numbered_lines(path):
    page = ''
    with open(path, encoding='utf-8') as fh:
        for raw in fh:
            raw = raw.rstrip('\n')
            if raw.startswith('@page'):
                page = raw.split()[1]
                continue
            if not raw.strip() or raw.startswith('#'):
                continue
            num, _, text = raw.partition('\t')
            yield num.strip(), text, page


def pages(path):
    return {line: page for line, _, page in numbered_lines(path)}


def parse(path):
    tokens = []
    for line, text, _ in numbered_lines(path):
        text = text.rstrip()
        continued = text.endswith('-')
        if continued:
            text = text[:-1].rstrip()
        kind = 'plain'
        i = 0
        while i < len(text):
            ch = text[i]
            if text.startswith('...', i):
                tokens.append(('G', line))
                i += 3
                continue
            if ch in OPEN:
                kind = OPEN[ch]
            elif ch in CLOSE:
                kind = 'plain'
            elif ch == '$':
                j = i + 1
                while j < len(text) and text[j].isdigit():
                    j += 1
                unc = text[j:j + 1] == '?'
                tokens.append(('N', line, text[i + 1:j], unc))
                i = j + (1 if unc else 0)
                continue
            elif ch in '.|':
                tokens.append(('D', line, ch))
            elif ch in LETTERS:
                unc = text[i + 1:i + 2] == '?'
                tokens.append(('L', ch, line, unc, kind))
                if unc:
                    i += 1
            elif ch in ' /':
                tokens.append(('S', line))
            else:
                raise ValueError(f'{path}: line {line}: unexpected character {ch!r}')
            i += 1
        tokens.append(('E', line, continued))
    return tokens
