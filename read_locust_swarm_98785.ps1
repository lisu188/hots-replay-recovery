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
$q='AnubarakLocustSwarm'
function Record($kind,$id){$loader.HeroesData.GetStormElement($kind,$id).ToXElement()}
function Attr($e,$field){$e.Element($field).Attribute('value').Value}
$cases=@(
    @{file=$ParentMap;sha='1bf4d31a2e5994817c87ef15411cf40415673fa2dc4d66424bdf91b84d8f6af1';hit=68;heal=24;mana=75},
    @{file=$CandidateMap;sha='023f1d4e5eb7c9809a374a50b12469aff006e968b6db660d51adad02b0b618fd';hit=66;heal=18;mana=100}
)
$results=foreach($case in $cases){
    $file=Get-Item -LiteralPath $case.file
    if((Get-FileHash -LiteralPath $file.FullName).Hash -ne $case.sha){throw 'Unexpected map'}
    $loader=$loaderCtor.Invoke([object[]]@($file.DirectoryName))
    $source=$lt.GetField('_heroesSource',$flags).GetValue($loader)
    foreach($kind in @('Hero','Effect','Talent','Behavior','Abil','Button')){$source.StormStorage.AddBaseElementTypes($normal,$kind,"C$kind")}
    $origin=[Heroes.XmlData.StormData.StormPath]::new()
    $origin.StormModName='stock'
    $origin.StormModPath='stock'
    $origin.Path='anubarakdata.xml'
    foreach($entry in $stock.Elements()){
        if($entry.Name.LocalName -cmatch '^C(Hero|Effect|Talent|Behavior|Abil|Button)'){
            $source.StormStorage.AddElement($normal,[Xml.Linq.XElement]::new($entry),$origin)
        }
    }
    $mod=$mapCtor.Invoke([object[]]@($source,'fixture',$file.Name,[Enum]::Parse($mt,'Map')))
    $null=$mod.LoadStormData()
    $source.StormStorage.AddModStorage($mod.StormModStorage)
    $hero=Record 'Hero' 'Anubarak'
    $cell=@($hero.Elements('TalentTreeArray'))[9]
    $talent=Record 'Talent' $q
    $face=Record 'Button' $q
    $ability=Record 'Abil' $q
    $cost=$ability.Element('Cost')
    $vital=@($cost.Elements('Vital') | Where-Object {$_.Attribute('index').Value -ceq 'Energy'})
    if((Attr $cell 'Talent') -cne $q -or (Attr $cell 'Tier') -ne '4' -or
       (Attr $cell 'Column') -ne '1' -or (Attr $talent 'Abil') -cne $q -or
       (Attr $talent 'Face') -cne $q -or (Attr $talent.Element('RankArray') 'BehaviorArray') -cne 'Ultimate1Unlocked' -or
       (Attr $face 'Icon') -cne 'Assets\Textures\storm_ui_icon_Anubarak_LocustSwarm.dds' -or
       (Attr $cost.Element('Cooldown') 'TimeUse') -ne '100' -or $vital.Count -ne 1 -or
       [int]$vital[0].Attribute('value').Value -ne $case.mana){throw 'Different acquisition, button or cast cost'}
    $persistent=Record 'Effect' ($q+'CreatePersistent')
    $search=Record 'Effect' ($q+'Search')
    $missile=Record 'Effect' ($q+'LaunchMissile')
    $impact=Record 'Effect' ($q+'ImpactSet')
    $types=@($impact.Elements('EffectArray') | ForEach-Object {$_.Attribute('value').Value})
    $damage=Record 'Effect' ($q+'Damage')
    $heal=Record 'Effect' ($q+'Heal')
    $active=Record 'Behavior' ($q+'Active')
    if((Attr $ability 'Effect') -cne ($q+'CreatePersistent') -or
       (Attr $persistent 'PeriodicEffectArray') -cne ($q+'Search') -or
       (Attr $persistent 'PeriodicPeriodArray') -ne '1' -or (Attr $persistent 'PeriodCount') -ne '6' -or
       (Attr $active 'Duration') -ne '6' -or (Attr $search.Element('AreaArray') 'Effect') -cne ($q+'LaunchMissile') -or
       (Attr $missile 'ImpactEffect') -cne ($q+'ImpactSet') -or ($types -join ',') -cne ($q+'Heal,'+$q+'Damage') -or
       (Attr $impact 'ValidatorArray') -cne 'TargetNotDead' -or
       (Attr $damage 'ImpactLocation') -cne 'TargetUnit' -or (Attr $heal 'ImpactUnit') -cne 'Caster' -or
       [int](Attr $damage 'Amount') -ne $case.hit -or [int](Attr $heal 'RechargeVitalRate') -ne $case.heal){
        throw 'Different attack or healing route'
    }
    $scales=@($hero.Elements('LevelScalingArray') | Where-Object {
        $null -ne $_.Element('Ability') -and (Attr $_ 'Ability') -ceq $q} |
        ForEach-Object {$_.Elements('Modifications')} | Where-Object {
            ((Attr $_ 'Entry') -ceq ($q+'Damage') -and (Attr $_ 'Field') -ceq 'Amount') -or
            ((Attr $_ 'Entry') -ceq ($q+'Heal') -and (Attr $_ 'Field') -ceq 'RechargeVitalRate')
        })
    if($scales.Count -ne 2 -or @($scales | Where-Object {(Attr $_ 'Catalog') -cne 'Effect' -or
        [decimal](Attr $_ 'Value') -ne [decimal]0.04}).Count -ne 0){throw 'Wrong damage or heal scaling'}
    [ordered]@{map_sha256=$case.sha;selector=9;tier=4;column=1;damage_to_target=$case.hit;
        healing_to_caster=$case.heal;mana=$case.mana;cooldown_seconds=100;level_scaling='0.04';
        periodic_search_count=6;interval_seconds=1;active_duration_seconds=6}
}
[ordered]@{reader_sha256=$pins['Heroes.XmlData'];maps=@($results);engine_verified=$false} | ConvertTo-Json -Depth 4
