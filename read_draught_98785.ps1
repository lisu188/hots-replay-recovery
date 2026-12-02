param(
    [Parameter(Mandatory)][string]$ParentMap,
    [Parameter(Mandatory)][string]$CandidateMap,
    [Parameter(Mandatory)][string]$GreymaneCatalog,
    [Parameter(Mandatory)][string]$LibraryDirectory,
    [Parameter(Mandatory)][string]$MpqToolDll,
    [Parameter(Mandatory)][string]$CascLibDll
)
$ErrorActionPreference='Stop'
$pins=[ordered]@{
    'Heroes.MpqTool'='0d15438f3b692537a037a55fdb82a536539a186aaf21f0a5239e74a1bc384a0f'
    'CascLib'='8be4b72776a3a4eca6708cc204860c51592c8f886224dd6ccbdec03b6fa82a11'
    'Heroes.LocaleText'='1389202f367769652d963280538475558517f191da4ba3e68519b10a1fc27212'
    'Testably.Abstractions.FileSystem.Interface'='478ef5ae4d958fb43372cd4cefd39089856ce97611bb1627c7b146669887a43d'
    'TestableIO.System.IO.Abstractions.Wrappers'='f8d2b73dfe1711b36bfa283fa83b62f760682cdb63dee37b4326a0cc42b90994'
    'U8XmlParser'='77f18acd6da0b799e73eb2f25fc1bfeb88d79a8d898063e2d33eb9068b87336d'
    'Heroes.XmlData'='4013071b5683ce8090096d84082879d34a30620ada741acc5841cb5bd89fa2ee'
}
foreach($name in $pins.Keys){
    $path=switch($name){'Heroes.MpqTool'{$MpqToolDll}; 'CascLib'{$CascLibDll}; default{Join-Path $LibraryDirectory "$name.dll"}}
    if((Get-FileHash -LiteralPath $path).Hash -ne $pins[$name]){throw "Unexpected assembly $name"}
    $assembly=[Reflection.Assembly]::LoadFrom((Get-Item -LiteralPath $path).FullName)
}
$stockHash='9747189f1c71e3fa92b0ee8ab7f9ce582d208a46cfa8241da9ee16fdfe4046df'
if((Get-FileHash -LiteralPath $GreymaneCatalog).Hash -ne $stockHash){throw 'Wrong stock catalog'}
$stock=[Xml.Linq.XElement]::Load((Get-Item -LiteralPath $GreymaneCatalog).FullName)
$flags=[Reflection.BindingFlags]'Public,NonPublic,Instance'
$lt=$assembly.GetType('Heroes.XmlData.HeroesXmlLoader',$true)
$mt=$assembly.GetType('Heroes.XmlData.StormMods.StormModType',$true)
$normal=[Enum]::Parse($mt,'Normal')
$sourceType=$assembly.GetType('Heroes.XmlData.Source.IFileHeroesSource',$true)
$loaderCtor=$lt.GetConstructor($flags,$null,[type[]]@([string]),$null)
$mapCtor=$assembly.GetType('Heroes.XmlData.StormMods.FileMpqStormMod',$true).GetConstructor($flags,$null,[type[]]@($sourceType,[string],[string],$mt),$null)
$q='GreymaneGilneanCocktail'
function Record($kind,$id){$loader.HeroesData.GetStormElement($kind,$id).ToXElement()}
function Attr($e,$field){$e.Element($field).Attribute('value').Value}
$cases=@(
    @{file=$ParentMap;sha='0c1f0de76f321c0b810531558c9b09bfe6d29f12b939e4e6bcb3254662f339ea';count=21},
    @{file=$CandidateMap;sha='b099caf05554cc2ba8c28ca6e2fffb0c5bde7201a4eeaf7b9bbb802507bcce36';count=22}
)
$results=foreach($case in $cases){
    $file=Get-Item -LiteralPath $case.file
    if((Get-FileHash -LiteralPath $file.FullName).Hash -ne $case.sha){throw 'Unexpected map'}
    $loader=$loaderCtor.Invoke([object[]]@($file.DirectoryName))
    $source=$lt.GetField('_heroesSource',$flags).GetValue($loader)
    foreach($kind in @('Hero','Effect','Talent','Validator')){$source.StormStorage.AddBaseElementTypes($normal,$kind,"C$kind")}
    $origin=[Heroes.XmlData.StormData.StormPath]::new()
    $origin.StormModName='stock'
    $origin.StormModPath='stock'
    $origin.Path='genndata.xml'
    foreach($entry in $stock.Elements()){
        if($entry.Name.LocalName -cmatch '^C(Hero|Effect|Talent|Validator)'){
            $source.StormStorage.AddElement($normal,[Xml.Linq.XElement]::new($entry),$origin)
        }
    }
    $mod=$mapCtor.Invoke([object[]]@($source,'fixture',$file.Name,[Enum]::Parse($mt,'Map')))
    $null=$mod.LoadStormData()
    $source.StormStorage.AddModStorage($mod.StormModStorage)
    $baseTree=@(($stock.Elements('CHero') | Where-Object {$_.Attribute('id').Value -ceq 'Greymane'}).Elements('TalentTreeArray'))
    $resolved=@((Record 'Hero' 'Greymane').Elements('TalentTreeArray'))
    if($baseTree.Count -ne 21 -or $resolved.Count -ne $case.count){throw 'Different talent tree length'}
    for($i=0;$i -lt $baseTree.Count;$i++){
        foreach($key in @('Talent','Tier','Column')){
            if((Attr $resolved[$i] $key) -cne $baseTree[$i].Attribute($key).Value){throw "Different original row $i $key"}
        }
    }
    $rowXml=@($resolved | Select-Object -First 21 | ForEach-Object {$_.ToString([Xml.Linq.SaveOptions]::DisableFormatting)})
    if($case.count -eq 21){
        $stockRowXml=$rowXml
    }elseif(($stockRowXml -join "`n") -cne ($rowXml -join "`n")){
        throw 'Prior entries or prerequisites changed'
    }
    $talent=$q+'DraughtOverflow'
    if($resolved.Count -eq 22){
        $new=$resolved[21]
        if((Attr $new 'Talent') -cne $talent -or (Attr $new 'Tier') -ne '2' -or
           (Attr $new 'Column') -ne '4' -or @($new.Elements('PrerequisiteTalentArray')).Count -ne 0){
            throw 'Unexpected Draught selector'
        }
    }
    $retained=Record 'Talent' $talent
    $mods=@($retained.Element('AbilityModificationArray').Elements('Modifications'))
    $area=(Record 'Effect' ($q+'SpreadSearchArea')).Element('AreaArray')
    $persistent=Record 'Effect' ($q+'ImpactSearchPersistent')
    $owner=Record 'Validator' 'GreymaneHasGilneanCocktailDraughtOverflow'
    if((Attr $retained 'Abil') -cne $q -or $mods.Count -ne 6 -or
       (Attr $area 'Radius') -ne '1.5' -or (Attr $area 'RadiusBonus') -ne '1.125' -or
       (Attr $area 'Arc') -ne '64.995' -or (Attr $persistent 'PeriodCount') -ne '5' -or
       (Attr $owner 'Value') -cne $talent -or (Attr $owner 'Find') -ne '1'){throw 'Retained catalog differs'}
    [ordered]@{map_sha256=$case.sha;verified_tree_rows=$resolved.Count;preserved_existing_rows=$baseTree.Count;
        tier_two=@($resolved | Where-Object {(Attr $_ 'Tier') -eq '2'} | ForEach-Object {Attr $_ 'Talent'});
        draught_modification_count=$mods.Count}
}
[ordered]@{reader_sha256=$pins['Heroes.XmlData'];stock_catalog_sha256=$stockHash;maps=@($results);
    historical_geometry_verified=$false;engine_verified=$false} | ConvertTo-Json -Depth 4
