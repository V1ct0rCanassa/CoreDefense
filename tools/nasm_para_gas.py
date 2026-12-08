import re,sys,pathlib
root=pathlib.Path(sys.argv[1]); out=pathlib.Path(sys.argv[2]); macros={}; current=None; lines=[]
# remove comments without damaging quoted strings
lex=re.compile(r"'(?:[^']*)'|\"(?:[^\"]*)\"|;.*$|[^'\";]+")
def uncomment(line): return ''.join(x.group() for x in lex.finditer(line) if not x.group().startswith(';')).strip()
def splitargs(s): return [v.strip() for v in re.split(r',(?=(?:[^\"\']|\"[^\"]*\"|\'[^\']*\')*$)',s)]
def read(fname):
 global current
 for raw in (root/fname).read_text().splitlines():
  s=uncomment(raw)
  if not s: continue
  if s.startswith('%include'):
   read(re.search(r'"([^"]+)"',s)[1]);continue
  if s.startswith('%macro'):
   current=s.split()[1];macros[current]=[];continue
  if s=='%endmacro':current=None;continue
  if current:macros[current].append(s);continue
  lm=re.match(r'^([\w.]+):\s*(.*)$',s)
  if lm and lm[2] and lm[2].split(None,1)[0] in macros:
   lines.append(lm[1]+':');s=lm[2]
  a=s.split(None,1)
  if a[0] in macros:
   args=splitargs(a[1]); lines.extend(re.sub(r'%([1-9])',lambda m:args[int(m[1])-1],m) for m in macros[a[0]])
  else:lines.append(s)
read('main.asm')
# scope local labels, register symbol names
scope=''; scoped=[]; syms=set(); equs=set()
for s in lines:
 m=re.match(r'^([\w.]+):',s)
 if m:
  lab=m[1];
  if not lab.startswith('.'):scope=lab
  lab=scope+lab if lab.startswith('.') else lab
  syms.add(lab)
 m=re.match(r'^([\w.]+)\s+equ\s+',s,re.I)
 if m:syms.add(m[1]);equs.add(m[1])
 # replace .local outside strings
 parts=re.split(r"('[^']*'|\"[^\"]*\")",s)
 for i in range(0,len(parts),2):parts[i]=re.sub(r'(?<![\w.])\.(\w+)',lambda m: m[0] if m[1] in ('text','data','bss') and s.startswith('section') else scope+m[0],parts[i])
 scoped.append(''.join(parts))
regs=set('al ah bl bh cl ch dl dh ax bx cx dx si di bp sp cs ds es ss fs gs eax ebx ecx edx esi edi ebp esp'.split())
def expr(s):
 s=re.sub(r'\b([0-9][0-9a-fA-F]*)[hH]\b',r'0x\1',s)
 s=re.sub(r"'([^']*)'",lambda m:str(int.from_bytes(m[1].encode('ascii'),'little')),s)
 s=re.sub(r'(?<![\w.])([a-zA-Z_][\w.]*)(?![\w.])',lambda m:'cd_'+m[1].replace('.','__') if m[1] in syms else m[0],s)
 return s
outlines=['.intel_syntax noprefix','.code16','.arch i386','.section .text']
for s in scoped:
 if s.startswith(('cpu ','bits ','org ')):continue
 if s.startswith('section '):outlines.append('.section '+s.split()[1]);continue
 m=re.match(r'^([\w.]+):\s*(.*)$',s)
 if m:outlines.append(expr(m[1])+':');s=m[2];
 if not s:continue
 m=re.match(r'^([\w.]+)\s+equ\s+(.+)$',s)
 if m:outlines.append('.equ '+expr(m[1])+', '+expr(m[2]));continue
 a=s.split(None,1); op=a[0].lower(); rest=a[1] if len(a)>1 else ''
 if op in ('db','dw','dd'):
  vals=[]
  for v in splitargs(rest):
   if op=='db' and v[:1] in ('"',"'") and v[-1:]==v[:1]:vals.extend(map(str,v[1:-1].encode('ascii')))
   else:vals.append(expr(v))
  outlines.append({'db':'.byte','dw':'.word','dd':'.long'}[op]+' '+','.join(vals));continue
 if op in ('resb','resw','resd'):outlines.append('.space '+str({'resb':1,'resw':2,'resd':4}[op])+'*('+expr(rest)+')');continue
 if op=='align':outlines.append('.balign '+expr(rest));continue
 if not rest:outlines.append(op);continue
 # repeated string instructions have no operands
 if op in ('rep','repe','repne'):outlines.append(op+' '+rest);continue
 vals=[]
 for v in splitargs(rest):
  v=v.strip();v=re.sub(r'\b(?:short|near|strict)\s+','',v)
  # memory size and segment syntax
  if '[' in v:
   v=re.sub(r'\b(byte|word|dword)\s*(?=\[)',r'\1 ptr ',v)
   v=re.sub(r'\[([a-z]{2}):',r'\1:[',v)
   if op in ('call','jmp') and 'ptr' not in v:v='word ptr '+v
   vals.append(expr(v));continue
  v=re.sub(r'^(word|byte|dword)\s+','',v)
  # direct branches label; addresses elsewhere need immediate offset
  names=re.findall(r'(?<![\w.])[a-zA-Z_][\w.]*',v)
  haslabel=any(n in syms-equs for n in names)
  if haslabel and not (op.startswith('j') or op in ('call','loop','loope','loopne')):v='OFFSET FLAT:'+expr(v)
  else:v=expr(v)
  vals.append(v)
 outlines.append(op+' '+', '.join(vals))
out.write_text('\n'.join(outlines)+'\n')
