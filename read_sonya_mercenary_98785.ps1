param(
    [Parameter(Mandatory)][string]$ParentMap,
    [Parameter(Mandatory)][string]$CandidateMap,
    [Parameter(Mandatory)][string]$StockMembers,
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
$flags=[Reflection.BindingFlags]'Public,NonPublic,Instance'
$lt=$assembly.GetType('Heroes.XmlData.HeroesXmlLoader',$true)
$mt=$assembly.GetType('Heroes.XmlData.StormMods.StormModType',$true)
$normal=[Enum]::Parse($mt,'Normal')
$sourceType=$assembly.GetType('Heroes.XmlData.Source.IFileHeroesSource',$true)
$loaderCtor=$lt.GetConstructor($flags,$null,[type[]]@([string]),$null)
$mapCtor=$assembly.GetType('Heroes.XmlData.StormMods.FileMpqStormMod',$true).GetConstructor($flags,$null,[type[]]@($sourceType,[string],[string],$mt),$null)
$files=[ordered]@{
    'heroes/barbariandata/barbariandata.xml'='1e4bc827d905d70772f6e3cd06707b147fa2e8349e94ae9c659b6aa91a79444f'
    'talentdata.xml'='c4fa092892a390b98d8e9d3df361b0eb6f9b73d13b6ad6de5cfde3ba8d518918'
    'behaviordata.xml'='ad326522849b387aef954d3f1f80165d18d1fa0a6d212d29f07ec5b06daf6884'
    'effectdata.xml'='c248a15bcc5c6587a9dc8451bc9eebe754829e7a29518848987e5ef74df98160'
    'validatordata.xml'='6b489a399b643e3f3a5f622edacd6838a09f5e6e53bc8db8e4709404f3ae2b14'
}
$cases=@(
    @{path=$ParentMap;sha='b758f7822374fd0bf90ff46e7f13ecfbdc50dedcda38baf7aa7399aa031c2301';count=21},
    @{path=$CandidateMap;sha='1bf4d31a2e5994817c87ef15411cf40415673fa2dc4d66424bdf91b84d8f6af1';count=22}
)
function Record($kind,$id){$loader.HeroesData.GetStormElement($kind,$id).ToXElement()}
function Attr($e,$field){$e.Element($field).Attribute('value').Value}
$talent='GenericTalentMercenaryLord'
$carry='TalentMercenaryLordCarryBehavior'
$buff='TalentMercenaryLordDamageBuff'
$search='MercenaryLordPeriodicSearch'
$apply='MercenaryLordApplyDamageBuffBehavior'
$filter='TargetIsNotABossUnitOrMonsterMinorCombine'
$stocks=@{}
foreach($name in $files.Keys){
    $path=Join-Path $StockMembers ('mods/heroesdata.stormmod/base.stormdata/gamedata/'+$name)
    if((Get-FileHash -LiteralPath $path).Hash -ne $files[$name]){throw "Stock catalog differs $name"}
    $stocks[$name]=[Xml.Linq.XElement]::Load((Get-Item -LiteralPath $path).FullName)
}
$results=foreach($case in $cases){
    $file=Get-Item -LiteralPath $case.path
    if((Get-FileHash -LiteralPath $file.FullName).Hash -ne $case.sha){throw 'Map identity differs'}
    $loader=$loaderCtor.Invoke([object[]]@($file.DirectoryName))
    $source=$lt.GetField('_heroesSource',$flags).GetValue($loader)
    foreach($kind in @('Hero','Talent','Behavior','Effect','Validator')){$source.StormStorage.AddBaseElementTypes($normal,$kind,"C$kind")}
    foreach($name in $files.Keys){
        $origin=[Heroes.XmlData.StormData.StormPath]::new()
        $origin.StormModName='stock'
        $origin.StormModPath='stock'
        $origin.Path=$name
        foreach($entry in $stocks[$name].Elements()){
            if($entry.Name.LocalName -cmatch '^C(Hero|Talent|Behavior|Effect|Validator)'){
                $source.StormStorage.AddElement($normal,[Xml.Linq.XElement]::new($entry),$origin)
            }
        }
    }
    $mod=$mapCtor.Invoke([object[]]@($source,'fixture',$file.Name,[Enum]::Parse($mt,'Map')))
    $null=$mod.LoadStormData()
    $source.StormStorage.AddModStorage($mod.StormModStorage)
    $tree=@((Record 'Hero' 'Barbarian').Elements('TalentTreeArray'))
    if($tree.Count -ne $case.count){throw 'Different count'}
    $last=0
    $stable=for($i=0;$i -lt $tree.Count;$i++){
        $e=[Xml.Linq.XElement]::new($tree[$i])
        $coord=10*[int](Attr $e 'Tier')+[int](Attr $e 'Column')
        if($coord -le $last){throw 'Tree is out of tier and column order'}
        $last=$coord
        if((Attr $e 'Talent') -ceq $talent){
            if($case.count -ne 22 -or $i -ne 6 -or $coord -ne 24 -or @($e.Elements('PrerequisiteTalentArray')).Count){throw 'Wrong new cell'}
            continue
        }
        $e.Attribute('index').Remove()
        $e.ToString([Xml.Linq.SaveOptions]::DisableFormatting)
    }
    if($stable.Count -ne 21){throw 'Lost existing option'}
    if($case.count -eq 21){$prior=$stable}
    elseif(($prior -join "`n") -cne ($stable -join "`n")){throw 'Existing talent cell or a prerequisite changed'}
    $rank=(Record 'Talent' $talent).Element('RankArray')
    $carrier=Record 'Behavior' $carry
    $area=Record 'Effect' $search
    $extent=@($area.Elements('SearchFlags') | Where-Object {$_.Attribute('index').Value -ceq 'ExtendByUnitRadius'})
    $route=Record 'Effect' $apply
    $target=Record 'Validator' $filter
    $boost=Record 'Behavior' $buff
    if($extent.Count -ne 1 -or $extent[0].Attribute('value').Value -ne '1' -or (Attr $rank 'BehaviorArray') -cne $carry -or (Attr $carrier 'PeriodicEffect') -cne $search -or
       (Attr $carrier 'Period') -ne '0.5' -or (Attr $carrier 'DisableValidatorArray') -cne 'TargetNotUsingVehicle' -or
       (Attr $area 'SearchFilters') -cne 'Merc;Neutral,Enemy,ImmuneToFriendlyAbilities,Missile,Stasis,Hidden,Summoned' -or
       (Attr $area.Element('AreaArray') 'Radius') -ne '9' -or (Attr $area.Element('AreaArray') 'Effect') -cne $apply -or
       (Attr $route 'ValidatorArray') -cne $filter -or (Attr $route 'Behavior') -cne $buff -or
       (Attr $target 'Type') -cne 'And' -or (Attr $boost 'Duration') -ne '2'){throw 'Mercenary effect chain differs'}
    $tests=@($target.Elements('CombineArray') | ForEach-Object {$_.Attribute('value').Value})
    $bCheck=Record 'Validator' 'TargetIsNotABossUnitCombine'
    $noBoss=@($bCheck.Elements('CombineArray') | ForEach-Object {$_.Attribute('value').Value})
    $bossTypes=@('JungleGraveGolemDefender','JungleGraveGolemLaner','UnderworldBoss','UnderworldSummonedBoss')
    if(($tests -join '|') -cne 'TargetIsNotABossUnitCombine|TargetIsNotAMonster' -or (Attr $bCheck 'Type') -cne 'And' -or
       $noBoss.Count -ne 4 -or (Attr (Record 'Validator' 'TargetIsNotAMonster') 'Filters') -cne '-;MapCreature'){
       throw 'Target exclusions differ'
    }
    for($i=0;$i -lt 4;$i++){
        $reject=Record 'Validator' $noBoss[$i]
        if((Attr $reject 'Find') -ne '0' -or (Attr $reject 'Value') -cne $bossTypes[$i]){throw 'Different boss exclusion'}
    }
    $bonus=@($boost.Element('Modification').Elements('DamageDealtFraction') | ForEach-Object {
        $_.Attribute('index').Value+'='+$_.Attribute('value').Value
    })
    $protection=@(foreach($a in $carrier.Element('ArmorModification').Elements('ArmorSet')){
        foreach($m in $a.Elements('ArmorMitigationTable')){
            $a.Attribute('index').Value+'/'+$m.Attribute('index').Value+'='+$m.Attribute('value').Value
        }
    })
    if(($bonus -join '|') -cne 'Splash=0.5|Basic=0.5|Ability=0.5' -or
       ($protection -join '|') -cne 'Merc/Basic=50|Merc/Ability=50|Minion/Basic=50|Minion/Ability=50'){throw 'Damage entries differ'}
    [ordered]@{map_sha256=$case.sha;tree_length=$tree.Count;unchanged_options=21;
        aura_period='0.5';radius=9;extend_by_unit_radius=$true;buff_seconds=2;outgoing=$bonus;armor=$protection;excluded_boss_units=$bossTypes}
}
[ordered]@{reader_sha256=$pins['Heroes.XmlData'];stock_catalogs=$files;maps=@($results);target_simulation_verified=$false} | ConvertTo-Json -Depth 5
