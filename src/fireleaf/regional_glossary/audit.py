from ..semantics import categories, magnitudes, page_records, toggles, update_impact, use_filters
from .contracts import Field, live


def regional_glossary_distribution(records):
    snapshot = {}
    alias_samples = (item['alias'] for item in records)
    snapshot['alias'] = categories(alias_samples)
    family_samples = (item['family'] for item in records)
    snapshot['family'] = categories(family_samples)
    region_samples = (item['region'] for item in records)
    snapshot['region'] = categories(region_samples)
    priority_samples = (item['priority'] for item in records)
    snapshot['priority'] = magnitudes(priority_samples)
    return snapshot


def review(previous, proposed):
    impact = update_impact(previous, proposed, metrics=regional_glossary_distribution)
    impact["prior_warnings"] = regional_glossary_warnings(previous)
    impact["current_warnings"] = regional_glossary_warnings(proposed)
    return impact


def regional_glossary_warnings(entries):
    warnings = []
    for entry in entries:
        signals = []
        if not any(character.isdigit() for character in entry['alias']):
            signals.append('model_alias_missing_number')
        if not 0 <= entry['priority'] <= 100:
            signals.append('out_of_range_dictionary_priority')
        if entry['alias'].casefold() == entry['family'].casefold():
            signals.append('family_matches_raw_alias')
        if signals:
            warnings.append({'id': entry['id'], 'conditions': signals})
    return warnings


def regional_glossary_filters(record, query):
    if 'alias' in query and record.get('alias') != query['alias']:
        return False
    if 'family' in query and record.get('family') != query['family']:
        return False
    if 'region' in query and record.get('region') != query['region']:
        return False
    if 'priority_minimum' in query:
        threshold = query['priority_minimum']
        if 'priority' not in record or record['priority'] < threshold:
            return False
    if 'priority_maximum' in query:
        threshold = query['priority_maximum']
        if 'priority' not in record or record['priority'] > threshold:
            return False
    return True


def normalize_regional_glossary_filters(options):
    filters = {}
    if 'alias' in options:
        filters['alias'] = Field('alias', 'text', True).parse(options['alias'])
    if 'family' in options:
        filters['family'] = Field('family', 'text', True).parse(options['family'])
    if 'region' in options:
        filters['region'] = Field('region', 'text', True).parse(options['region'])
    if 'priority_minimum' in options:
        filters['priority_minimum'] = Field('priority_minimum', 'integer', True).parse(options['priority_minimum'])
    if 'priority_maximum' in options:
        filters['priority_maximum'] = Field('priority_maximum', 'integer', True).parse(options['priority_maximum'])
    if 'priority_minimum' in filters and 'priority_maximum' in filters:
        if filters['priority_minimum'] > filters['priority_maximum']:
            raise ValueError('priority:invalid_range')
    return filters


def browse(rows, options, at):
    offset, limit, after_id = use_filters(options, {
        'alias',
        'family',
        'region',
        'priority_minimum',
        'priority_maximum',
    })
    query = normalize_regional_glossary_filters(options)
    matching = [record for record in rows if live(record, at) and regional_glossary_filters(record, query)]
    return page_records(matching, offset, limit, after_id)
