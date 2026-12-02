param(
    [Parameter(Mandatory)][string]$Map,
    [Parameter(Mandatory)][string]$Manifest,
    [Parameter(Mandatory)][string]$CatalogDirectory,
    [Parameter(Mandatory)][string]$LibraryDirectory,
    [Parameter(Mandatory)][string]$MpqToolDll,
    [Parameter(Mandatory)][string]$CascLibDll,
    [string]$MapReceipt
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
$file=Get-Item -LiteralPath $Map
$mapHash=(Get-FileHash -LiteralPath $file.FullName).Hash.ToLowerInvariant()
if($MapReceipt){
    $receipt=Get-Content -LiteralPath $MapReceipt -Raw | ConvertFrom-Json
    if($mapHash -cne $receipt.candidate_sha256 -or $file.Length -ne $receipt.candidate_bytes){throw 'Map identity differs'}
}elseif($mapHash -cne 'd01ac4fa183303b9b91481b7cff0849d26c5051db589476e3d9622346261bdc2'){
    throw 'Supply the build receipt for this map'
}
if((Get-FileHash -LiteralPath $Manifest).Hash -ne '94882d2566c3339031bd04f4928a4eef160142ed78c16fa6c7defcc3c6165f7d'){throw 'Unexpected manifest'}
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
$lines=foreach($id in $names | Sort-Object -CaseSensitive){
    $tree=$loader.HeroesData.GetStormElement('Hero',$id).ToXElement()
    $i=0
    foreach($row in $tree.Elements('TalentTreeArray')){
        $values=foreach($key in @('Tier','Column','Talent')){$row.Element($key).Attribute('value').Value}
        $prereqs=@(foreach($child in $row.Elements('PrerequisiteTalentArray')){$child.Attribute('value').Value})
        (@("Hero$id",$i)+$values+@($prereqs -join ',')) -join '|'
        $i++
    }
}
$bytes=[Text.Encoding]::ASCII.GetBytes(($lines -join "`n")+"`n")
$digest=[Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($bytes)).ToLowerInvariant()
$byChoice=[string[]]@($lines | ForEach-Object {$_ -creplace '^([^|]+)\|[0-9]+\|','$1|'})
[Array]::Sort($byChoice,[StringComparer]::Ordinal)
$choiceBytes=[Text.Encoding]::ASCII.GetBytes(($byChoice -join "`n")+"`n")
$choiceHash=[Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($choiceBytes)).ToLowerInvariant()
$nova=@($lines | Where-Object {$_ -cmatch '^HeroNova\|(17|18|19)\|'})
[ordered]@{map_sha256=$mapHash;map_bytes=$file.Length;reader_sha256=$pins['Heroes.XmlData'];heroes=$names.Count;cells=$lines.Count;resolved_tree_sha256=$digest;index_independent_tree_sha256=$choiceHash;nova_rows=$nova} | ConvertTo-Json
