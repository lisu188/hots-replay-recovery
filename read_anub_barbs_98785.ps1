param(
    [Parameter(Mandatory)][string]$ParentMap,
    [Parameter(Mandatory)][string]$CandidateMap,
    [Parameter(Mandatory)][string]$AnubarakCatalog,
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
$stockHash='dc93090a22364084ffdbdfe1186af51efa5bca6fa0bec9ee6b98705a753acd9f'
if((Get-FileHash -LiteralPath $AnubarakCatalog).Hash -ne $stockHash){throw 'Wrong stock catalog'}
$stock=[Xml.Linq.XElement]::Load((Get-Item -LiteralPath $AnubarakCatalog).FullName)
$flags=[Reflection.BindingFlags]'Public,NonPublic,Instance'
$lt=$assembly.GetType('Heroes.XmlData.HeroesXmlLoader',$true)
$mt=$assembly.GetType('Heroes.XmlData.StormMods.StormModType',$true)
$normal=[Enum]::Parse($mt,'Normal')
$sourceType=$assembly.GetType('Heroes.XmlData.Source.IFileHeroesSource',$true)
$loaderCtor=$lt.GetConstructor($flags,$null,[type[]]@([string]),$null)
$mapCtor=$assembly.GetType('Heroes.XmlData.StormMods.FileMpqStormMod',$true).GetConstructor($flags,$null,[type[]]@($sourceType,[string],[string],$mt),$null)
$q='AnubarakImpaleBedOfBarbs'
function Record($kind,$id){$loader.HeroesData.GetStormElement($kind,$id).ToXElement()}
function Attr($e,$field){$e.Element($field).Attribute('value').Value}
$cases=@(
    @{file=$ParentMap;sha='d05bf75cc5f3d636b3c25929f749a6e4375fa374c07743d54f567dc9d3cfa942';damage=21},
    @{file=$CandidateMap;sha='c35918857033c4746352e4b499d4595f5f4c5bba4f51b0c5f26dd91a857cd850';damage=26}
)
$expected=@{
    3=@('AnubarakMasteryBedOfBarbs',2,1,3,3)
    5=@('AnubarakMasteryUnderkingBurrowCharge',2,3,2,1)
    8=@('AnubarakMasteryLeechingScarabs',3,3,3,4)
}
$results=foreach($case in $cases){
    $file=Get-Item -LiteralPath $case.file
    if((Get-FileHash -LiteralPath $file.FullName).Hash -ne $case.sha){throw 'Unexpected map'}
    $loader=$loaderCtor.Invoke([object[]]@($file.DirectoryName))
    $source=$lt.GetField('_heroesSource',$flags).GetValue($loader)
    foreach($kind in @('Hero','Effect','Talent','Behavior','Abil')){$source.StormStorage.AddBaseElementTypes($normal,$kind,"C$kind")}
    $origin=[Heroes.XmlData.StormData.StormPath]::new()
    $origin.StormModName='stock'
    $origin.StormModPath='stock'
    $origin.Path='anubarakdata.xml'
    foreach($entry in $stock.Elements()){
        if($entry.Name.LocalName -cmatch '^C(Hero|Effect|Talent|Behavior|Abil)'){
            $source.StormStorage.AddElement($normal,[Xml.Linq.XElement]::new($entry),$origin)
        }
    }
    $mod=$mapCtor.Invoke([object[]]@($source,'fixture',$file.Name,[Enum]::Parse($mt,'Map')))
    $null=$mod.LoadStormData()
    $source.StormStorage.AddModStorage($mod.StormModStorage)
    $owner=Record 'Hero' 'Anubarak'
    $tree=@($owner.Elements('TalentTreeArray'))
    if($tree.Count -ne 21){throw 'Wrong number of tree rows'}
    $columns=@{}
    $serialized=for($i=0;$i -lt $tree.Count;$i++){
        $e=[Xml.Linq.XElement]::new($tree[$i])
        $tier=[int](Attr $e 'Tier')
        $col=[int](Attr $e 'Column')
        $columns[$tier]=@($columns[$tier] | Where-Object {$_}) + $col
        if($expected.ContainsKey($i)){
            $target=$expected[$i]
            $j=if($case.damage -eq 21){1}else{3}
            if((Attr $e 'Talent') -cne $target[0] -or $tier -ne $target[$j] -or $col -ne $target[$j+1]){throw "Wrong tree position $i"}
            $e.Element('Tier').Remove()
            $e.Element('Column').Remove()
        }
        $e.ToString([Xml.Linq.SaveOptions]::DisableFormatting)
    }
    foreach($tier in 1..7){
        $ordered=@($columns[$tier] | Sort-Object)
        if(($ordered -join ',') -cne ((1..$ordered.Count) -join ',')){throw "Gap or duplicate at tier $tier"}
    }
    if($case.damage -eq 21){$prior=$serialized}
    elseif(($prior -join "`n") -cne ($serialized -join "`n")){throw 'Talent, selector, prerequisite or unrelated cell changed'}
    $damage=$q+'PeriodicDamage'
    $number=Attr (Record 'Effect' $damage) 'Amount'
    $scale=@($owner.Elements('LevelScalingArray') | Where-Object {$null -ne $_.Element('Ability') -and (Attr $_ 'Ability') -ceq 'AnubarakImpale'} |
        ForEach-Object {$_.Elements('Modifications')} | Where-Object {(Attr $_ 'Entry') -ceq $damage})
    if($number -ne $case.damage -or $scale.Count -ne 1 -or (Attr $scale[0] 'Field') -cne 'Amount' -or
       (Attr $scale[0] 'Catalog') -cne 'Effect' -or [decimal](Attr $scale[0] 'Value') -ne [decimal]0.04){throw 'Wrong damage or scaling'}
    $slow=Record 'Behavior' ($q+'Slow')
    $pulse=Record 'Effect' ($q+'CreatePersistent')
    $dot=Record 'Behavior' ($q+'DoT')
    $ability=Record 'Abil' 'AnubarakImpale'
    $talent=Record 'Talent' 'AnubarakMasteryBedOfBarbs'
    $impale='AnubarakImpale'
    $set=Record 'Effect' ($impale+'SetPersistents')
    $model=Record 'Effect' ($impale+'ModelPersistent')
    $dummy=Record 'Effect' ($impale+'DummyModelSet')
    $delay=Record 'Effect' ($q+'PersistentDelay')
    $search=Record 'Effect' ($q+'SearchArea')
    $switch=Record 'Effect' ($impale+'BedofBarbsMasteryTargetSwitch')
    $apply=Record 'Effect' ($q+'ApplySet')
    $dotApply=Record 'Effect' ($q+'ApplyDoT')
    $gate=@($talent.Element('AbilityModificationArray').Elements('Modifications') | Where-Object {
        (Attr $_ 'Entry') -ceq ($q+'PersistentDelay') -and (Attr $_ 'Field') -ceq 'Chance'
    })
    if((Attr $ability 'Effect') -cne ($impale+'SetPersistents') -or
       @($set.Elements('EffectArray') | Where-Object {$_.Attribute('value').Value -ceq ($impale+'ModelPersistent')}).Count -ne 1 -or
       (Attr $model 'PeriodicEffectArray') -cne ($impale+'DummyModelSet') -or
       (Attr $dummy 'EffectArray') -cne ($q+'PersistentDelay') -or (Attr $delay 'Chance') -ne '0' -or
       $gate.Count -ne 1 -or (Attr $gate[0] 'Catalog') -cne 'Effect' -or
       (Attr $gate[0] 'Type') -cne 'FlatModification' -or [decimal](Attr $gate[0] 'Value') -ne 1 -or
       (Attr $delay 'InitialEffect') -cne ($q+'CreatePersistent') -or
       (Attr $search.Element('AreaArray') 'Effect') -cne ($impale+'BedofBarbsMasteryTargetSwitch') -or
       (Attr $switch.Element('CaseArray') 'Validator') -cne 'IsStructureTarget' -or
       (Attr $switch 'CaseDefault') -cne ($q+'ApplySet') -or
       @($apply.Elements('EffectArray') | Where-Object {$_.Attribute('value').Value -ceq ($q+'ApplyDoT')}).Count -ne 1 -or
       (Attr $dotApply 'Behavior') -cne ($q+'DoT')){throw 'Wrong ability-to-damage route'}
    if($null -eq $ability -or (Attr $talent 'Abil') -cne 'AnubarakImpale' -or
       (Attr $slow.Element('Modification') 'UnifiedMoveSpeedFactor') -ne '-0.30' -or
       (Attr $pulse 'PeriodCount') -ne '28' -or (Attr $pulse 'PeriodicPeriodArray') -ne '0.125' -or
       (Attr $pulse 'PeriodicEffectArray') -cne ($q+'SearchArea') -or (Attr $dot 'Period') -ne '1' -or
       (Attr $dot 'InitialEffect') -cne $damage -or (Attr $dot 'PeriodicEffect') -cne $damage){throw 'Wrong resolved effect'}
    [ordered]@{map_sha256=$case.sha;talent_selectors=21;base_damage=[int]$number;damage_scale='0.04';
        resolved_nonstructure_ability_to_damage_route=$true;
        search_pulses=28;search_period_seconds='0.125';damage_period_seconds=1;slow='-0.30';
        level_four=@($tree | Where-Object {(Attr $_ 'Tier') -eq '2'} | Sort-Object {[int](Attr $_ 'Column')} | ForEach-Object {Attr $_ 'Talent'});
        level_seven=@($tree | Where-Object {(Attr $_ 'Tier') -eq '3'} | Sort-Object {[int](Attr $_ 'Column')} | ForEach-Object {Attr $_ 'Talent'})}
}
[ordered]@{reader_sha256=$pins['Heroes.XmlData'];stock_catalog_sha256=$stockHash;maps=@($results);
    preserved_talent_ids_selectors_and_prerequisites=21;engine_verified=$false} | ConvertTo-Json -Depth 4
