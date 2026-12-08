# Directed interpreter of objdump-decoded x86 instructions for regression tests.
import subprocess,re,sys,struct
from pathlib import Path
elf=sys.argv[1]; binary=sys.argv[2]
syms={m[2].removeprefix('cd_'):int(m[1],16) for l in subprocess.check_output(['nm','-n',elf],text=True).splitlines() if (m:=re.match(r'([0-9a-f]+) \w (\S+)',l))}
ins={}
for l in subprocess.check_output(['objdump','-d','-Mintel,i8086','--wide',elf],text=True).splitlines():
 m=re.match(r'^\s*([0-9a-f]+):\s+((?:[0-9a-f]{2}\s+)+)\s*([a-z][\w]*)\s*(.*?)\s*$',l)
 if m:ins[int(m[1],16)]=(int(m[1],16)+len(m[2].split()),m[3],m[4].split('#')[0].strip())
class CPU:
 def __init__(self):
  self.m=bytearray(0x30000); b=Path(binary).read_bytes();self.m[0x100:0x100+len(b)]=b
  self.r={k:0 for k in ['ax','bx','cx','dx','si','di','bp','sp','cs','ds','es','ss']};self.r['sp']=0xfffe;self.r['es']=0x1000;self.f=dict(C=0,Z=0,S=0,O=0);self.count=0
 def read(self,a,n=2):return int.from_bytes(self.m[a:a+n],'little')
 def write(self,a,v,n=2):self.m[a:a+n]=(v%(1<<(8*n))).to_bytes(n,'little')
 def get(self,n):
  if n in self.r:return self.r[n]
  if len(n)==2 and n[0] in 'abcd' and n[1] in 'hl':return (self.r[n[0]+'x']>>(8 if n[1]=='h' else 0))&255
  if n.startswith('e') and n[1:] in self.r:return self.r[n[1:]]
  raise ValueError(n)
 def put(self,n,v):
  if n in self.r:self.r[n]=v&65535;return
  if len(n)==2 and n[0] in 'abcd' and n[1] in 'hl':
   k=n[0]+'x';sh=8 if n[1]=='h' else 0;self.r[k]=(self.r[k]&~(255<<sh))|((v&255)<<sh);return
  if n.startswith('e') and n[1:] in self.r:self.r[n[1:]]=v&65535;return
  raise ValueError(n)
 def loc(self,s,n=0):
  s=s.strip();sz=re.match(r'(BYTE|WORD|DWORD) PTR (.*)',s)
  if sz:n={'BYTE':1,'WORD':2,'DWORD':4}[sz[1]];s=sz[2]
  if s in self.r or re.fullmatch(r'[abcd][hl]',s) or (s.startswith('e') and s[1:] in self.r):return ('r',s,1 if re.fullmatch(r'[abcd][hl]',s) else 4 if s.startswith('e') and s!='es' else 2)
  seg=None
  if ':' in s:seg,s=s.split(':',1)
  if '[' in s or seg:
   t=s.strip('[]');a=0
   for term in t.replace('-', '+-').split('+'):
    if term in self.r:a+=self.get(term)
    else:a+=int(term,0)
   if seg is None:seg='ss' if 'bp' in t else 'ds'
   return ('m',self.get(seg)*16+(a&65535),n or 2)
  return ('i',int(s,0),n or 2)
 def val(self,l):return self.get(l[1]) if l[0]=='r' else self.read(l[1],l[2]) if l[0]=='m' else l[1]
 def set(self,l,v):
  if l[0]=='r':self.put(l[1],v)
  elif l[0]=='m':self.write(l[1],v,l[2])
  else:raise ValueError(l)
 def push(self,x):self.r['sp']=(self.r['sp']-2)&65535;self.write(self.r['sp']+self.r['ss']*16,x)
 def pop(self):a=self.read(self.r['sp']+self.r['ss']*16);self.r['sp']=(self.r['sp']+2)&65535;return a
 def flags(self,r,n,c=0,o=0):mask=(1<<(8*n))-1;r&=mask;self.f.update(C=int(bool(c)),O=int(bool(o)),Z=int(r==0),S=int(bool(r&(1<<(8*n-1)))))
 def signed(self,v,n):v&=(1<<(8*n))-1;return v-(1<<(8*n)) if v&(1<<(8*n-1)) else v
 def run(self,label,limit=3000000):
  ip=syms[label];self.push(0);steps=0
  while ip:
   steps+=1;self.count+=1
   if steps>limit:raise RuntimeError('step limit '+label)
   try:
    nxt,op,arg=ins[ip];a=[x.strip() for x in arg.split(',')] if arg else [];f=self.f
    if op in ('call','jmp') or op.startswith('j') or op=='loop':
     if op=='loop':self.put('cx',self.get('cx')-1);take=self.get('cx')!=0
     else:take={'call':1,'jmp':1,'je':f['Z'],'jne':not f['Z'],'jb':f['C'],'jae':not f['C'],'ja':not(f['C'] or f['Z']),'jbe':f['C'] or f['Z'],'jns':not f['S'],'js':f['S'],'jg':not f['Z'] and f['S']==f['O'],'jge':f['S']==f['O'],'jl':f['S']!=f['O'],'jle':f['Z'] or f['S']!=f['O']}[op]
     if take:
      if op=='call':self.push(nxt)
      nxt=self.val(self.loc(arg)) if '[' in arg or 'PTR' in arg else int(arg.split()[0],16)
    elif op=='ret':nxt=self.pop()
    elif op=='pusha':
     sp=self.get('sp')
     for k in ['ax','cx','dx','bx','sp','bp','si','di']:self.push(sp if k=='sp' else self.get(k))
    elif op=='popa':
     for k in ['di','si','bp','sp','bx','dx','cx','ax']:
      v=self.pop()
      if k!='sp':self.put(k,v)
    elif op=='push':self.push(self.val(self.loc(a[0])))
    elif op=='pop':self.set(self.loc(a[0]),self.pop())
    elif op in ('stc','clc'):f['C']=int(op=='stc')
    elif op=='cld':pass
    elif op in ('lods','stos','rep','repz'):
     if op in ('rep','repz'):kind=arg.split()[0];astr=arg;cnt=self.get('cx');self.put('cx',0)
     else:kind=op;astr=arg;cnt=1
     n=1 if 'BYTE PTR' in astr else 2
     if kind.startswith('lods'):
      for i in range(cnt):self.put('al' if n==1 else 'ax',self.read(self.get('ds')*16+self.get('si'),n));self.put('si',self.get('si')+n)
     elif kind.startswith('stos'):
      for i in range(cnt):self.write(self.get('es')*16+self.get('di'),self.get('al' if n==1 else 'ax'),n);self.put('di',self.get('di')+n)
     elif kind.startswith('movs'):
      for i in range(cnt):self.write(self.get('es')*16+self.get('di'),self.read(self.get('ds')*16+self.get('si'),n),n);self.put('si',self.get('si')+n);self.put('di',self.get('di')+n)
     else:raise ValueError(kind)
    elif op=='xlat':self.put('al',self.read(self.get('ds')*16+self.get('bx')+self.get('al'),1))
    elif op in ('out','in'):
     # Only speaker I/O may be reached in targeted runs; dummy I/O.
     if op=='in':self.set(self.loc(a[0]),0)
    elif op in ('mov','movzx','movsx','lea','xchg'):
     x=self.loc(a[0]);y=self.loc(a[1],x[2]);
     if x[0]=='m' and y[0]=='r' and not re.match(r'(BYTE|WORD|DWORD) PTR',a[0]):x=self.loc(a[0],y[2])
     if op=='lea':self.set(x,y[1]-(self.r['ss'] if 'bp' in a[1] else self.r['ds'])*16)
     elif op=='xchg':v=self.val(x);self.set(x,self.val(y));self.set(y,v)
     else:self.set(x,self.signed(self.val(y),y[2]) if op=='movsx' else self.val(y))
    elif op in ('mul','div'):
     l=self.loc(a[0]);n=l[2];v=self.val(l);mask=(1<<(8*n))-1
     if op=='mul':q=self.get('ax' if n==2 else 'al')*v;self.put('ax',q);self.put('dx',q>>16) if n==2 else None
     else:
      q,r=divmod((self.get('dx')<<16)|self.get('ax') if n==2 else self.get('ax'),v)
      assert q<=mask,('div overflow',q,mask)
      if n==2:self.put('ax',q);self.put('dx',r)
      else:self.put('al',q);self.put('ah',r)
    elif op=='imul':
     x=self.loc(a[0]);n=x[2];y=self.loc(a[1],n);v=self.signed(self.val(y),n)
     z=self.signed(self.val(self.loc(a[2],n)),n) if len(a)==3 else self.signed(self.val(x),n);r=v*z;self.set(x,r);self.flags(r,n,r!=self.signed(r,n),r!=self.signed(r,n))
    elif op in ('bt','setb'):
     if op=='bt':f['C']=(self.val(self.loc(a[0]))>>self.val(self.loc(a[1])))&1
     else:self.set(self.loc(a[0]),f['C'])
    elif op in ('add','adc','sub','cmp','inc','dec','neg','and','or','xor','test','shl','shr','sar','not','rol'):
     x=self.loc(a[0]);n=x[2];mask=(1<<(8*n))-1;u=self.val(x);v=self.val(self.loc(a[1],n)) if len(a)>1 else 1;v&=mask;c=0;o=0;oldc=f['C']
     if op in ('add','adc','inc'):
      if op=='adc':v+=oldc
      r=u+v;c=r>mask;o=not(-(1<<(8*n-1))<=self.signed(u,n)+self.signed(v,n)<(1<<(8*n-1)))
     elif op in ('sub','cmp','dec','neg'):
      if op=='neg':u,v=0,u
      r=u-v;c=u<v;o=not(-(1<<(8*n-1))<=self.signed(u,n)-self.signed(v,n)<(1<<(8*n-1)))
     elif op in ('and','test'):r=u&v
     elif op=='or':r=u|v
     elif op=='xor':r=u^v
     elif op=='not':self.set(x,~u);ip=nxt;continue
     elif op=='shl':r=u<<v;c=(r>>(8*n))&1
     elif op in ('shr','sar'):r=(self.signed(u,n) if op=='sar' else u)>>v;c=(u>>(v-1))&1 if v else oldc
     elif op=='rol':r=((u<<v)|(u>>(8*n-v)))&mask;c=r&1
     self.flags(r,n,oldc if op in ('inc','dec') else c,o)
     if op not in ('cmp','test'):self.set(x,r)
    else:raise ValueError('unsupported '+op)
   except Exception as e:raise RuntimeError(f'{label}: ip={ip:04x} {ins.get(ip)}: {e}') from e
   ip=nxt
  return steps
 def v(self,s,n=1):return self.read(syms[s],n)
 def w(self,s,v,n=1):self.write(syms[s],v,n)
 def phase(self,i):
  self.w('muted',1);self.w('seed',0xace1,2);self.put('al',i);self.run('new_game');self.w('wave',1);self.w('state',5);self.w('flags',self.read(self.v('ph',2)+17,1))
 def tower(self,i,off,v=None,n=1):a=syms['towers']+i*8+off;return self.read(a,n) if v is None else self.write(a,v,n)
 def enemy(self,i,off,v=None,n=1):a=syms['enemies']+i*16+off;return self.read(a,n) if v is None else self.write(a,v,n)
 def shot(self,x,y):self.w('mirax',x);self.w('miray',y);self.run('el_use');return self.f['C']

