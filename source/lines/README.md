# Line files: Aḥituv's diplomatic transcriptions

One file per inscription, named after the `inscription` label in `docs/inscriptions.tsv`
(spaces → `_`, `ʿ` left out). Each file holds the diplomatic transcription in square script that
Aḥituv, *Echoes from the Past* (Carta, Jerusalem 2008), prints before his pointed text,
transcribed by hand from the page images and checked line by line against the page.

For the texts of `etcbc/extrabiblical`, only facts about the inscription are taken from it:
the line division, the word dividers and which letters are damaged, lost or erroneous. The
letters of the dataset remain those of 0.2; `programs/05_align.py` compares them with these
files and reports every difference.

For the texts that 0.2 does not have (Phase 6: the rows of `docs/inscriptions.tsv` without
`src_book`), the file is the text itself: its letters are the letters of the dataset
(`programs/06_new_texts.py`). Letters that Aḥituv restores only in his pointed text are added
in brackets, as noted at the top of each file. In these files `F` (שׂ) is written where the
word has śin; `C` stays for שׁ and where Aḥituv's text gives no ground to decide.

## Format

```
# comment
@page 22                      printed page in Aḥituv
1	[...] HNQBH. WZH. HJH. DBR. HNQBH. B<WD [...]
2	HGRZN. >C. >L. R<W. ...
```

Each line: the line number (as Aḥituv numbers it, or counted), a tab, the text in logical
(right-to-left reading) order, in ETCBC transcription:

| mark | meaning (Aḥituv, "Standard Marks", pp. 14–15) |
|---|---|
| `> B G D H W Z X V J K L M N S < P Y Q R C T` | letters (C for שׁ/שׂ: Aḥituv's square text does not distinguish them) |
| `?` after a letter | dot above the letter: damaged or uncertain |
| `.` | word divider |
| `\|` | section divider: a vertical stroke (Mesha) |
| space | word boundary without a divider |
| `[...]` | lost text, length not given (Aḥituv's empty brackets) |
| `[ABC]` | lost letters, restored by Aḥituv in the diplomatic text |
| `...` | inside brackets: lost letters of unknown number, e.g. `[J...]` (one restored letter, then more lost) |
| `«ABC»` | letters omitted by the scribe, restored (Aḥituv `< >`) |
| `{ABC}` | letters written by mistake (Aḥituv `{ }`) |
| `/` | vacat (a space left empty on purpose) |
| `$` | a numeral or measure sign (strokes, hieratic numerals, the *kor* sign ⊢); 0.2 writes it out in letters |
| `$50` | the same, with its value (texts of Phase 6: the sign gets this value; `$50?` uncertain) |
| `-` | at the end of a line: the word goes on in the next line (texts of Phase 6) |
| `(ABC)` | letters an editor adds to complete an abbreviation, e.g. `B(T)` for ב = בת |

Every line is written with its own brackets: a bracket that Aḥituv opens at the end of a line
and closes on the next is closed at the end of the first line and opened again on the next.

`«»` is used instead of `< >` because `<` and `>` are letters (ʿayin, ʾalef) in the ETCBC
transcription.

Letters of 0.2 that stand for a `$` sign or fill a `( )` abbreviation are not on the object;
they get the sign flag `sup` (supplied). One `$` may stand for a group of signs written
together (`///` = 3), and it may cover more than one word of 0.2 (`HJN CLCH`).

In the texts of Phase 6 there are no letters of 0.2 to supply: a `$` becomes a sign of its own
(type `num`), after the word before it and outside every word, like a divider. Words are taken
from `docs/new_words.tsv`; a word ends at a space, a divider, a gap, a numeral or the end of a
line, unless the line ends in `-`.
