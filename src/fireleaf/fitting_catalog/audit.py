from ..semantics import categories, magnitudes, page_records, toggles, update_impact, use_filters
from .contracts import Field, live


def fitting_catalog_distribution(records):
    snapshot = {}
    profile_samples = (item['profile'] for item in records)
    snapshot['profile'] = categories(profile_samples)
    model_samples = (item['model'] for item in records)
    snapshot['model'] = categories(model_samples)
    holes_samples = (item['holes'] for item in records)
    snapshot['holes'] = magnitudes(holes_samples)
    lead_hours_samples = (item['lead_hours'] for item in records)
    snapshot['lead_hours'] = magnitudes(lead_hours_samples)
    quantity_samples = (item['quantity'] for item in records)
    snapshot['quantity'] = magnitudes(quantity_samples)
    return snapshot


def review(previous, proposed):
    impact = update_impact(previous, proposed, metrics=fitting_catalog_distribution)
    impact["prior_warnings"] = fitting_catalog_warnings(previous)
    impact["current_warnings"] = fitting_catalog_warnings(proposed)
    return impact


def fitting_catalog_warnings(entries):
    warnings = []
    for entry in entries:
        signals = []
        if entry['quantity'] == 0 and entry['lead_hours'] > 0:
            signals.append('lead_time_without_stock')
        if not 20 <= entry['holes'] <= 500:
            signals.append('part_holes_outside_workshop_guide')
        if entry['lead_hours'] < 0 or entry['quantity'] < 0:
            signals.append('negative_part_supply')
        if signals:
            warnings.append({'id': entry['id'], 'conditions': signals})
    return warnings


def fitting_catalog_filters(record, query):
    if 'profile' in query and record.get('profile') != query['profile']:
        return False
    if 'model' in query and record.get('model') != query['model']:
        return False
    if 'holes_minimum' in query:
        threshold = query['holes_minimum']
        if 'holes' not in record or record['holes'] < threshold:
            return False
    if 'holes_maximum' in query:
        threshold = query['holes_maximum']
        if 'holes' not in record or record['holes'] > threshold:
            return False
    if 'lead_hours_minimum' in query:
        threshold = query['lead_hours_minimum']
        if 'lead_hours' not in record or record['lead_hours'] < threshold:
            return False
    if 'lead_hours_maximum' in query:
        threshold = query['lead_hours_maximum']
        if 'lead_hours' not in record or record['lead_hours'] > threshold:
            return False
    if 'quantity_minimum' in query:
        threshold = query['quantity_minimum']
        if 'quantity' not in record or record['quantity'] < threshold:
            return False
    if 'quantity_maximum' in query:
        threshold = query['quantity_maximum']
        if 'quantity' not in record or record['quantity'] > threshold:
            return False
    return True


def normalize_fitting_catalog_filters(options):
    filters = {}
    if 'profile' in options:
        filters['profile'] = Field('profile', 'text', True).parse(options['profile'])
    if 'model' in options:
        filters['model'] = Field('model', 'text', True).parse(options['model'])
    if 'holes_minimum' in options:
        filters['holes_minimum'] = Field('holes_minimum', 'integer', True).parse(options['holes_minimum'])
    if 'holes_maximum' in options:
        filters['holes_maximum'] = Field('holes_maximum', 'integer', True).parse(options['holes_maximum'])
    if 'holes_minimum' in filters and 'holes_maximum' in filters:
        if filters['holes_minimum'] > filters['holes_maximum']:
            raise ValueError('holes:invalid_range')
    if 'lead_hours_minimum' in options:
        filters['lead_hours_minimum'] = Field('lead_hours_minimum', 'integer', True).parse(options['lead_hours_minimum'])
    if 'lead_hours_maximum' in options:
        filters['lead_hours_maximum'] = Field('lead_hours_maximum', 'integer', True).parse(options['lead_hours_maximum'])
    if 'lead_hours_minimum' in filters and 'lead_hours_maximum' in filters:
        if filters['lead_hours_minimum'] > filters['lead_hours_maximum']:
            raise ValueError('lead_hours:invalid_range')
    if 'quantity_minimum' in options:
        filters['quantity_minimum'] = Field('quantity_minimum', 'integer', True).parse(options['quantity_minimum'])
    if 'quantity_maximum' in options:
        filters['quantity_maximum'] = Field('quantity_maximum', 'integer', True).parse(options['quantity_maximum'])
    if 'quantity_minimum' in filters and 'quantity_maximum' in filters:
        if filters['quantity_minimum'] > filters['quantity_maximum']:
            raise ValueError('quantity:invalid_range')
    return filters


def browse(rows, options, at):
    offset, limit, after_id = use_filters(options, {
        'profile',
        'model',
        'holes_minimum',
        'holes_maximum',
        'lead_hours_minimum',
        'lead_hours_maximum',
        'quantity_minimum',
        'quantity_maximum',
    })
    query = normalize_fitting_catalog_filters(options)
    matching = [record for record in rows if live(record, at) and fitting_catalog_filters(record, query)]
    return page_records(matching, offset, limit, after_id)