def ok(name):print('PASS',name)
c=CPU();c.phase(0);c.w('el_t',89);c.run('el_tick');assert c.v('el_on')==1 and c.v('el_life')==70
c.w('el_life',1);c.run('el_tick');assert c.v('el_on')==2 and c.enemy(0,0)==1
c.w('el_life',1);c.run('el_tick');assert c.v('el_on')==2 and c.enemy(1,0)==1
assert c.shot(c.v('el_kx'),c.v('el_ky')) and c.v('el_on')==0;ok('teclado: ativa, trava, gera dois bugs e destrava pelo tiro')
c.phase(1);assert c.read(c.v('ext',2)+28)==210 and c.read(c.v('ext',2)+34,1)==85;ok('RAM: chefe 210 HP, reforco a 85 ticks')
c.phase(2);c.w('quad',0);c.w('el_ch',200,2);c.enemy(0,0,1);c.enemy(0,14,88);c.enemy(0,15,88);c.enemy(1,0,1);c.enemy(1,14,90);c.enemy(1,15,88);c.enemy(2,0,1);c.enemy(2,14,40);c.enemy(2,15,40)
assert c.shot(11,5) and c.v('quad')==1 and c.v('seekh')==110 and c.v('el_ch',2)==0
c.w('state',4);c.w('prept',364,2);c.run('tick');assert c.v('seekh')==110 and c.v('quad')==1
c.w('quad',0);c.w('mirax',0);c.w('miray',13);c.run('hd_hit_arm');assert not c.f['C'];ok('HD: tiro na ponta, quadrante correto, busca congelada na preparacao')
c.phase(3);c.tower(0,0,1);c.run('ssd_end_wave');assert c.tower(0,7)==1 and c.tower(0,0)==1
c.run('ssd_end_wave');assert c.tower(0,7)==2 and c.tower(0,0)==1
c.run('ssd_end_wave');assert c.tower(0,7)==3 and c.tower(0,0)==1
c.run('ssd_end_wave');assert c.tower(0,7)==4 and c.tower(0,0)==0
c.w('el_ch',180,2);assert c.shot(16,4);assert c.tower(0,7)==0 and c.tower(0,0)==0;ok('SSD: quatro ondas queimam, controlador recupera completamente')
c.phase(4);c.tower(0,0,1);c.tower(0,2,40);c.w('heat',990,2);c.run('wt_towers');assert c.v('heat',2)==993 and c.tower(0,2)==36
c.w('heat',999,2);c.run('wt_towers');assert c.v('heat',2)==1000 and c.v('hot')>0
cd=c.tower(0,2);c.run('wt_towers');assert c.tower(0,2)==cd
c.w('el_ch',220,2);assert c.shot(12,4);assert c.v('heat',2)==0 and c.v('hot')==0 and c.v('fan')==91
c.run('wt_towers');assert c.v('heat',2)==0 and c.tower(0,2)<cd;ok('GPU: calor passivo, trava real, ventilacao libera e protege')
c.phase(0);c.w('state',4);c.put('al',ord('f'));c.run('on_key');assert c.v('fast')==0
c.w('state',5);c.put('al',ord('f'));c.run('on_key');assert c.v('fast')==1
c.run('end_wave');assert c.v('fast')==0 and c.v('state')==7
c.put('al',ord('f'));c.run('on_key');assert c.v('fast')==0;ok('2x: somente onda, volta 1x ao finalizar')
c=CPU();c.w('menusel',2);c.put('al',13);c.run('k_menu');assert c.v('state')==11
for i in range(5):
 assert c.v('guidepage')==i;c.run('render');assert any(c.m[0x10000:0x10000+19200]);c.put('al',ord('d'));c.run('on_key')
