using System;
using System.Collections.Generic;
using System.IO;
using System.IO.Compression;
using System.Security.Cryptography;
using System.Text;
using System.Text.RegularExpressions;
using System.Web.Script.Serialization;
using Microsoft.Win32;

class LogeModsBuilder {
 static void Check(bool ok,string msg){if(!ok)throw new Exception(msg);}
 static string Hex(byte[] b){return BitConverter.ToString(b).Replace("-","").ToLowerInvariant();}
 static byte[] SHA1Bytes(byte[] b){using(var h=SHA1.Create())return h.ComputeHash(b);}
 static string SHA256Hex(byte[] b){using(var h=SHA256.Create())return Hex(h.ComputeHash(b));}
 static byte[] Bytes(BinaryReader r,int n){Check(n>=0 && n<=25000000,"Invalid length");var b=r.ReadBytes(n);Check(b.Length==n,"Truncated input");return b;}
 static byte[] FromHex(string s){Check(s.Length%2==0,"Invalid edit");var o=new byte[s.Length/2];for(int i=0;i<o.Length;i++)o[i]=Convert.ToByte(s.Substring(i*2,2),16);return o;}
 static Dictionary<string,object> D(object v){return (Dictionary<string,object>)v;}
 static object[] A(object v){return (object[])v;}
 static string S(Dictionary<string,object> x,string k){return (string)x[k];}
 static string UString(BinaryReader r){int n=r.ReadInt32();Check(n!=0 && Math.Abs((long)n)<4096,"Invalid package name");return (n>0?Encoding.UTF8.GetString(Bytes(r,n)):Encoding.Unicode.GetString(Bytes(r,-n*2))).TrimEnd('\0');}
 static void WString(BinaryWriter w,string s){var b=Encoding.UTF8.GetBytes(s+"\0");w.Write(b.Length);w.Write(b);}
 static Dictionary<string,object> Json(string p){var js=new JavaScriptSerializer();js.MaxJsonLength=20*1024*1024;return D(js.DeserializeObject(File.ReadAllText(p,Encoding.UTF8)));}
 static int Ext(byte[] src,ref int i,int n){if(n==15){int x;do{Check(i<src.Length,"Invalid LZ4 length");x=src[i++];n+=x;}while(x==255);}return n;}
 static void Lz4(byte[] src,byte[] dst,ref int pos,int limit){
  int i=0;
  while(i<src.Length){
   int token=src[i++],len=Ext(src,ref i,token>>4);
   Check(i+len<=src.Length && pos+len<=limit,"Invalid literal");
   Buffer.BlockCopy(src,i,dst,pos,len);i+=len;pos+=len;
   if(i==src.Length)break;
   Check(i+2<=src.Length,"Invalid LZ4 offset");
   int dist=src[i]|(src[i+1]<<8);i+=2;int m=Ext(src,ref i,token&15)+4;
   Check(dist>0&&dist<=65535&&dist<=pos&&pos+m<=limit,"Invalid LZ4 match");
   for(int z=0;z<m;z++){dst[pos]=dst[pos-dist];pos++;}
  }
  Check(pos==limit,"Invalid decompressed length");
 }
 static Dictionary<string,byte[]> ReadSources(string path,Dictionary<string,object> group){
  Check(Path.GetFileName(S(group,"pak"))==S(group,"pak"),"Invalid source package");
  var want=new Dictionary<string,Dictionary<string,object>>(StringComparer.Ordinal);
  foreach(var item in A(group["assets"])){var rule=D(item);want.Add(S(rule,"asset"),rule);}
  var found=new Dictionary<string,byte[]>(StringComparer.Ordinal);
  using(var f=File.OpenRead(path))using(var br=new BinaryReader(f)){
   Check(f.Length>44,"Truncated PAK");f.Seek(-44,SeekOrigin.End);uint magic=br.ReadUInt32(),v=br.ReadUInt32();long offset=br.ReadInt64(),size=br.ReadInt64();var hash=Bytes(br,20);
   Check(magic==0x5a6f12e1&&v==0x10003&&offset>=0&&size>0&&size<25000000&&offset+size==f.Length-44,"Unsupported local package");
   f.Seek(offset,SeekOrigin.Begin);var raw=Bytes(br,(int)size);
   Check(Hex(SHA1Bytes(raw))==Hex(hash)&&Hex(hash)==S(group,"index_sha1"),"Game version or package checksum differs. No output written.");
   using(var r=new BinaryReader(new MemoryStream(raw))){
    string mount=group.ContainsKey("mount")?S(group,"mount"):"../../../StateOfDecay2/Content/";
    Check(UString(r)==mount,"Wrong package mount point");int count=r.ReadInt32();Check(count>0&&count<300000,"Invalid entry count");
    for(int j=0;j<count;j++){
     string name=UString(r);long off=r.ReadInt64(),s0=r.ReadInt64(),u=r.ReadInt64();uint cm=r.ReadUInt32();var sha=Bytes(r,20);var blk=new List<Tuple<long,long>>();
     if(cm!=0){int k=r.ReadInt32();Check(k>0&&k<10000,"Invalid block count");for(int l=0;l<k;l++)blk.Add(Tuple.Create(r.ReadInt64(),r.ReadInt64()));}
     byte flags=r.ReadByte();uint bs=r.ReadUInt32();if(!want.ContainsKey(name))continue;
     Check(flags==0&&cm==259&&u>0&&u<6000000&&s0>=0&&s0<25000000&&bs>0&&bs<=65536,"Only known unencrypted entries are supported");
     var output=new byte[(int)u];int pos=0;using(var comp=new MemoryStream()){
      foreach(var pair in blk){long a=pair.Item1,b=pair.Item2;Check(a>=0&&b>a&&b<=offset&&b-a<25000000,"Invalid block bounds");f.Seek(a,SeekOrigin.Begin);var part=Bytes(br,(int)(b-a));comp.Write(part,0,part.Length);Lz4(part,output,ref pos,Math.Min(pos+(int)bs,(int)u));}
      Check(pos==u&&comp.Length==s0&&Hex(SHA1Bytes(comp.ToArray()))==Hex(sha),"Corrupt package entry");}
     Check(SHA256Hex(output)==S(want[name],"source_sha256"),"Original asset hash differs");found.Add(name,output);
    }
    Check(r.BaseStream.Position==raw.Length&&found.Count==want.Count,"Missing expected assets");
   }
  }
  return found;
 }
 static byte[] Patch(byte[] src,Dictionary<string,object> rule){
  using(var o=new MemoryStream()){int pos=0;foreach(var e in A(rule["edits"])){var a=A(e);int l=Convert.ToInt32(a[0]),r=Convert.ToInt32(a[1]);Check(pos<=l&&l<=r&&r<=src.Length,"Invalid edit");o.Write(src,pos,l-pos);var b=FromHex((string)a[2]);o.Write(b,0,b.Length);pos=r;}o.Write(src,pos,src.Length-pos);var result=o.ToArray();Check(SHA256Hex(result)==S(rule,"result_sha256"),"Result asset hash differs");return result;}
 }
 static void Entry(BinaryWriter w,long offset,byte[] data){w.Write(offset);w.Write((long)data.Length);w.Write((long)data.Length);w.Write((uint)0);w.Write(SHA1Bytes(data));w.Write((byte)0);w.Write((uint)0);}
 static byte[] Build(string source,Dictionary<string,object> full){
  var files=new SortedDictionary<string,byte[]>(StringComparer.Ordinal);
  var groups=full.ContainsKey("sources")?A(full["sources"]):new object[]{full};
  foreach(var g in groups){var group=D(g);var originals=ReadSources(Path.Combine(source,S(group,"pak")),group);foreach(var x in A(group["assets"])){var rule=D(x);string target=rule.ContainsKey("target")?S(rule,"target"):S(rule,"asset");Check(!target.Contains("..")&&!target.StartsWith("/")&&!target.Contains("\\"),"Invalid destination asset");files.Add(target,Patch(originals[S(rule,"asset")],rule));}}
  using(var buf=new MemoryStream())using(var w=new BinaryWriter(buf))using(var idx=new MemoryStream())using(var iw=new BinaryWriter(idx)){
   WString(iw,"../../../");iw.Write(files.Count);
   foreach(var kv in files){WString(iw,"StateOfDecay2/Content/"+kv.Key);Entry(iw,buf.Position,kv.Value);Entry(w,0,kv.Value);w.Write(kv.Value);}
   byte[] index=idx.ToArray();long offset=buf.Position;w.Write(index);w.Write((uint)0x5a6f12e1);w.Write((uint)3);w.Write(offset);w.Write((long)index.Length);w.Write(SHA1Bytes(index));w.Flush();
   var result=buf.ToArray();Check(SHA256Hex(result)==S(full,"pak_sha256"),"Generated PAK checksum differs");return result;
  }
 }
 static string FindSteam(){
  var libs=new HashSet<string>(StringComparer.OrdinalIgnoreCase);
  foreach(var root in new[]{Environment.GetFolderPath(Environment.SpecialFolder.ProgramFilesX86),Environment.GetFolderPath(Environment.SpecialFolder.ProgramFiles)})if(!String.IsNullOrEmpty(root))libs.Add(Path.Combine(root,"Steam"));
  try{using(var key=Registry.CurrentUser.OpenSubKey(@"Software\Valve\Steam")){if(key!=null){var value=key.GetValue("SteamPath") as string;if(!String.IsNullOrEmpty(value))libs.Add(value.Replace('/','\\'));}}}catch{}
  try{using(var key=Registry.LocalMachine.OpenSubKey(@"SOFTWARE\WOW6432Node\Valve\Steam")){if(key!=null){var value=key.GetValue("InstallPath") as string;if(!String.IsNullOrEmpty(value))libs.Add(value);}}}catch{}
  foreach(var steam in new List<string>(libs)){
   var vdf=Path.Combine(steam,@"steamapps\libraryfolders.vdf");if(File.Exists(vdf)){
    foreach(Match m in Regex.Matches(File.ReadAllText(vdf), "\"path\"\\s*\"([^\"]+)\"",RegexOptions.IgnoreCase))libs.Add(m.Groups[1].Value.Replace("\\\\","\\"));
   }
  }
  foreach(var steam in libs){var p=Path.Combine(steam,@"steamapps\common\StateOfDecay2\StateOfDecay2\Content\Paks");if(Directory.Exists(p))return p;}return null;
 }
 static string Arg(string[] args,string key){for(int i=0;i+1<args.Length;i++)if(args[i]==key)return args[i+1];return null;}
 static int Main(string[] args){
  try{
   string root=AppDomain.CurrentDomain.BaseDirectory, source=Arg(args,"--game-paks"),outPath=Arg(args,"--output"),lang=Arg(args,"--language");
   bool manual=outPath!=null;
   if(source==null){source=FindSteam();if(source==null){Console.WriteLine("Steam game folder not found. Paste the path to the game's Content/Paks folder:");source=Console.ReadLine().Trim().Trim('"');}}
   source=Path.GetFullPath(source);Check(Directory.Exists(source),"Game Paks folder not found");
   string manifest=Path.Combine(root,"changes.json");
   if(!File.Exists(manifest)){string[] supported={"en","de","zh-cn","pt-br","ru","es-419","fr","it"};if(lang==null){Console.WriteLine("Language / Sprache: en (default), de, zh-cn, pt-br, ru, es-419, fr, it");lang=Console.ReadLine().Trim().ToLowerInvariant();if(lang=="")lang="en";}Check(Array.IndexOf(supported,lang)>=0,"Unsupported language");manifest=Path.Combine(root,"changes_"+lang+".json");}
   var full=Json(manifest);string mod=full.ContainsKey("candidate")?S(full,"candidate"):new DirectoryInfo(root.TrimEnd('\\')).Name;
   if(!manual)outPath=Path.Combine(root,"LogeMods_"+Regex.Replace(mod,"[^a-zA-Z0-9_-]","_")+(lang==null?"":"_"+lang)+"_P.pak");
   outPath=Path.GetFullPath(outPath);Check(Path.GetExtension(outPath).Equals(".pak",StringComparison.OrdinalIgnoreCase)&&!File.Exists(outPath)&&!outPath.StartsWith(source.TrimEnd('\\')+"\\",StringComparison.OrdinalIgnoreCase),"Choose a new PAK outside game files; no overwrite");
   string zip=Path.ChangeExtension(outPath,".zip");if(!manual)Check(!File.Exists(zip),"Output archive already exists; move it first.");
   Console.WriteLine("Checking original Steam game files...");
   byte[] result=Build(source,full);
   using(var f=new FileStream(outPath,FileMode.CreateNew,FileAccess.Write))f.Write(result,0,result.Length);
   if(!manual){using(var s=new FileStream(zip,FileMode.CreateNew))using(var z=new ZipArchive(s,ZipArchiveMode.Create)){var e=z.CreateEntry(Path.GetFileName(outPath),CompressionLevel.Optimal);using(var dest=e.Open())dest.Write(result,0,result.Length);}Console.WriteLine("DONE. Drag this ZIP into Vortex:");Console.WriteLine(zip);}
   else Console.WriteLine("PASS: "+outPath);
   return 0;
  }catch(Exception e){Console.Error.WriteLine("STOP: "+e.Message);return 1;}
 }
}
