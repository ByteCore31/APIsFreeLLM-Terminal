import difflib, os, re, sqlite3, json, urllib.request, tempfile, uuid
from pathlib import Path
base=Path(__file__).resolve().parent
import shutil, sys, ctypes
def enable_color():
    if not sys.stdout.isatty() or 'NO_COLOR' in os.environ:return False
    if os.name!='nt':return True
    k=ctypes.windll.kernel32
    h=k.GetStdHandle(-11)
    mode=ctypes.c_ulong()
    return bool(k.GetConsoleMode(h,ctypes.byref(mode)) and k.SetConsoleMode(h,mode.value|4))
color=enable_color()
mint='38;5;85'
iris='38;5;147'
gray='38;5;245'
gold='38;5;222'
def ink(s,c=mint):
    return f'\033[{c}m{s}\033[0m' if color else s
def width():return max(24,min(84,shutil.get_terminal_size().columns-5))
def rule():print(ink('  '+'─'*width(),gray))
def home():
    print()
    print('  '+ink(' ◆  APIsFreeLLM ','1;30;48;5;85')+ink('  /  free-ai',iris))
    rule()
    print('  '+ink('/new')+'  Новый чат    '+ink('/chats')+'  Диалоги')
    print('  '+ink('/file')+' Файл         '+ink('/help')+'   Команды')
    rule()
    print(ink('  Пробел — показать ответ сразу · История на ПК без шифрования',gray))
    print(ink('  Сообщения уходят в API. Не вводите секреты.',gold))
def menu():
    print('\n  '+ink('КОМАНДЫ',iris))
    for line in helptext.splitlines():
        key,_,desc=line.partition('  ')
        print('  '+ink(key.ljust(18))+desc.strip())
def answer(text,animate=False):
    import time
    live=animate and sys.stdout.isatty() and os.name=='nt'
    if live:import msvcrt
    delay=min(.018,10/max(1,len(text)))
    def emit(line):
        nonlocal live
        if not live:
            print(line)
            return
        import time
        due=time.perf_counter()
        for part in re.findall(r'\x1b\[[0-9;]*m|.',line):
            if live and msvcrt.kbhit():
                key=msvcrt.getwch()
                if key==' ':live=False
            sys.stdout.write(part)
            if live and not part.startswith('\x1b'):
                sys.stdout.flush()
                due+=delay
                if due>time.perf_counter():time.sleep(max(0,due-time.perf_counter()))
        print()
    print('\n  '+ink('◆  free-ai',mint))
    code=False
    for line in clean(text).split('\n'):
        if line.strip().startswith('```'):
            code=not code
            emit('  '+ink('╭─ '+(line.strip()[3:] or 'код') if code else '╰────',iris))
        elif code:emit(line)
        elif line.startswith('#'):emit('  '+ink(line,'1;38;5;147'))
        else:emit('  '+re.sub(r'\x60([^\x60]+)\x60',lambda m:ink(m[0],gold),line))
def prompt(i,t):
    print()
    label=f' {i}  /  '+clean(t)
    label=label if len(label)<width()-3 else label[:width()-5]+'…'
    print('  '+ink(label+' ',iris)+ink('─'*max(0,width()-len(label)-1),gray))
    return ink('  Вы › ','1;38;5;85')
def request(messages):
    if sys.stdout.isatty():print(ink('  ◇  Жду ответ…',iris),end='',flush=True)
    try:return ask(messages)
    finally:
        if sys.stdout.isatty():print('\r'+' '*20+'\r',end='',flush=True)

def clean(s):
    return re.sub(r'[\x00-\x08\x0b-\x1f\x7f-\x9f\u202a-\u202e\u2066-\u2069]',lambda m:ascii(m[0])[1:-1],s)
_signature = re.compile(
    r'Привет!\s+Я\s*[—–-]\s*Semalt\s+FreeAI\s+модель\s+с\s+сайта\s+apisfreellm\.com\.?',re.I)

