param(
    [Parameter(Mandatory)][string]$ParentMap,
    [Parameter(Mandatory)][string]$CandidateMap,
    [Parameter(Mandatory)][string]$Manifest,
    [Parameter(Mandatory)][string]$CatalogDirectory,
    [Parameter(Mandatory)][string]$LibraryDirectory,
    [Parameter(Mandatory)][string]$MpqToolDll,
    [Parameter(Mandatory)][string]$CascLibDll
)
$ErrorActionPreference='Stop'
$pins=@{
    'Heroes.MpqTool'='0d15438f3b692537a037a55fdb82a536539a186aaf21f0a5239e74a1bc384a0f'
    'CascLib'='8be4b72776a3a4eca6708cc204860c51592c8f886224dd6ccbdec03b6fa82a11'
    'Heroes.LocaleText'='1389202f367769652d963280538475558517f191da4ba3e68519b10a1fc27212'
    'Testably.Abstractions.FileSystem.Interface'='478ef5ae4d958fb43372cd4cefd39089856ce97611bb1627c7b146669887a43d'
    'TestableIO.System.IO.Abstractions.Wrappers'='f8d2b73dfe1711b36bfa283fa83b62f760682cdb63dee37b4326a0cc42b90994'
    'U8XmlParser'='77f18acd6da0b799e73eb2f25fc1bfeb88d79a8d898063e2d33eb9068b87336d'
    'Heroes.XmlData'='4013071b5683ce8090096d84082879d34a30620ada741acc5841cb5bd89fa2ee'
}
foreach($name in @('Heroes.MpqTool','CascLib','Heroes.LocaleText','Testably.Abstractions.FileSystem.Interface','TestableIO.System.IO.Abstractions.Wrappers','U8XmlParser','Heroes.XmlData')){
    $path=switch($name){'Heroes.MpqTool'{$MpqToolDll}; 'CascLib'{$CascLibDll}; default{Join-Path $LibraryDirectory "$name.dll"}}
    if((Get-FileHash -LiteralPath $path).Hash -ne $pins[$name]){throw "Unexpected assembly $name"}
    $assembly=[Reflection.Assembly]::LoadFrom((Get-Item -LiteralPath $path).FullName)
}

