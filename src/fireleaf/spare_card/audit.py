from ..semantics import categories, magnitudes, page_records, toggles, update_impact, use_filters
from .contracts import Field, live


def spare_card_distribution(records):
    snapshot = {}
    region_samples = (item['region'] for item in records)
    snapshot['region'] = categories(region_samples)
    max_lead_samples = (item['max_lead'] for item in records)
    snapshot['max_lead'] = magnitudes(max_lead_samples)
    instruction_samples = (item['instruction'] for item in records)
    snapshot['instruction'] = categories(instruction_samples)
    return snapshot


def review(previous, proposed):
    impact = update_impact(previous, proposed, metrics=spare_card_distribution)
    impact["prior_warnings"] = spare_card_warnings(previous)
    impact["current_warnings"] = spare_card_warnings(proposed)
    return impact


def spare_card_warnings(entries):
    warnings = []
    for entry in entries:
        signals = []
        if not 0 <= entry['max_lead'] <= 240:
            signals.append('regional_sla_invalid')
        if len(entry['instruction']) < 4:
            signals.append('installation_instruction_incomplete')
        if entry['region'] == '*':
            signals.append('global_spare_policy_disallowed')
        if signals:
            warnings.append({'id': entry['id'], 'conditions': signals})
    return warnings


def spare_card_filters(record, query):
    if 'region' in query and record.get('region') != query['region']:
        return False
    if 'max_lead_minimum' in query:
        threshold = query['max_lead_minimum']
        if 'max_lead' not in record or record['max_lead'] < threshold:
            return False
    if 'max_lead_maximum' in query:
        threshold = query['max_lead_maximum']
        if 'max_lead' not in record or record['max_lead'] > threshold:
            return False
    if 'instruction' in query and record.get('instruction') != query['instruction']:
        return False
    return True


def normalize_spare_card_filters(options):
    filters = {}
    if 'region' in options:
        filters['region'] = Field('region', 'text', True).parse(options['region'])
    if 'max_lead_minimum' in options:
        filters['max_lead_minimum'] = Field('max_lead_minimum', 'integer', True).parse(options['max_lead_minimum'])
    if 'max_lead_maximum' in options:
        filters['max_lead_maximum'] = Field('max_lead_maximum', 'integer', True).parse(options['max_lead_maximum'])
    if 'max_lead_minimum' in filters and 'max_lead_maximum' in filters:
        if filters['max_lead_minimum'] > filters['max_lead_maximum']:
            raise ValueError('max_lead:invalid_range')
    if 'instruction' in options:
        filters['instruction'] = Field('instruction', 'text', True).parse(options['instruction'])
    return filters


def browse(rows, options, at):
    offset, limit, after_id = use_filters(options, {
        'region',
        'max_lead_minimum',
        'max_lead_maximum',
        'instruction',
    })
    query = normalize_spare_card_filters(options)
    matching = [record for record in rows if live(record, at) and spare_card_filters(record, query)]
    return page_records(matching, offset, limit, after_id)
