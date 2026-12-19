import java.io.*;
import java.net.*;
import java.util.*;
import org.apache.hadoop.conf.Configuration;
import org.apache.hadoop.fs.*;
import org.apache.hadoop.hdfs.DFSInputStream;
import org.apache.hadoop.hdfs.protocol.*;
import org.apache.hadoop.net.StandardSocketFactory;

public class Read4 {
 public static void main(String[] args)throws Exception{
  var streams=new HashMap<String,FSDataInputStream>();
  for(String policy:List.of("forced","natural","ec")){
   var conf=new Configuration();
   var fs=FileSystem.newInstance(conf);
   var in=fs.open(new Path("/pilot/"+(policy.equals("ec")?"ec":"rf")+"/sample"));
   streams.put(policy,in);
   if(policy.equals("forced")){
    var field=DFSInputStream.class.getDeclaredField("locatedBlocks");
    field.setAccessible(true);
    var blocks=(LocatedBlocks)field.get(in.getWrappedStream());
    var loc=blocks.getLocatedBlocks().get(1).getLocations();
    var target=Arrays.stream(loc).filter(x->x.getXferPort()==19105).findFirst().orElseThrow();
    Arrays.fill(loc,target);
   }
  }
  byte[][] ref=new byte[64][];
  for(int i=43;i<64;i++)ref[i]=Probe.data(i);
  var buf=new byte[65536];
  for(var in:streams.values())for(int i=0;i<100;i++)in.readFully(131L<<20,buf);
  System.out.println("READY");
  var br=new BufferedReader(new InputStreamReader(System.in));
  for(String line;(line=br.readLine())!=null;){
   var parts=line.split(" ");
   var in=streams.get(parts[0]);
   var output=new StringBuilder();
   for(int i=1;i<parts.length;i++){
    int pos=Integer.parseInt(parts[i]),off=pos%(3<<20);
    long start=System.nanoTime();
    in.readFully(pos,buf);
    long end=System.nanoTime();
    if(!Arrays.equals(buf,0,65536,ref[pos/(3<<20)],off,off+65536))throw new IOException("corrupt");
    output.append(start+","+end+" ");
   }
   System.out.println(output);
  }
 }
}
