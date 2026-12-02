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
$left=Read-EffectiveTree $ParentMap 2210550 'b099caf05554cc2ba8c28ca6e2fffb0c5bde7201a4eeaf7b9bbb802507bcce36'
$right=Read-EffectiveTree $CandidateMap 2211210 'd05bf75cc5f3d636b3c25929f749a6e4375fa374c07743d54f567dc9d3cfa942'
$expect=@{
    'Nova/17'=@('HeroNova|17|6|3|NovaMasteryLethalDecoy|NovaHeroicAbilityTripleTap','HeroNova|17|6|3|NovaMasteryLethalDecoy|')
    'Nova/18'=@('HeroNova|18|7|1|NovaMasteryFastReload|NovaHeroicAbilityPrecisionStrike','HeroNova|18|7|1|NovaMasteryFastReload|NovaHeroicAbilityTripleTap')
    'Nova/19'=@('HeroNova|19|7|2|NovaMasteryPrecisionBarrage|','HeroNova|19|7|2|NovaMasteryPrecisionBarrage|NovaHeroicAbilityPrecisionStrike')
}
if($left.Count -ne 173 -or $right.Count -ne $left.Count){throw 'Wrong number of effective rows'}
$visible=@()
$identical=0
foreach($key in $left.Keys){
    $a=$left[$key]; $b=$right[$key]
    if($null -eq $b){throw "Missing $key"}
    if(!$expect.ContainsKey($key)){
        if($a.serialized -cne $b.serialized){throw "Unrelated effective row changed: $key"}
        $identical++
    }else{
        if($a.line -cne $expect[$key][0] -or $b.line -cne $expect[$key][1]){throw "Incorrect requirement: $key ($($b.line))"}
        $elements=@($a,$b | ForEach-Object {
            $element=[Xml.Linq.XElement]::Parse($_.serialized)
            foreach($required in @($element.Elements('PrerequisiteTalentArray'))){
                if($required.Attribute('index').Value -ne '0'){throw "Unexpected prerequisite index $key"}
                $required.Remove()
            }
            $element.ToString([Xml.Linq.SaveOptions]::DisableFormatting)
        })
        if($elements.Length -ne 2 -or $elements[0] -cne $elements[1]){throw "Unrelated field changed in $key"}
        $visible+=[ordered]@{before=$a.line;after=$b.line}
    }
}
function Hash-Tree($data){
    $lines=foreach($row in $data.Values){$row.line}
    $bytes=[Text.Encoding]::ASCII.GetBytes(($lines -join "`n")+"`n")
    [Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($bytes)).ToLowerInvariant()
}
[ordered]@{reader_sha256=$pins['Heroes.XmlData'];heroes=8;cells=$right.Count;identical_complete_rows=$identical;
    parent_tree_sha256=(Hash-Tree $left);candidate_tree_sha256=(Hash-Tree $right);
    changed=$visible} | ConvertTo-Json -Depth 4