assert c.v('guidepage')==0;c.put('al',ord('q'));c.run('on_key');assert c.v('state')==0;ok('guia: cinco paginas renderizadas no framebuffer, navegacao e retorno')
# HD: repeated activation must change the track even with enemies in only the current one.
c=CPU();c.phase(2);c.w('quad',2);c.enemy(0,0,1);c.enemy(0,14,40);c.enemy(0,15,88);c.run('el_hd');assert c.v('quad')==3 and c.v('seekh')==110
c.run('el_hd');assert c.v('quad')==2
ok('HD: busca nao repete trilha; retorna a trilha ocupada quando possivel')
# Hold a pending spawn so the actual tick/wave_tick cannot finish the wave.
c=CPU();c.phase(2);c.w('spawners',1,2);c.write(syms['spawners']+2,1,1);c.write(syms['spawners']+4,3000,2)
for track in (1,2,3,0):
 for j in range(36):c.run('tick')
 assert c.v('quad')==track and c.v('state')==5,(track,c.v('quad'),c.v('state'))
c.w('seekh',2);c.run('tick');assert c.v('quad')==0;c.run('tick');assert c.v('quad')==1
ok('HD: tick real percorre quatro trilhas e retoma rotacao ao fim da busca')
c=CPU();c.phase(2);c.w('spk',1)
for track,(x,y) in enumerate(((88,40),(88,88),(40,88),(40,40))):
 c.w('quad',track);c.run('draw_world');assert c.v('hq_x',2)==x and c.v('hq_y',2)==y and c.v('quad')==track
 assert c.m[0x10000+y*160+x]==5,(track,c.m[0x10000+y*160+x])