def strip_signature(text):
    # Only remove boilerplate at the edges, never quoted text or fenced examples.
    while True:
        prev=text
        text=re.sub(r'^\s*'+_signature.pattern+r'(?=\s|$)\s*','',text,flags=re.I)
        text=re.sub(r'(?<!\S)'+_signature.pattern+r'\s*\Z','',text,flags=re.I)
        if text==prev:return text
        text=text.rstrip()

def ask(messages):
    data=json.dumps(dict(model='free-ai',messages=messages,stream=False)).encode()
    req=urllib.request.Request('https://api.apisfreellm.com/v1/chat/completions',data,{'Content-Type':'application/json','User-Agent':'TerminalChat/1.0'})
    with urllib.request.urlopen(req,timeout=100) as r:
        out=json.load(r)['choices'][0]['message']['content']
    if not isinstance(out,str) or not out.strip(): raise ValueError('Пустой ответ')
    out=strip_signature(out)
    if not out.strip(): raise ValueError('Сервис прислал только приветствие. Повторите запрос.')
    return out
def confirm(prompt):
    return input(ink('  ? '+prompt+' [да/нет] ',gold)).strip().lower()=='да'
def target(name):
    p=Path(name.strip().strip('"'))
    if not p.is_absolute() or len(p.drive)!=2 or ':' in str(p)[2:] or os.path.isreserved(p):
        raise ValueError('Укажите полный локальный путь, например C:\\Projects\\main.py')
    p=p.resolve()
    if p.is_relative_to(base) or any(p.is_relative_to(Path(os.environ[k]).resolve()) for k in ('SystemRoot','ProgramFiles','ProgramData')):
        raise ValueError('Служебная папка. Выберите свой проект.')
    if not p.parent.is_dir(): raise ValueError('Папка не существует')
    if p.exists() and (not p.is_file() or p.stat().st_size>48000 or p.stat().st_nlink>1):
        raise ValueError('Нужен обычный текстовый файл до 48 КБ')
    return p
def read(p):
    return p.read_bytes() if p.exists() else None
def write(p,old,new):
    if target(str(p))!=p or read(p)!=old: raise ValueError('Файл изменился. Повторите запрос.')
    if new is None:
        p.unlink()
        return
    with tempfile.NamedTemporaryFile(dir=p.parent,delete=False) as f:
        tmp=Path(f.name)
        f.write(new)
    try:
        if old is None: tmp.rename(p)
        else: tmp.replace(p)
    finally: tmp.unlink(missing_ok=True)
def preview(p,a,b):
    print('Путь:',clean(str(p)))
    lines=lambda x: (x or b'').decode('utf8').splitlines(keepends=True)
    for line in difflib.unified_diff(lines(a),lines(b),'Было','Будет',n=3):
        print(ink(clean(line.rstrip('\r\n')), {'+':mint,'-':'38;5;210','@':iris}.get(line[:1],'0')))
def edit(name):
    p=target(name)
    old=read(p)
    source=(old or b'').decode('utf-8-sig')
    if '\0' in source: raise ValueError('Нужен текст UTF-8')
    print('Изменение:' if old is not None else 'Создание:',clean(str(p)))
    task=input('Что сделать? ').strip()
    if not task:return
    if old is not None and not confirm('Отправить весь файл и задание в APIsFreeLLM? Проверьте, нет ли секретов.'):return
    reply=request([dict(role='user',content='Верни только полный новый текст файла без пояснений и Markdown-обёртки. Имя: '+p.name+'\nЗадание: '+task+'\nИсходный текст:\n'+source)])
    match=re.fullmatch(r'\s*```[^\n]*\n(.*?)\n```\s*',reply,re.S)
    if match and p.suffix.lower()!='.md':reply=match[1]
    reply=reply.replace('\r\n','\n')
    if source.endswith('\n') and not reply.endswith('\n'):reply+='\n'
    if '\r\n' in source:reply=reply.replace('\n','\r\n')
    new=reply.encode('utf-8-sig' if (old or b'').startswith(b'\xef\xbb\xbf') else 'utf8')
    if new==old:return print('Без изменений')
    if len(new)>48000 or not reply.strip() or '\0' in reply: raise ValueError('Некорректный размер или формат ответа')
    preview(p,old,new)
    if not confirm('Записать изменения на диск?'):return print('Отменено')
    with db:
        db.execute('insert into changes(cid,path,a,b) values(?,?,?,?)',(cid,str(p),old,new))
    write(p,old,new)
    print('Сохранено. Отмена: /undo')
