from ..semantics import categories, magnitudes, page_records, toggles, update_impact, use_filters
from .contracts import Field, live


def door_plate_distribution(records):
    snapshot = {}
    spelling_samples = (item['spelling'] for item in records)
    snapshot['spelling'] = categories(spelling_samples)
    side_samples = (item['side'] for item in records)
    snapshot['side'] = categories(side_samples)
    precedence_samples = (item['precedence'] for item in records)
    snapshot['precedence'] = magnitudes(precedence_samples)
    return snapshot


def review(previous, proposed):
    impact = update_impact(previous, proposed, metrics=door_plate_distribution)
    impact["prior_warnings"] = door_plate_warnings(previous)
    impact["current_warnings"] = door_plate_warnings(proposed)
    return impact


def door_plate_warnings(entries):
    warnings = []
    for entry in entries:
        signals = []
        if entry['side'] not in {'left','right'}:
            signals.append('invalid_hinge_direction')
        if entry['precedence'] < 0:
            signals.append('unusable_match_priority')
        if entry['spelling'].isalnum() and len(entry['spelling']) < 2:
            signals.append('no_direction_in_spelling')
        if signals:
            warnings.append({'id': entry['id'], 'conditions': signals})
    return warnings


def door_plate_filters(record, query):
    if 'spelling' in query and record.get('spelling') != query['spelling']:
        return False
    if 'side' in query and record.get('side') != query['side']:
        return False
    if 'precedence_minimum' in query:
        threshold = query['precedence_minimum']
        if 'precedence' not in record or record['precedence'] < threshold:
            return False
    if 'precedence_maximum' in query:
        threshold = query['precedence_maximum']
        if 'precedence' not in record or record['precedence'] > threshold:
            return False
    return True


def normalize_door_plate_filters(options):
    filters = {}
    if 'spelling' in options:
        filters['spelling'] = Field('spelling', 'text', True).parse(options['spelling'])
    if 'side' in options:
        filters['side'] = Field('side', 'text', True).parse(options['side'])
    if 'precedence_minimum' in options:
        filters['precedence_minimum'] = Field('precedence_minimum', 'integer', True).parse(options['precedence_minimum'])
    if 'precedence_maximum' in options:
        filters['precedence_maximum'] = Field('precedence_maximum', 'integer', True).parse(options['precedence_maximum'])
    if 'precedence_minimum' in filters and 'precedence_maximum' in filters:
        if filters['precedence_minimum'] > filters['precedence_maximum']:
            raise ValueError('precedence:invalid_range')
    return filters


def browse(rows, options, at):
    offset, limit, after_id = use_filters(options, {
        'spelling',
        'side',
        'precedence_minimum',
        'precedence_maximum',
    })
    query = normalize_door_plate_filters(options)
    matching = [record for record in rows if live(record, at) and door_plate_filters(record, query)]
    return page_records(matching, offset, limit, after_id)
