param(
    [Parameter(Mandatory)][string]$DecodedRoot,
    [Parameter(Mandatory)][string]$CascLib,
    [Parameter(Mandatory)][string]$OutputTsv,
    [string]$CompareTo
)
$ErrorActionPreference='Stop'
$file=(Get-Item -LiteralPath $DecodedRoot).FullName
$dll=(Get-Item -LiteralPath $CascLib).FullName
$out=$ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($OutputTsv)
if ((Get-FileHash -LiteralPath $dll).Hash.ToLowerInvariant() -ne '8be4b72776a3a4eca6708cc204860c51592c8f886224dd6ccbdec03b6fa82a11') {throw 'Wrong CascLib'}
$rootHash=(Get-FileHash -LiteralPath $file -Algorithm MD5).Hash.ToLowerInvariant()
if ($rootHash -notin @('c3b3c8bc82e3a5a62e550fdde9a40c28','3df8639047d04a9cdb8b3afdae20a3d8','38e51a5494abb1b49d61d36343cf9ec3')) {throw 'Unknown MNDX root'}
if (Test-Path -LiteralPath $out) {throw 'Use a new private inventory file'}
$null=[Reflection.Assembly]::LoadFrom($dll)
$src=@'
using System;
using System.Collections;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Reflection;
using CASCLib;

