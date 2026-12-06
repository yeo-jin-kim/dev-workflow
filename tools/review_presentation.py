"""Read-only review projection; missing observations never become passed gates."""

def binding(report):
    return {key: report.get(key) for key in ('source_sha', 'target_sha', 'reviewed_digest', 'report_id')}


def present(item):
    report = item.get('report') or {}
    item['reviewBinding'] = binding(report) if report else None
    latest = (report.get('verification') or [{}])[-1]
    gates = []
    for index, check in enumerate(latest.get('checks') or []):
        code = check.get('exit_code')
        gates.append({'name': 'Check / 검사 %d' % (index + 1), 'status': 'passed' if code == 0 else 'missing' if code is None else 'failed', 'detail': ' '.join(check.get('argv') or [])})
    if not latest.get('checks'):
        gates.append({'name': 'Contract checks / 계약 검사', 'status': 'missing'})
    for name, value, passed in [('Browser / 브라우저', latest.get('browser', {}).get('status') if latest.get('browser') else None, 'PASS'),
                                ('Independent review / 독립 검토', (report.get('review') or {}).get('verdict'), 'pass'),
                                ('CI', (report.get('ci') or {}).get('status'), 'success')]:
        gates.append({'name': name, 'status': 'missing' if value is None else 'passed' if value == passed else 'failed', 'detail': value})
    item['gateSummary'] = gates
    item['comparison'] = {'beforeRevision': report.get('target_sha'), 'candidateRevision': report.get('source_sha'),
                          'change': report.get('change_summary'), 'diff': report.get('diff_summary'), 'url': report.get('compare_url'),
                          'limits': report.get('limits') or []}
    return item
