"""Generate the public edition's course JSON and offline browser payload."""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BOOK = {
    'name': 'The C Programming Language, 2nd ed. (K&R)',
    'category': 'Optional book',
    'url': 'https://www.pearson.com/en-ca/subject-catalog/p/c-programming-language/P200000000368/9780131103627',
    'note': 'Brian W. Kernighan and Dennis M. Ritchie. ISBN 9780131103627. Borrow or use your own copy. The complete C Foundry course works without it.',
}


def build_course():
    weeks = []
    days = []
    sessions = (
        ('Predict', 'Write the expected result before using the terminal.'),
        ('Trace', 'Track the state after each meaningful step.'),
        ('Try', 'Run one small example and compare it with your prediction.'),
        ('Test', 'Choose a boundary case and explain what could go wrong.'),
        ('Debug', 'Record the earliest mismatch and change one thing at a time.'),
        ('Explain', 'Write what passed, what remains uncertain, and a fresh test.'),
    )
    rows = [line for line in (ROOT / 'course.txt').read_text().splitlines()
            if line.strip() and not line.startswith('#')]
    if len(rows) != 24:
        raise ValueError('Expected 24 weeks')
    for week_id, row in enumerate(rows, 1):
        track, title, aim, *drills = row.split('|')
        if len(drills) != 6:
            raise ValueError(f'Week {week_id} needs six sessions')
        day_ids = []
        for weekday, drill in enumerate(drills, 1):
            day_title, task = drill.split(': ', 1)
            session, journal = sessions[weekday - 1]
            day_id = len(days) + 1
            day_ids.append(day_id)
            days.append({
                'id': day_id, 'week': week_id, 'weekday': weekday, 'track': track,
                'title': day_title, 'summary': aim, 'concepts': [title, session],
                'isCheckpoint': weekday == 6,
                'reference': 'C Foundry practice. The Library lists optional references',
                'challenges': [
                    {'kind': session, 'title': day_title, 'prompt': task[0].upper() + task[1:]},
                    {'kind': 'Notebook', 'title': 'Keep one observation', 'prompt': journal},
                ],
            })
        weeks.append({
            'id': week_id, 'track': track, 'title': title, 'goal': aim,
            'deliverable': 'A graded submission and one worked test in your notes.',
            'dayIds': day_ids,
        })
    return {'version': 'public-1', 'weeks': weeks, 'days': days, 'resources': [BOOK]}


def write_course(destination):
    course = build_course()
    (destination / 'curriculum.json').write_text(
        json.dumps(course, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    (destination / 'curriculum.js').write_text(
        'window.CFORM_DATA = ' + json.dumps(course, ensure_ascii=False, separators=(',', ':'))
        + ';\n', encoding='utf-8')


if __name__ == '__main__':
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument('destination', type=Path)
    write_course(parser.parse_args().destination)