ok('HD: quatro posicoes da cabeca confirmadas no framebuffer')
# Check configured speed and health directly from compiled EXT records.
speeds=[]
for i in range(6):
 c.phase(i);speeds.append(c.read(c.v('ext',2)+30,1))
assert speeds==[3,10,6,3,3,3] and speeds[4]+speeds[4]//4<speeds[1]
ok('chefes: RAM mais rapido inclusive apos furia GPU; HD preservado e demais mais lentos')
# Each paid ability has independent notice; locked/insufficient actions do not claim success.
for i in range(4):
 c=CPU();c.phase(4);c.w('pontos',1000,2);c.put('bl',i);c.run('use_ab');assert c.v('ability_notice_id')==i and c.v('ability_notice_l')==55
 c.run('draw_ability_notice');assert any(c.m[0x10000+88*160:0x10000+97*160]);assert c.v('pontos',2)==1000-[150,150,250,400][i]
c=CPU();c.phase(0);c.w('pontos',0,2);c.put('bl',0);c.run('use_ab');assert c.v('ability_notice_l')==0
ok('habilidades: quatro avisos independentes e sem aviso falso na falta de pontos')
print('Testes direcionados concluidos. Nao substituem DOSBox/HDMI.')
# Validate framebuffer content (not just nonzero clear color) and capture actual drawn pages.
from collections import Counter
c=CPU();c.w('state',11);c.w('spk',1)
frames=[]
for i in range(5):
 c.w('guidepage',i);c.run('render');frame=bytes(c.m[0x10000:0x10000+19200]);cnt=Counter(frame);assert cnt[5]>30 and cnt[11]>30 and cnt[6]>30 and len(cnt)>4;frames.append(frame)
assert len(set(frames))==5;ok('guia: pixels de texto, sprites e cinco telas distintas')
# Visual red key is drawn in the actual framebuffer; color 8 is red in game palette.
c=CPU();c.phase(0);c.w('spk',1);c.w('el_on',2);c.w('el_kx',7);c.w('el_ky',3);c.w('el_life',55);c.run('draw_el');assert c.m[0x10000+(3*8+4)*160+7*8+5]==8;ok('teclado: destaque vermelho presente no framebuffer')
if len(sys.argv)>3:
 from PIL import Image
 # Palette is stored in the assembled data as 6-bit VGA DAC values.
 pal=bytes(c.m[syms['pal']:syms['pal']+51]);pal=[min(255,round(v*255/63)) for v in pal]+[0]*(768-51)
 montage=Image.new('RGB',(160*5,120))
 for i,frame in enumerate(frames):
  im=Image.frombytes('P',(160,120),frame);im.putpalette(pal);montage.paste(im.convert('RGB'),(160*i,0))
 montage.resize((160*5*3,120*3),Image.Resampling.NEAREST).save(sys.argv[3])
