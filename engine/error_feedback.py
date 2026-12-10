"""Conservative learner feedback; valid whitespace and string contents stay untouched."""
import ast
import re

LABELS = {'spacing_symbols': '空格和符号错误', 'syntax': '语法错误'}
BAD_SYMBOLS = {'，': ',', '：': ':', '；': ';', '（': '(', '）': ')',
               '［': '[', '］': ']', '｛': '{', '｝': '}', '＝': '=',
               '“': '"', '”': '"', '‘': "'", '’': "'", '　': '普通空格', '\u00a0': '普通空格'}

def failure(kind, detail):
    return {'ok': False, 'errorCategory': kind, 'errorLabel': LABELS[kind],
            'message': LABELS[kind] + '：' + detail}

def outside_literals(code, language):
    """Yield outside strings/comments, including mismatched delimiters for diagnosis."""
    i = 0
    while i < len(code):
        c = code[i]
        if (language == 'python' and c == '#') or (language == 'sql' and code[i:i+2] == '--'):
            end = code.find('\n', i)
            i = len(code) if end < 0 else end
        elif language == 'sql' and code[i:i+2] == '/*':
            end = code.find('*/', i+2)
            i = len(code) if end < 0 else end+2
        elif c in ('"', "'", '`'):
            mark = c*3 if language == 'python' and code[i:i+3] == c*3 else c
            i += len(mark)
            while i < len(code):
                if code[i] == '\\':
                    i += 2
                elif code[i:i+len(mark)] == mark:
                    if language == 'sql' and code[i:i+2] == c*2:
                        i += 2
                    else:
                        i += len(mark)
                        break
                else:
                    i += 1
            else:
                yield 'UNCLOSED_QUOTE', i
        else:
            yield c, i
            i += 1

def preflight(code, language):
    stack = []
    for c, pos in outside_literals(code, language):
        line = code[:pos].count('\n')+1
        if c in BAD_SYMBOLS:
            return failure('spacing_symbols', f'第 {line} 行使用了 {c!r}，请改为 {BAD_SYMBOLS[c]!r}。字符串内容不用改。')
        if c == 'UNCLOSED_QUOTE':
            return failure('spacing_symbols', '引号没有成对闭合，请检查字符串两端的英文引号。')
        if c in '([{':
            stack.append(c)
        elif c in ')]}':
            if not stack or stack.pop() != {')': '(', ']': '[', '}': '{'}[c]:
                return failure('spacing_symbols', f'第 {line} 行的括号不配对，请检查括号类型和数量。')
    if stack:
        return failure('spacing_symbols', '括号没有闭合，请补齐对应的右括号。')
    if language == 'python':
        try:
            ast.parse(code)
        except (IndentationError, TabError) as exc:
            return failure('spacing_symbols', f'第 {exc.lineno} 行缩进不一致；同一代码块对齐，建议每层使用四个空格，避免混用 Tab。\n{exc.msg}')
        except SyntaxError as exc:
            detail = f'第 {exc.lineno} 行：{exc.msg}'
            if 'expected' in exc.msg and any(x in exc.msg for x in ("':'", "','", "';'")):
                return failure('spacing_symbols', detail+'。检查缺少的英文符号。')
            return failure('syntax', detail+'。检查关键字、表达式及语句结构。')
    return None

def annotate(result, code, language):
    if result.get('ok'):
        return result
    message = result.get('message', '')
    if language == 'sql' and re.search(r'syntax error|1064|unrecognized token|incomplete input', message, re.I):
        kind = 'spacing_symbols' if re.search(r'unrecognized token|incomplete input', message, re.I) else 'syntax'
        detail = '检查英文符号和语句是否完整。' if kind == 'spacing_symbols' else '检查 SELECT、FROM、WHERE 等关键字及子句顺序。'
        return {**result, **failure(kind, detail+'\n'+message)}
    return result
