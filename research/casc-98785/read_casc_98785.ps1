param(
    [Parameter(Mandatory)][string]$PathsJson,
    [Parameter(Mandatory)][string]$OutputDirectory,
    [Parameter(Mandatory)][string]$CascLib,
    [Parameter(Mandatory)][string]$Installed,
    [string]$HistoricalConfigSource,
    [ValidateSet('98348','98785','98858')][string]$TargetBuild,
    [switch]$CatalogInventory,
    [switch]$SaveDecodedRoot
)
$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest
$storage = (Get-Item -LiteralPath $Installed).FullName
$dll = (Get-Item -LiteralPath $CascLib).FullName
$dst = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($OutputDirectory)
$paths = @(Get-Content -LiteralPath $PathsJson -Raw | ConvertFrom-Json)
if ($paths.Count -notin (1..256) -or @($paths | Sort-Object -Unique).Count -ne $paths.Count) { throw 'Expected 1 to 256 unique member paths' }
foreach ($member in $paths) {
    if ($member -isnot [string] -or $member -cnotmatch '^(mods|maps)/[a-z0-9._()/ -]+$' -or
        $member -match '(^|/)\.{1,2}(/|$)|//|/$') { throw "Invalid member path $member" }
}
$protect = $storage.TrimEnd([IO.Path]::DirectorySeparatorChar)
if ($dst.Equals($protect,[StringComparison]::OrdinalIgnoreCase) -or
    $dst.StartsWith($protect+[IO.Path]::DirectorySeparatorChar,[StringComparison]::OrdinalIgnoreCase)) { throw 'Choose an output outside installed storage' }
if (Test-Path -LiteralPath $dst) { throw 'Choose a new private output directory' }
$dllHash = (Get-FileHash -LiteralPath $dll -Algorithm SHA256).Hash.ToLowerInvariant()
if ($dllHash -ne '8be4b72776a3a4eca6708cc204860c51592c8f886224dd6ccbdec03b6fa82a11') {throw 'Unexpected CascLib binary'}

$buildKey = '4e1fa2fae363e4c561fa8b038970389b'
$cdnKey = 'c34b1c630a1834ea835e6401212eebed'
$rootKey = '3df8639047d04a9cdb8b3afdae20a3d8'
$configSource = $storage
$version = '2.57.1.98785'
$buildName = 'B98785'
if (-not $TargetBuild) {$TargetBuild = if ($HistoricalConfigSource) {'98348'} else {'98785'}}
if ($HistoricalConfigSource) {$configSource = (Get-Item -LiteralPath $HistoricalConfigSource).FullName}
if ($TargetBuild -eq '98858') {
    if ($HistoricalConfigSource) {throw 'Use installed 98858 storage for this target'}
    $buildKey = '6771afb0d195e1fc304d352fb00613c9'
    $cdnKey = 'c4c30858ae105b3787872d17410004e0'
    $rootKey = '38e51a5494abb1b49d61d36343cf9ec3'
    $version = '2.57.1.98858'
    $buildName = 'B98858'
}
if ($TargetBuild -eq '98348') {
    $buildKey = 'a64c9b7ebf1c6a811ffefad97865ed80'
    $cdnKey = '5146a61f539c29687d886efcc8de1e2d'
    $rootKey = 'c3b3c8bc82e3a5a62e550fdde9a40c28'
    $version = '2.57.0.98348'
    $buildName = 'B98348'
}
$stage = Join-Path $dst 'config.private'
$checks = [ordered]@{}
function Copy-Config([string]$relative,[string]$key) {
    $source = Join-Path $configSource $relative
    $target = Join-Path $stage $relative
    if ((Get-Item -LiteralPath $source).Length -gt 262144) {throw 'Configuration size exceeds the inspection bound'}
    $bytes = [IO.File]::ReadAllBytes($source)
    if ($key -and [Convert]::ToHexString([Security.Cryptography.MD5]::HashData($bytes)).ToLowerInvariant() -ne $key) {throw 'Configuration hash differs'}
    [IO.Directory]::CreateDirectory([IO.Path]::GetDirectoryName($target)) | Out-Null
    [IO.File]::WriteAllBytes($target,$bytes)
    $checks[$relative] = (Get-FileHash -LiteralPath $target -Algorithm SHA256).Hash.ToLowerInvariant()
}
Copy-Config '.build.info' ''
foreach ($key in $buildKey,$cdnKey) {Copy-Config ("HeroesData/config/{0}/{1}/{2}" -f $key.Substring(0,2),$key.Substring(2,2),$key) $key}
$asm = [Reflection.Assembly]::LoadFrom($dll)
if (@($asm.GetReferencedAssemblies() | Where-Object {-not $_.Name.StartsWith('System.')})) {throw 'Unexpected CascLib dependency'}
$src = @'
using System;
using System.Collections;
using System.IO;
using System.Net.Http;
using System.Reflection;
using System.Security.Cryptography;
using System.Threading;
using System.Threading.Tasks;
using CASCLib;