if((Get-FileHash -LiteralPath $Manifest).Hash -ne '94882d2566c3339031bd04f4928a4eef160142ed78c16fa6c7defcc3c6165f7d'){throw 'Unexpected catalog manifest'}
function Read-EffectiveTree($path,$size,$hash){
$file=Get-Item -LiteralPath $path
if($file.Length -ne $size -or (Get-FileHash -LiteralPath $file.FullName).Hash -ne $hash){throw 'Wrong map'}
$flags=[Reflection.BindingFlags]'Public,NonPublic,Instance'
$lt=$assembly.GetType('Heroes.XmlData.HeroesXmlLoader',$true)
$mt=$assembly.GetType('Heroes.XmlData.StormMods.StormModType',$true)
$normal=[Enum]::Parse($mt,'Normal')
$sourceType=$assembly.GetType('Heroes.XmlData.Source.IFileHeroesSource',$true)
$loader=$lt.GetConstructor($flags,$null,[type[]]@([string]),$null).Invoke([object[]]@($file.DirectoryName))
$source=$lt.GetField('_heroesSource',$flags).GetValue($loader)
$source.StormStorage.AddBaseElementTypes($normal,'Hero','CHero')
$origin=[Heroes.XmlData.StormData.StormPath]::new()
$origin.StormModName='stock'
$origin.StormModPath='stock'
$original=Get-Content -LiteralPath $Manifest -Raw | ConvertFrom-Json -AsHashtable
$names=foreach($key in $original.Keys | Where-Object {$_ -like '*/gamedata/heroes/*'}){
    $path=Join-Path $CatalogDirectory $key
    if((Get-FileHash -LiteralPath $path).Hash -ne $original[$key]['98785']['sha256']){throw "Wrong catalog $key"}
    $origin.Path=$key
    $xml=[Xml.Linq.XElement]::Load((Get-Item -LiteralPath $path).FullName)
    foreach($entry in $xml.Elements('CHero') | Where-Object {$null -ne $_.Element('TalentTreeArray')}){
        $source.StormStorage.AddElement($normal,[Xml.Linq.XElement]::new($entry),$origin)
        $entry.Attribute('id').Value
    }
}
$ctor=$assembly.GetType('Heroes.XmlData.StormMods.FileMpqStormMod',$true).GetConstructor($flags,$null,[type[]]@($sourceType,[string],[string],$mt),$null)
$mod=$ctor.Invoke([object[]]@($source,'fixture',$file.Name,[Enum]::Parse($mt,'Map')))
$null=$mod.LoadStormData()
$source.StormStorage.AddModStorage($mod.StormModStorage)
if($names.Count -ne 8){throw 'Missing hero'}

$all=[ordered]@{}
foreach($hero in $names | Sort-Object -CaseSensitive){
    $tree=$loader.HeroesData.GetStormElement('Hero',$hero).ToXElement()
    $body=[Xml.Linq.XElement]::new($tree)
    foreach($child in @($body.Elements('TalentTreeArray'))){$child.Remove()}
    $all["$hero/@"]=$body.ToString([Xml.Linq.SaveOptions]::DisableFormatting)
    $i=0
    foreach($row in $tree.Elements('TalentTreeArray')){
        $index=$row.Attribute('index').Value
        if($index -cne [string]$i){throw 'Non-contiguous resolved selector'}
        $requisites=@($row.Elements('PrerequisiteTalentArray') | ForEach-Object {$_.Attribute('value').Value})
        $fields=@(foreach($name in @('Tier','Column','Talent')){$row.Element($name).Attribute('value').Value})
        $all["$hero/$i"]=@{
            line=(@("Hero$hero",$index)+$fields+@($requisites -join ',')) -join '|'
            serialized=$row.ToString([Xml.Linq.SaveOptions]::DisableFormatting)
        }
        $i++
    }
}
return $all
}
$parentHash='023f1d4e5eb7c9809a374a50b12469aff006e968b6db660d51adad02b0b618fd'
$targetHash='377ea28789362dc80c1a03023927321cc72934909170a1992a1d7c02111674d1'
$left=Read-EffectiveTree $ParentMap 2219548 $parentHash
$right=Read-EffectiveTree $CandidateMap 2220850 $targetHash
if($left.Count -ne 184 -or $right.Count -ne $left.Count){throw 'Wrong number of heroes or rows'}
$names=@('Abathur','Anubarak','Barbarian','FaerieDragon','Greymane','Kaelthas','Nova','Tyrande')
$report=@()
$moved=0
$orderedBefore=0
function Payload($row){
    $e=[Xml.Linq.XElement]::Parse($row.serialized)
    $e.Attribute('index').Remove()
    $e.ToString([Xml.Linq.SaveOptions]::DisableFormatting)
}
foreach($hero in $names){
    if($null -eq $left["$hero/@"] -or $left["$hero/@"] -cne $right["$hero/@"]){throw "Changed non-tree hero fields $hero"}
    $available=@{}
    $last=0
    $sorted=$true
    $count=0
    while($left.Contains("$hero/$count")){
        $a=$left["$hero/$count"]
        $fields=$a.line.Split('|')
        $c=10*[int]$fields[2]+[int]$fields[3]
        if($c -le $last){$sorted=$false}
        if($available.ContainsKey($c)){throw "Repeated parent coordinate $hero/$c"}
        $available[$c]=@{selector=$count;payload=(Payload $a)}
        $last=$c
        $count++
    }
    if($sorted){$orderedBefore++}
    $last=0
    $moves=0
    for($i=0;$i -lt $count;$i++){
        $b=$right["$hero/$i"]
        $fields=$b.line.Split('|')
        $c=10*[int]$fields[2]+[int]$fields[3]
        if($c -le $last -or !$available.ContainsKey($c) -or $available[$c].payload -cne (Payload $b)){
            throw "Duplicate, reordered or altered candidate row at $hero/$i"
        }
        if($available[$c].selector -ne $i){$moves++}
        $last=$c
        $available.Remove($c)
    }
    if($available.Count -ne 0){throw "Missing candidate choices $hero"}
    $moved+=$moves
    $report+=[ordered]@{hero=$hero;cells=$count;parent_sorted=$sorted;candidate_sorted=$true;changed_selectors=$moves}
}
if($moved -ne 21 -or $orderedBefore -ne 6){throw 'Unexpected selector changes'}
function Digest($lines){
    $bytes=[Text.Encoding]::ASCII.GetBytes(($lines -join "`n")+"`n")
    [Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($bytes)).ToLowerInvariant()
}
$lines=@($right.Keys | Where-Object {$_ -notlike '*/@'} | ForEach-Object {$right[$_].line})
$byChoice=[string[]]@($lines | ForEach-Object {$_ -creplace '^([^|]+)\|[0-9]+\|','$1|'})
[Array]::Sort($byChoice,[StringComparer]::Ordinal)
[ordered]@{parent_sha256=$parentHash;map_sha256=$targetHash;map_bytes=2220850;reader_sha256=$pins['Heroes.XmlData'];
    heroes=$names.Count;cells=$lines.Count;resolved_tree_sha256=(Digest $lines);index_independent_tree_sha256=(Digest $byChoice);
    complete_row_payloads_preserved=176;non_tree_hero_records_preserved=8;changed_selectors=$moved;roster=$report;
    engine_verified=$false} | ConvertTo-Json -Depth 4
