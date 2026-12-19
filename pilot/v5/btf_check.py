import struct
b=open('/sys/kernel/btf/vmlinux','rb').read()
_,_,_,h,o,l,s,_=struct.unpack_from('<HBBIIIII',b)
def name(n):return b[h+s+n:b.index(b'\0',h+s+n)].decode()
i=h+o;types={};j=0
while i<h+o+l:
 n,a,z=struct.unpack_from('<III',b,i);i+=12;j+=1
 k=(a>>24)&31;v=a&65535
 size={1:4,3:12,4:12*v,5:12*v,6:8*v,13:8*v,14:4,15:12*v,17:4,19:12*v}.get(k,0)
 types[j]=(name(n),k,v,z,b[i:i+size]);i+=size
def members(t,depth=0,base=0):
 n,k,v,z,data=types[t]
 if depth>4 or k not in (4,5):return
 for j in range(v):
  a,tid,off=struct.unpack_from('<III',data,j*12)
  print(' '*depth,name(a),base+off//8,types[tid][:2])
  if not name(a):members(tid,depth+1,base+off//8)
for t,(n,k,v,z,data) in types.items():
 if n in ('folio','page','folio_batch','address_space','inode','super_block') and k==4:
  print(n);members(t)
 if n=='pageflags' and k==6:
  print([(name(a),off) for a,off in struct.iter_unpack('<II',data)][:10])
