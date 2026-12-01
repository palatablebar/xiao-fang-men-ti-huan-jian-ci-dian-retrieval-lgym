from ..semantics import categories, magnitudes, page_records, toggles, update_impact, use_filters
from .contracts import Field, live


def repair_intent_distribution(records):
    snapshot = {}
    family_samples = (item['family'] for item in records)
    snapshot['family'] = categories(family_samples)
    model_samples = (item['model'] for item in records)
    snapshot['model'] = categories(model_samples)
    left_ok_samples = (item['left_ok'] for item in records)
    snapshot['left_ok'] = toggles(left_ok_samples)
    right_ok_samples = (item['right_ok'] for item in records)
    snapshot['right_ok'] = toggles(right_ok_samples)
    min_width_samples = (item['min_width'] for item in records)
    snapshot['min_width'] = magnitudes(min_width_samples)
    max_width_samples = (item['max_width'] for item in records)
    snapshot['max_width'] = magnitudes(max_width_samples)
    return snapshot


def review(previous, proposed):
    impact = update_impact(previous, proposed, metrics=repair_intent_distribution)
    impact["prior_warnings"] = repair_intent_warnings(previous)
    impact["current_warnings"] = repair_intent_warnings(proposed)
    return impact


def repair_intent_warnings(entries):
    warnings = []
    for entry in entries:
        signals = []
        if entry['min_width'] > entry['max_width']:
            signals.append('reversed_width_band')
        if not (entry['left_ok'] or entry['right_ok']):
            signals.append('hinge_configuration_disabled')
        if entry['min_width'] < 300 or entry['max_width'] > 3000:
            signals.append('frame_width_outside_stock')
        if signals:
            warnings.append({'id': entry['id'], 'conditions': signals})
    return warnings


def repair_intent_filters(record, query):
    if 'family' in query and record.get('family') != query['family']:
        return False
    if 'model' in query and record.get('model') != query['model']:
        return False
    if 'left_ok' in query and record.get('left_ok') != query['left_ok']:
        return False
    if 'right_ok' in query and record.get('right_ok') != query['right_ok']:
        return False
    if 'min_width_minimum' in query:
        threshold = query['min_width_minimum']
        if 'min_width' not in record or record['min_width'] < threshold:
            return False
    if 'min_width_maximum' in query:
        threshold = query['min_width_maximum']
        if 'min_width' not in record or record['min_width'] > threshold:
            return False
    if 'max_width_minimum' in query:
        threshold = query['max_width_minimum']
        if 'max_width' not in record or record['max_width'] < threshold:
            return False
    if 'max_width_maximum' in query:
        threshold = query['max_width_maximum']
        if 'max_width' not in record or record['max_width'] > threshold:
            return False
    return True


def normalize_repair_intent_filters(options):
    filters = {}
    if 'family' in options:
        filters['family'] = Field('family', 'text', True).parse(options['family'])
    if 'model' in options:
        filters['model'] = Field('model', 'text', True).parse(options['model'])
    if 'left_ok' in options:
        filters['left_ok'] = Field('left_ok', 'flag', True).parse(options['left_ok'])
    if 'right_ok' in options:
        filters['right_ok'] = Field('right_ok', 'flag', True).parse(options['right_ok'])
    if 'min_width_minimum' in options:
        filters['min_width_minimum'] = Field('min_width_minimum', 'integer', True).parse(options['min_width_minimum'])
    if 'min_width_maximum' in options:
        filters['min_width_maximum'] = Field('min_width_maximum', 'integer', True).parse(options['min_width_maximum'])
    if 'min_width_minimum' in filters and 'min_width_maximum' in filters:
        if filters['min_width_minimum'] > filters['min_width_maximum']:
            raise ValueError('min_width:invalid_range')
    if 'max_width_minimum' in options:
        filters['max_width_minimum'] = Field('max_width_minimum', 'integer', True).parse(options['max_width_minimum'])
    if 'max_width_maximum' in options:
        filters['max_width_maximum'] = Field('max_width_maximum', 'integer', True).parse(options['max_width_maximum'])
    if 'max_width_minimum' in filters and 'max_width_maximum' in filters:
        if filters['max_width_minimum'] > filters['max_width_maximum']:
            raise ValueError('max_width:invalid_range')
    return filters


def browse(rows, options, at):
    offset, limit, after_id = use_filters(options, {
        'family',
        'model',
        'left_ok',
        'right_ok',
        'min_width_minimum',
        'min_width_maximum',
        'max_width_minimum',
        'max_width_maximum',
    })
    query = normalize_repair_intent_filters(options)
    matching = [record for record in rows if live(record, at) and repair_intent_filters(record, query)]
    return page_records(matching, offset, limit, after_id)
