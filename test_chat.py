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
