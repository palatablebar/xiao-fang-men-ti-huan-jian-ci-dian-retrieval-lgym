from ..semantics import categories, magnitudes, page_records, toggles, update_impact, use_filters
from .contracts import Field, live


def frame_certification_distribution(records):
    snapshot = {}
    part_samples = (item['part'] for item in records)
    snapshot['part'] = categories(part_samples)
    rating_samples = (item['rating'] for item in records)
    snapshot['rating'] = magnitudes(rating_samples)
    certificate_samples = (item['certificate'] for item in records)
    snapshot['certificate'] = categories(certificate_samples)
    status_samples = (item['status'] for item in records)
    snapshot['status'] = categories(status_samples)
    return snapshot


def review(previous, proposed):
    impact = update_impact(previous, proposed, metrics=frame_certification_distribution)
    impact["prior_warnings"] = frame_certification_warnings(previous)
    impact["current_warnings"] = frame_certification_warnings(proposed)
    return impact


def frame_certification_warnings(entries):
    warnings = []
    for entry in entries:
        signals = []
        if entry['rating'] not in {30,45,60,90,120,180,240}:
            signals.append('unrecognized_fire_interval')
        if entry['status'] not in {'active','revoked'}:
            signals.append('certificate_state_requires_review')
        if any(character.isspace() for character in entry['certificate']):
            signals.append('certificate_key_contains_space')
        if signals:
            warnings.append({'id': entry['id'], 'conditions': signals})
    return warnings


def frame_certification_filters(record, query):
    if 'part' in query and record.get('part') != query['part']:
        return False
    if 'rating_minimum' in query:
        threshold = query['rating_minimum']
        if 'rating' not in record or record['rating'] < threshold:
            return False
    if 'rating_maximum' in query:
        threshold = query['rating_maximum']
        if 'rating' not in record or record['rating'] > threshold:
            return False
    if 'certificate' in query and record.get('certificate') != query['certificate']:
        return False
    if 'status' in query and record.get('status') != query['status']:
        return False
    return True


def normalize_frame_certification_filters(options):
    filters = {}
    if 'part' in options:
        filters['part'] = Field('part', 'text', True).parse(options['part'])
    if 'rating_minimum' in options:
        filters['rating_minimum'] = Field('rating_minimum', 'integer', True).parse(options['rating_minimum'])
    if 'rating_maximum' in options:
        filters['rating_maximum'] = Field('rating_maximum', 'integer', True).parse(options['rating_maximum'])
    if 'rating_minimum' in filters and 'rating_maximum' in filters:
        if filters['rating_minimum'] > filters['rating_maximum']:
            raise ValueError('rating:invalid_range')
    if 'certificate' in options:
        filters['certificate'] = Field('certificate', 'text', True).parse(options['certificate'])
    if 'status' in options:
        filters['status'] = Field('status', 'text', True).parse(options['status'])
    return filters


def browse(rows, options, at):
    offset, limit, after_id = use_filters(options, {
        'part',
        'rating_minimum',
        'rating_maximum',
        'certificate',
        'status',
    })
    query = normalize_frame_certification_filters(options)
    matching = [record for record in rows if live(record, at) and frame_certification_filters(record, query)]
    return page_records(matching, offset, limit, after_id)