public sealed class LocalOnlyTransport : HttpMessageHandler {
    public int Attempts;
    protected override Task<HttpResponseMessage> SendAsync(HttpRequestMessage request,CancellationToken cancel) {
        Interlocked.Increment(ref Attempts);
        throw new InvalidOperationException("Local CASC transport denies network requests");
    }
}
public sealed class LocalLog : ILoggerOptions {
    public string LogFileName { get; }
    public bool TimeStamp => false;
    public LocalLog(string name) { LogFileName=name; }
}
public sealed class MndxMembers {
    const BindingFlags Internal = BindingFlags.Instance | BindingFlags.NonPublic;
    readonly CASCHandler handler;
    readonly MethodInfo findPackage,findInfo;
    readonly object root;
    public int PackageCount { get; private set; }
    public static string Key(CASCConfig config) => config.RootCKey.ToHexString().ToLowerInvariant();
    public static string CheckRoot(CASCHandler handler,CASCConfig config,string savePath) {
        if(!handler.Encoding.GetEntry(config.RootCKey,out var entry) || entry.Size<1 || entry.Size>128L*1024*1024)
            throw new InvalidDataException("Missing or oversized root");
        using var stream=handler.OpenFile(entry.Keys[0]);
        if(savePath==null || savePath.Length==0) return Convert.ToHexString(MD5.HashData(stream)).ToLowerInvariant();
        var raw=new byte[checked((int)entry.Size)];
        stream.ReadExactly(raw);
        if(stream.ReadByte()!=-1) throw new InvalidDataException("Root size mismatch");
        string actual=Convert.ToHexString(MD5.HashData(raw)).ToLowerInvariant();
        if(actual!=Key(config)) throw new InvalidDataException("Root content mismatch");
        using var fp=new FileStream(savePath,FileMode.CreateNew,FileAccess.Write);
        fp.Write(raw,0,raw.Length);
        return actual;
    }
    public MndxMembers(CASCHandler h) {
        handler=h; root=h.Root;
        var type=root.GetType();
        if(type.FullName!="CASCLib.MNDXRootHandler" || h.Root.Count<1 || h.Root.Count>1500000)
            throw new InvalidDataException("Unexpected root kind or name count");
        var mar=(Array)type.GetField("MarFiles",Internal).GetValue(root);
        var table=mar.GetValue(0);
        var names=(IEnumerable)table.GetType().GetMethod("EnumerateFiles").Invoke(table,null);
        var byIndex=(IDictionary)type.GetField("Packages",Internal).GetValue(root);
        var byName=(IDictionary)type.GetField("IndexByPackages",Internal).GetValue(root);
        foreach(var item in names) {
            if(++PackageCount>10000) throw new InvalidDataException("Package count exceeded");
            string path=(string)item.GetType().GetProperty("FoundPath").GetValue(item);
            int index=(int)item.GetType().GetProperty("FileNameIndex").GetValue(item);
            byIndex.Add(index,path); byName.Add(path,index);
        }
        findPackage=type.GetMethod("FindMNDXPackage",Internal);
        findInfo=type.GetMethod("FindMNDXInfo",Internal);
    }
    public object[] Read(string path) {
        int package=(int)findPackage.Invoke(root,new object[]{path});
        var info=findInfo.Invoke(root,new object[]{path,package});
        if(info==null) throw new FileNotFoundException("Missing MNDX member",path);
        var ckey=(MD5Hash)info.GetType().GetField("cKey").GetValue(info);
        if(!handler.Encoding.GetEntry(ckey,out var entry) || entry.Size<0 || entry.Size>16L*1024*1024)
            throw new InvalidDataException("Missing or oversized member: "+path);
        using var stream=handler.OpenFile(entry.Keys[0]);
        var raw=new byte[checked((int)entry.Size)];
        stream.ReadExactly(raw);
        string actual=Convert.ToHexString(MD5.HashData(raw)).ToLowerInvariant();
        if(stream.ReadByte()!=-1 || actual!=ckey.ToHexString().ToLowerInvariant()) throw new InvalidDataException("Member content key differs");
        return new object[]{raw,actual,entry.Keys[0].ToHexString().ToLowerInvariant(),package};
    }
    public int WriteCatalogInventory(string file) {
        var type=root.GetType();
        var mar=(Array)type.GetField("MarFiles",Internal).GetValue(root);
        var table=mar.GetValue(2);
        var names=(IEnumerable)table.GetType().GetMethod("EnumerateFiles").Invoke(table,null);
        int visited=0, matched=0;
        using var outfile=new FileStream(file,FileMode.CreateNew,FileAccess.Write);
        using var writer=new StreamWriter(outfile);
        foreach(var item in names) {
            if(++visited>1500000) throw new InvalidDataException("MNDX filename count exceeds bound");
            string path=((string)item.GetType().GetProperty("FoundPath").GetValue(item)).Replace('\\','/').ToLowerInvariant();
            if(path.Length>2048 || path.Contains('\t') || path.Contains('\n') || path.Contains('\r')) throw new InvalidDataException("Unexpected path");
            if(!(path.EndsWith(".galaxy",StringComparison.Ordinal) ||
                 (path.Contains("/gamedata/") && path.EndsWith(".xml",StringComparison.Ordinal)) ||
                 path.StartsWith("mods/heroesmapmods/battlegroundmapmods/dragonshire.stormmod/",StringComparison.Ordinal))) continue;
            if(++matched>50000) throw new InvalidDataException("Catalog inventory exceeds bound");
            int package=(int)findPackage.Invoke(root,new object[]{path});
            var info=findInfo.Invoke(root,new object[]{path,package});
            if(info==null) throw new InvalidDataException("Missing MNDX entry: "+path);
            var ckey=(MD5Hash)info.GetType().GetField("cKey").GetValue(info);
            var key=ckey.ToHexString().ToLowerInvariant();
            if(!handler.Encoding.GetEntry(ckey,out var entry)) throw new InvalidDataException("Cannot resolve CKey: "+key);
            writer.WriteLine(path+"\t"+key+"\t"+entry.Size.ToString(System.Globalization.CultureInfo.InvariantCulture));
        }
        if(visited!=handler.Root.Count) throw new InvalidDataException("Incomplete MNDX traversal");
        return matched;
    }
}
'@
Add-Type -TypeDefinition $src -ReferencedAssemblies @($dll,'System.Net.Http.dll','System.Threading.dll','System.Collections.dll','System.Security.Cryptography.dll')
$guard = [LocalOnlyTransport]::new()
$http = [Net.Http.HttpClient]::new($guard)
try { $null=$http.GetAsync('https://offline-canary.invalid/').GetAwaiter().GetResult() } catch { if($guard.Attempts -ne 1){throw} }
if($guard.Attempts -ne 1){throw 'HTTP transport guard failed'}
$guard.Attempts=0
[CASCLib.CASCConfig]::UseOnlineFallbackForMissingFiles=$false
[CASCLib.CASCConfig]::LoadFlags=[CASCLib.LoadFlags]::None
[CASCLib.CASCConfig]::ValidateData=$true
[CASCLib.CASCConfig]::ThrowOnFileNotFound=$true
[CASCLib.CASCConfig]::ThrowOnMissingDecryptionKey=$true
[CASCLib.CDNCache]::Enabled=$false
[CASCLib.CDNCache]::CacheData=$false
[CASCLib.CDNCache]::CachePath=Join-Path $dst 'disabled-cache'
$cfg=[CASCLib.CASCConfig]::LoadLocalStorageConfig($stage,'hero',[LocalLog]::new((Join-Path $dst 'casc.private.log')))
if($cfg.OnlineMode -or $cfg.GameType.ToString() -ne 'HotS' -or $cfg.VersionName -ne $version -or
   $cfg.BuildName -ne $buildName -or [MndxMembers]::Key($cfg) -ne $rootKey -or $cfg.GetBuildInfoVariable('BuildKey') -ne $buildKey) {
    throw 'Active installed configuration differs'
}
$cfg.GetType().GetProperty('BasePath').SetValue($cfg,$storage)
$handler=[CASCLib.CASCHandler]::OpenStorage($cfg,$http,$null)
$result=[Collections.Generic.List[object]]::new()
try {
    $savePath=if($SaveDecodedRoot){Join-Path $dst 'root.private.mndx'}else{''}
    if([MndxMembers]::CheckRoot($handler,$cfg,$savePath) -ne $rootKey){ throw 'Actual decoded MNDX root differs' }
    $reader=[MndxMembers]::new($handler)
    $rootNames=$handler.Root.Count
    if ($CatalogInventory) {$catalogMatches=$reader.WriteCatalogInventory((Join-Path $dst 'catalog.private.tsv'))}
    $total=0L
    foreach($path in $paths) {
        $value=$reader.Read($path)
        $raw=[byte[]]$value[0]
        $total+=$raw.Length
        if($total -gt 128MB){throw 'Total output bound exceeded'}
        $file = Join-Path (Join-Path $dst 'members.private') $path
        [IO.Directory]::CreateDirectory([IO.Path]::GetDirectoryName($file)) | Out-Null
        $stream=[IO.File]::Open($file,[IO.FileMode]::CreateNew,[IO.FileAccess]::Write)
        try {$stream.Write($raw)} finally {$stream.Dispose()}
        $result.Add([ordered]@{casc_path=$path; bytes=$raw.Length; casc_content_md5=$value[1]; encoded_key=$value[2];
            package_index=$value[3]; sha256=(Get-FileHash -LiteralPath $file -Algorithm SHA256).Hash.ToLowerInvariant()})
    }
} finally {
    try { $handler.Clear(); $cleanup='ok' } catch {
        # CascLib's bounded path skips a full root tree, which Clear() assumes was built.
        if ($_.Exception.GetBaseException() -isnot [NullReferenceException]) {throw}
        $cleanup=$_.Exception.GetBaseException().GetType().Name
    }
    $http.Dispose()
}
foreach ($key in $checks.Keys) {
    if ((Get-FileHash -LiteralPath (Join-Path $configSource $key) -Algorithm SHA256).Hash.ToLowerInvariant() -ne $checks[$key]) {throw 'Source configuration changed'}
}
if ($guard.Attempts -ne 0) {throw 'CASC attempted network access'}
$report=[ordered]@{version=$version; build_key=$buildKey; cdn_key=$cdnKey; root_md5=$rootKey;
    dll_sha256=$dllHash; root_declared_names=$rootNames; packages=$reader.PackageCount; content_bytes=$total;
    blocked_http_attempts=$guard.Attempts; handler_clear=$cleanup; members=$result}
if ($CatalogInventory) {$report.catalog_matches=$catalogMatches}
[IO.File]::WriteAllText((Join-Path $dst 'members.json'),($report|ConvertTo-Json -Depth 6)+[Environment]::NewLine,[Text.UTF8Encoding]::new($false))
Write-Output ("Read {0} members and verified {1} bytes from {2}" -f $result.Count,$total,$rootKey)
