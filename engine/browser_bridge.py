import browser_engine as e
import runner
import contextlib
import io
import json
from pathlib import Path

def evaluate_python(lesson, code):
    from error_feedback import preflight
    problem = preflight(code, 'python')
    if problem:
        return problem
    output = io.StringIO()
    original = runner.sys.stdin
    try:
        runner.sys.stdin = io.StringIO(json.dumps({'code': code, 'cases': lesson['cases']}))
        with contextlib.redirect_stdout(output):
            try:
                runner.main()
            except Exception as exc:
                print(json.dumps({'error': type(exc).__name__ + ': ' + str(exc)}))
    finally:
        runner.sys.stdin = original
    result = json.loads(output.getvalue())
    if result.get('error'):
        return {'ok': False, 'message': e.friendly(result['error'])}
    tests = result['tests']
    error = next((x.get('error') for x in tests if x.get('error')), None)
    return dict(ok=all(x['ok'] for x in tests), tests=[x['ok'] for x in tests],
                actual=tests[0].get('actual'), output=tests[0].get('output'),
                message=e.friendly(error) if error else '所有数据检查通过。' if all(x['ok'] for x in tests) else 'result 与任务要求还不一致，请检查数据类型和边界。')

e.grade_python = evaluate_python

def call(path, payload=None):
    if path == 'init':
        result = e.catalog() | {'token': 'browser-local'}
        result['engine'] = '浏览器 SQLite 兼容练习 · 非 MySQL 服务'
        return result
    if path.startswith('lesson/'):
        lesson = e.INDEX[path.split('/')[-1]]
        if not e.unlocked(lesson):
            raise ValueError('先完成前置关卡。')
        return e.lesson_public(lesson)
    if path.startswith('story/'):
        return e.story_public(e.STATE, path.split('/')[-1])
    if path == 'export':
        return e.STATE
    if path == 'history':
        items = []
        for p in sorted((e.DATA/'history').glob('*.json'), reverse=True)[:30]:
            data = json.loads(p.read_text())
            items.append(dict(id=p.name, label=data['label'], time=data['state']['updated'],
                              completed=sum(bool(x.get('best')) for x in data['state']['entries'].values())))
        return items
    if path == 'snapshot':
        e.checkpoint('手动学习快照'); e.save()
        return {'file': '已在此浏览器保存学习快照', 'state': e.STATE}
    if path == 'shutdown':
        e.checkpoint('保存离开前'); e.save()
        return {'saved': True}
    return e.handle_action(None, '/api/'+path, payload or {})

def dispatch(path, payload_json):
    try:
        return json.dumps(call(path, json.loads(payload_json)), ensure_ascii=False, allow_nan=False)
    except (ValueError, KeyError, TypeError) as exc:
        return json.dumps({'error': str(exc)}, ensure_ascii=False)
