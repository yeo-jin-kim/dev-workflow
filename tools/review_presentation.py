"""Read-only review projection; missing observations never become passed gates."""

def binding(report):
    return {key: report.get(key) for key in ('source_sha', 'target_sha', 'reviewed_digest', 'report_id')}


def category(item):
    """Navigation only; never changes dispatch, acceptance or proof authority."""
    if item.get('canRetest'):
        note = item.get('retest') or {}
        report = item.get('report') or {}
        if (report.get('source_sha') and report.get('reviewed_digest') and not note.get('guide_stale') and note.get('decision') == 'pass' and note.get('source_sha') == report.get('source_sha')
                and (note.get('candidate_digest') if item.get('kind') == 'work_item' else note.get('candidate_digest', report.get('reviewed_digest'))) == report.get('reviewed_digest')):
            return 'reviewed'
        return 'review'
    if item.get('status') in {'queued', 'running', 'delivering', 'quality_improving', 'review_resuming', 'dispatched', 'prepared', 'preflight', 'implementing', 'checking', 'browser_verifying', 'simulator_verifying', 'reviewing', 'publication_reviewing', 'publishing', 'candidate_ci', 'remote_checking', 'reporting', 'revalidating', 'replaying'}:
        return 'running'
    return 'records'


def materials(item):
    """Display committed text only, never working files or arbitrary URLs/commands."""
    import re
    import subprocess
    import os
    import selectors
    import time
    from pathlib import Path
    report = item.get('report') or {}
    base, candidate = item.get('baseline_head') or report.get('target_sha'), report.get('source_sha')
    result = {'available': False, 'notice': 'No committed comparison available / 커밋 변경 비교 없음'}
    if not item.get('target') or not all(isinstance(v, str) and re.fullmatch('[a-f0-9]{40}', v) for v in [base, candidate]):
        return result
    # Stop Git as soon as the preview cap is crossed; never spool a full diff.
    def read_git(*args, limit=80000):
        process = subprocess.Popen(['git', '--no-pager', '-C', str(Path(item['target']).resolve()),
                                    *args], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        output = bytearray(); deadline = time.monotonic() + 5
        try:
            with selectors.DefaultSelector() as selector:
                selector.register(process.stdout, selectors.EVENT_READ)
                while True:
                    left = deadline - time.monotonic()
                    if left <= 0 or not selector.select(left):
                        raise subprocess.TimeoutExpired(process.args, 5)
                    chunk = os.read(process.stdout.fileno(), min(65536, limit + 1 - len(output)))
                    if not chunk:
                        break
                    output.extend(chunk)
                    if len(output) > limit:
                        return bytes(output[:limit]).decode('utf-8', errors='replace'), True
                if process.wait(timeout=max(.01, deadline - time.monotonic())):
                    raise ValueError('Committed comparison unavailable')
                return bytes(output).decode('utf-8', errors='replace'), False
        finally:
            if process.poll() is None:
                process.kill()
            process.wait()
            process.stdout.close()
    try:
        names, names_cut = read_git('diff', '--no-ext-diff', '--no-textconv', '--name-only', base, candidate, '--', limit=16000)
        patch, cut = read_git('diff', '--no-ext-diff', '--no-textconv', '--unified=5', base, candidate, '--')
        files = names.splitlines()
        docs_only = bool(files) and not names_cut and all(name.endswith('.md') for name in files)
        result.update(available=True, files=files, patch=patch, truncated=cut or names_cut, baseRevision=base, candidateRevision=candidate,
                      kind='documentation' if docs_only else 'implementation',
                      notice=('Documentation change: review the wording and completeness. No new CoRA behavior is demonstrated. / 문서 변경: 설명의 정확성과 충분함을 확인하세요. 새로운 CoRA 동작을 입증하는 결과는 아닙니다.' if docs_only else
                              'Implementation change: inspect the changed behavior and reproduce the requested outcome. / 구현 변경: 바뀐 동작과 요청한 결과의 재현 여부를 확인하세요.'),
                      questions=(['Does this describe the workflow you want? / 원하는 작업 흐름을 설명하나요?',
                                  'Can you tell what to do and when to stop or request changes? / 무엇을 하고 언제 중단하거나 수정을 요청할지 알 수 있나요?'] if docs_only else
                                 ['Does the candidate fix the reported problem? / 후보에서 보고한 문제가 해결됐나요?',
                                  'Do the relevant existing behaviors still work? / 관련 기존 기능도 정상 동작하나요?']))
    except (OSError, ValueError, subprocess.TimeoutExpired):
        result['notice'] = 'Committed comparison could not be loaded; do not infer a pass. / 커밋 변경 내용을 불러오지 못했습니다. 통과로 판단하지 마세요.'
    return result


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
    key, label = ('ios_simulator','iOS Simulator / iOS 시뮬레이터') if 'ios_simulator' in latest else ('browser','Browser / 브라우저')
    for name, value, passed in [(label, (latest.get(key) or {}).get('status'), 'PASS'),
                                ('Independent review / 독립 검토', (report.get('review') or {}).get('verdict'), 'pass'),
                                ('CI', (report.get('ci') or {}).get('status'), 'success')]:
        gates.append({'name': name, 'status': 'missing' if value is None else 'passed' if value == passed else 'failed', 'detail': value})
    item['gateSummary'] = gates
    item['reviewCategory'] = category(item)
    item['materials'] = materials(item)
    item['comparison'] = {'beforeRevision': report.get('target_sha'), 'candidateRevision': report.get('source_sha'),
                          'change': report.get('change_summary'), 'diff': report.get('diff_summary'), 'url': report.get('compare_url'),
                          'limits': report.get('limits') or []}
    return item