def undo():
    row=db.execute('select rowid,path,a,b from changes where cid=? order by rowid desc limit 1',(cid,)).fetchone()
    if not row:return print('Нет правок')
    i,name,a,b=row
    p=target(name)
    if read(p)!=b: return print('Файл изменён извне — отмена остановлена.')
    preview(p,b,a)
    if confirm('Удалить созданный файл?' if a is None else 'Восстановить предыдущую версию?'):
        write(p,b,a)
        with db:db.execute('delete from changes where rowid=?',(i,))
        print('Правка отменена')
helptext="""/new название    Новый чат
/chats           Список чатов
/use 2           Перейти в чат № 2
/rename имя      Переименовать чат
/history         Вся переписка
/file путь       Создать или изменить один файл UTF-8 по полному пути
/undo            Отменить последнюю правку текущего чата
/clear           Очистить экран, сохранив чат
/help            Команды
/exit            Выход"""
def main():
    global db,cid
    db=sqlite3.connect(base/'chats.sqlite3')
    db.executescript("""create table if not exists chats(id integer primary key,title text);
    create table if not exists messages(cid integer,q text,r text);
    create table if not exists changes(cid integer,path text,a blob,b blob);
    insert or ignore into chats values(1,'Первый чат');""")
    cid=db.execute('pragma user_version').fetchone()[0] or 1
    home()
    def show(n=0):
        rows=list(db.execute('select q,r from messages where cid=? order by rowid desc limit ?',(cid,n or -1)))
        for q,r in reversed(rows):print('\n  '+ink('Вы › ',iris)+clean(q));answer(strip_signature(r) or '[Нет текста ответа]')
        return rows
    show(1)
    while True:
        try:
            title=db.execute('select title from chats where id=?',(cid,)).fetchone()[0]
            q=input(prompt(cid,title)).strip()
            if not q:continue
            cmd,_,arg=q.partition(' ')
            cmd=cmd.lower()
            if q.lower() in ('/exit','exit','выход'):break
            if cmd=='/clear':
                if color:print('\033[2J\033[H',end='')
                home()
            elif cmd=='/help':menu()
            elif cmd=='/chats':
                for i,t in db.execute('select * from chats'):print(ink(f'  ◆ {i:>3}   '+clean(t)) if i==cid else '    '+ink(f'{i:>3}   ',gray)+clean(t))
            elif cmd in ('/new','/use'):
                with db:
                    if cmd=='/new':cid=db.execute('insert into chats(title) values(?)',(arg[:60] or 'Новый чат',)).lastrowid
                    elif arg.isdecimal() and db.execute('select 1 from chats where id=?',(int(arg),)).fetchone():cid=int(arg)
                    else:print('Выберите номер из /chats');continue
                    db.execute(f'pragma user_version={cid}')
                show(1)
            elif cmd=='/rename' and arg:
                with db:db.execute('update chats set title=? where id=?',(arg[:60],cid))
            elif cmd=='/history':show()
            elif cmd=='/file':edit(arg or input('Полный путь к файлу: '))
            elif cmd=='/undo':undo()
            elif cmd.startswith('/'):menu()
            else:
                rows=list(db.execute('select q,r from messages where cid=? order by rowid desc limit 6',(cid,)))
                msgs=[dict(role=k,content=v) for x,y in reversed(rows) for k,v in [('user',x),('assistant',strip_signature(y))]]
                r=request(msgs+[dict(role='user',content=q)])
                with db:db.execute('insert into messages values(?,?,?)',(cid,q,r))
                answer(r,animate=True)
        except (KeyboardInterrupt,EOFError):break
        except Exception as e:print('Ошибка:',clean(str(e)))
    db.close()
if __name__=='__main__':main()
