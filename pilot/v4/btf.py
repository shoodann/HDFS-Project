import struct
b=open('/sys/kernel/btf/vmlinux','rb').read()
_,_,_,h,o,l,s,_=struct.unpack_from('<HBBIIIII',b)
def name(i):return b[h+s+i:b.index(b'\0',h+s+i)].decode()
i=h+o
while i<h+o+l:
 n,a,z=struct.unpack_from('<III',b,i);i+=12
 k=(a>>24)&31;v=a&65535
 if k==4 and name(n) in ['inode','address_space','folio_batch']:
  for j in range(v):
   m,_,off=struct.unpack_from('<III',b,i+j*12)
   if name(m) in ['host','i_ino','nr','folios','i_sb']:print(name(n),name(m),off//8)
 i+={1:4,3:12,4:12*v,5:12*v,6:8*v,13:8*v,14:4,15:12*v,17:4,19:12*v}.get(k,0)
