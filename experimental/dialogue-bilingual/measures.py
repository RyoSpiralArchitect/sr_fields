"""Surface observations for the bilingual comparison."""
import re

NAMES = ('question','ascii_question','fullwidth_question','kana')
KANA = re.compile(r'[\u3041-\u3096\u30a1-\u30fa]')


def measures(text):
    ascii_mark = '?' in text
    wide_mark = '？' in text
    return dict(question=int(ascii_mark or wide_mark),ascii_question=int(ascii_mark),
                fullwidth_question=int(wide_mark),kana=int(bool(KANA.search(text))))