public static class RootCatalogIndex {
    private sealed class QuietProgress : IProgress<ProgressInfo> {
        public void Report(ProgressInfo info) {}
    }
    private static int[] Visit(string path,bool all,Action<string,string,int> visit) {
        const BindingFlags intern=BindingFlags.Instance | BindingFlags.NonPublic;
        using var br=new BinaryReader(File.OpenRead(path));
        var type=typeof(CASCHandler).Assembly.GetType("CASCLib.MNDXRootHandler");
        var ctor=type.GetConstructors(intern|BindingFlags.Public)[0];
        var root=ctor.Invoke(new object[]{br,new ProgressReporter(new QuietProgress(),default)});
        var files=(Array)type.GetField("MarFiles",intern).GetValue(root);
        var pkgs=files.GetValue(0);
        var database=files.GetValue(2);
        var packs=(IDictionary)type.GetField("Packages",intern).GetValue(root);
        var back=(IDictionary)type.GetField("IndexByPackages",intern).GetValue(root);
        var getPkg=type.GetMethod("FindMNDXPackage",intern);
        var getEntry=type.GetMethod("FindMNDXInfo",intern);
        foreach(var item in (IEnumerable)pkgs.GetType().GetMethod("EnumerateFiles").Invoke(pkgs,null)) {
            var name=(string)item.GetType().GetProperty("FoundPath").GetValue(item);
            int i=(int)item.GetType().GetProperty("FileNameIndex").GetValue(item);
            packs.Add(i,name);back.Add(name,i);
            if(packs.Count>10000) throw new InvalidDataException("Too many packages");
        }
        int visited=0, matched=0;
        foreach(var item in (IEnumerable)database.GetType().GetMethod("EnumerateFiles").Invoke(database,null)) {
            if(++visited>1500000) throw new InvalidDataException("Root exceeds filename bound");
            string n=((string)item.GetType().GetProperty("FoundPath").GetValue(item)).Replace('\\','/').ToLowerInvariant();
            if(n.Length>2048 || n.Contains('\t') || n.Contains('\r') || n.Contains('\n')) throw new InvalidDataException("Invalid path");
            if(!(all || n.EndsWith(".galaxy",StringComparison.Ordinal) || (n.Contains("/gamedata/") && n.EndsWith(".xml",StringComparison.Ordinal)) ||
                n.StartsWith("mods/heroesmapmods/battlegroundmapmods/dragonshire.stormmod/",StringComparison.Ordinal))) continue;
            if(++matched>(all?1500000:50000)) throw new InvalidDataException("Inventory exceeds bound");
            int group=(int)getPkg.Invoke(root,new object[]{n});
            var entry=getEntry.Invoke(root,new object[]{n,group});
            if(entry==null) throw new InvalidDataException("Missing matching member: "+n);
            var key=(MD5Hash)entry.GetType().GetField("cKey").GetValue(entry);
            int size=(int)entry.GetType().GetField("FileSize").GetValue(entry);
            if(size<0) throw new InvalidDataException("Invalid member size");
            visit(n,key.ToHexString().ToLowerInvariant(),size);
        }
        if(visited!=(int)type.GetProperty("Count").GetValue(root)) throw new InvalidDataException("Incomplete MNDX scan");
        return new[]{packs.Count, visited, matched};
    }
    public static int[] Scan(string path,string dest) {
        using var fp=new FileStream(dest,FileMode.CreateNew,FileAccess.Write);
        using var w=new StreamWriter(fp);
        return Visit(path,false,(n,k,s)=>w.WriteLine(n+"\t"+k+"\t"+s.ToString(CultureInfo.InvariantCulture)));
    }
    public static int[] Compare(string oldPath,string newPath,string dest) {
        var old=new Dictionary<string,(string key,int size)>(1300000,StringComparer.Ordinal);
        int[] a=Visit(oldPath,true,(n,k,s)=>old.Add(n,(k,s)));
        var seen=new HashSet<string>(StringComparer.Ordinal);
        using var fp=new FileStream(dest,FileMode.CreateNew,FileAccess.Write);
        using var w=new StreamWriter(fp);
        int same=0, changed=0, added=0;
        int[] b=Visit(newPath,true,(n,k,s)=>{
            if(!seen.Add(n)) throw new InvalidDataException("Duplicate new filename: "+n);
            if(!old.TryGetValue(n,out var before)){
                added++;w.WriteLine(String.Join("\t",n,"","",k,s.ToString(CultureInfo.InvariantCulture)));
            }else if(before.key==k && before.size==s){same++;}
            else{
                changed++;w.WriteLine(String.Join("\t",n,before.key,before.size.ToString(CultureInfo.InvariantCulture),k,s.ToString(CultureInfo.InvariantCulture)));
            }
        });
        int missing=0;
        foreach(var item in old){
            if(!seen.Contains(item.Key)){
                missing++;w.WriteLine(String.Join("\t",item.Key,item.Value.key,item.Value.size.ToString(CultureInfo.InvariantCulture),"",""));
            }
        }
        if(same+changed+missing!=a[1] || same+changed+added!=b[1])throw new InvalidDataException("Partition mismatch");
        return new[]{a[0],a[1],b[0],b[1],same,changed,added,missing};
    }
}
'@
Add-Type -TypeDefinition $src -ReferencedAssemblies @($dll,'System.Collections.dll','System.Threading.dll')
if($CompareTo){
    $current=(Get-Item -LiteralPath $CompareTo).FullName
    $nextByRoot=@{'c3b3c8bc82e3a5a62e550fdde9a40c28'='3df8639047d04a9cdb8b3afdae20a3d8';'3df8639047d04a9cdb8b3afdae20a3d8'='38e51a5494abb1b49d61d36343cf9ec3'}
    $actual=(Get-FileHash -LiteralPath $current -Algorithm MD5).Hash.ToLowerInvariant()
    if($nextByRoot[$rootHash] -ne $actual){throw 'Expected adjacent supported roots in build order'}
    $v=[RootCatalogIndex]::Compare($file,$current,$out)
    [ordered]@{old_root_md5=$rootHash;new_root_md5=$actual;old_packages=$v[0];old_visited=$v[1];
        new_packages=$v[2];new_visited=$v[3];equal=$v[4];changed=$v[5];added=$v[6];removed=$v[7];
        tsv_sha256=(Get-FileHash -LiteralPath $out).Hash.ToLowerInvariant()}|ConvertTo-Json
}else{
    $counts=[RootCatalogIndex]::Scan($file,$out)
    [ordered]@{decoded_root_md5=$rootHash;packages=$counts[0];visited=$counts[1];matched=$counts[2];
        tsv_sha256=(Get-FileHash -LiteralPath $out).Hash.ToLowerInvariant()}|ConvertTo-Json
}
