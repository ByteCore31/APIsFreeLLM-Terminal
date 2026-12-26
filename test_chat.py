import chat,tempfile,io,contextlib
from unittest.mock import patch
from pathlib import Path
with tempfile.TemporaryDirectory() as d:
    chat.base=Path(d)/'data'
    chat.base.mkdir()
    f=Path(d)/'sample.txt'
    def run(*cmds):
        out=io.StringIO()
        with patch('builtins.input',side_effect=[*cmds,'/exit']),patch.object(chat,'ask',return_value='ответ') as api,contextlib.redirect_stdout(out):
            chat.main()
        assert 'Ошибка:' not in out.getvalue(),out.getvalue()
        return out.getvalue(),api.call_count
    file='/file '+str(f)
    run('/new пример','вопрос',file,'создать','нет')
    assert not f.exists()
    assert 'вопрос' in run()[0]
    run('/use 1')
    assert 'вопрос' not in run()[0]
    assert 'вопрос' in run('/use 2')[0]
    run(file,'создать','да')
    assert f.read_text(encoding='utf8')=='ответ'
    run('/undo','да')
    assert not f.exists()
    f.write_bytes(b'old')
    assert run(file,'edit','нет')[1]==0
    run(file,'edit','да','нет')
    assert f.read_bytes()==b'old'
    run(file,'edit','да','да')
    assert f.read_bytes()!=b'old'
    run('/undo','да')
    assert f.read_bytes()==b'old'
print('PASS: restart switch create reject upload-denial edit undo')

import msvcrt
with patch('sys.stdout',new_callable=io.StringIO) as stream,patch.object(msvcrt,'kbhit',return_value=False),patch('time.sleep') as delay:
    stream.isatty=lambda:True
    chat.answer('Привет',True)
    assert 'Привет' in stream.getvalue() and delay.called
    delay.reset_mock()
    chat.answer('История')
    assert not delay.called
    with patch.object(msvcrt,'kbhit',return_value=True),patch.object(msvcrt,'getwch',return_value=' '):
        chat.answer('Сразу',True)
        assert not delay.called and 'Сразу' in stream.getvalue()
print('PASS: typewriter, history, skip')
sig='Привет! Я — Semalt FreeAI модель с сайта apisfreellm.com.'
for raw in [sig+' Ответ', 'Ответ\n\n'+sig,'Ответ '+sig+' '+sig, sig+'\nОтвет\n'+sig]:
    assert chat.strip_signature(raw)=='Ответ'
for raw in ['Привет!','Цитата: «'+sig+'»','```\n'+sig+'\n```','Ответ\n']:
    assert chat.strip_signature(raw)==raw
assert chat.strip_signature(sig)==''
print('PASS: intro, footer, repeated, quoted, code, empty')
realbase=chat.base
with tempfile.TemporaryDirectory(dir=Path.home()) as d:
    root=Path(d)
    chat.base=root/'data'
    chat.base.mkdir()
    with patch.object(chat,'desktop',return_value=root):
        assert run('создай папку Demo','нет')[1]==0 and not (root/'Demo').exists()
        run('создай на рабочем столе папку Demo','да','/project '+str(root/'Demo'))
        f=root/'Demo'/'a.txt'
        run('создай файл a.txt с текстом Привет','да')
        assert f.read_text(encoding='utf8')=='Привет'
        assert run('/files a.txt,b.txt | обнови','нет')[1]==0
        assert run('измени файлы a.txt, b.txt: обнови','да','да','нет')[1]==2
        assert f.read_text(encoding='utf8')=='ответ' and not (f.parent/'b.txt').exists()
        run('/undo','да')
        assert f.read_text(encoding='utf8')=='Привет'
        with patch.object(chat.subprocess,'run') as ps:
            run('/ps Get-Date','нет','/ps not-allowed')
            assert not ps.called
        with patch.object(chat,'fetch') as fetch:
            run('/read https://example.com','нет','/search Python','нет')
            assert not fetch.called
        for rel in ['../bad.txt','C:/bad.txt','.git/config','test:extra']:
            try:chat.local(rel,root)
            except ValueError:pass
            else:raise AssertionError(rel)
        try:chat.fetch('https://127.0.0.1/')
        except ValueError:pass
        else:raise AssertionError('local host')
chat.base=realbase
print('PASS: project, folders, natural input, batch, undo, approval, paths, network')
import json
def event(piece):
    return ('data: '+json.dumps({'choices':[{'delta':{'content':piece}}]},ensure_ascii=False)+'\n').encode()
out=io.StringIO()
def fragments():
    yield event('Тест')
    yield event('овый ответ')
    yield b'data: [DONE]\n'
assert ''.join(chat.sse(fragments()))=='Тестовый ответ'
try:list(chat.sse([event('обрыв')]))
except ConnectionError:pass
else:raise AssertionError('missing DONE')
seen=chat.threading.Event()
class Capture(io.StringIO):
    def write(self,x):
        if 'Начало' in x:seen.set()
        return super().write(x)
def fake(messages,send):
    send('Начало')
    assert seen.wait(2),'first chunk was buffered'
    send(' ответа')
    for ch in ' '+sig:send(ch)
    return 'Начало ответа'
out=Capture()
with patch.object(chat,'ask',side_effect=fake),contextlib.redirect_stdout(out):
    assert chat.stream_answer([])=='Начало ответа'
assert 'Semalt' not in out.getvalue() and out.getvalue().count('Начало ответа')==1
print('PASS: SSE, incremental display before completion, split signature, interrupted response')

with tempfile.TemporaryDirectory() as d:
    chat.base=Path(d)
    sample='/exit\n/new Example\n    abc\n\n'+('строка\n'*1500)
    with patch('builtins.input',side_effect=['/paste','/paste','/exit']),patch.object(chat,'compose',side_effect=[None,sample]),patch.object(chat,'tools') as tools,patch.object(chat,'stream_answer',return_value='OK') as api,contextlib.redirect_stdout(io.StringIO()):
        chat.main()
        assert not tools.called and api.call_count==1 and api.call_args.args[0][-1]['content']==sample
        with chat.sqlite3.connect(chat.base/'chats.sqlite3') as connection:
            assert connection.execute('select q from messages').fetchall()==[(sample,)]
        connection.close()
print('PASS: paste, cancellation, literal commands, single message')
