param(
    [Parameter(Mandatory)][string]$Map,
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
$file=Get-Item -LiteralPath $Map
$digest=(Get-FileHash -LiteralPath $Map).Hash.ToLowerInvariant()
if($digest -ne '0aecf5c80bce7b34581e0ba4665cd5cbfb76910d9f7bd3f546ef253efa1e4d35'){throw 'Unexpected map'}
$flags=[Reflection.BindingFlags]'Public,NonPublic,Instance'
$lt=$assembly.GetType('Heroes.XmlData.HeroesXmlLoader',$true)
$loader=$lt.GetConstructor($flags,$null,[type[]]@([string]),$null).Invoke([object[]]@($file.DirectoryName))
$mt=$assembly.GetType('Heroes.XmlData.StormMods.StormModType',$true)
$normal=[Enum]::Parse($mt,'Normal')
$source=$lt.GetField('_heroesSource',$flags).GetValue($loader)
$types=@('Hero','Talent','Effect','Behavior','Validator','Abil')
foreach($kind in $types){$source.StormStorage.AddBaseElementTypes($normal,$kind,"C$kind")}
$inputs=@{genndata='9747189f1c71e3fa92b0ee8ab7f9ce582d208a46cfa8241da9ee16fdfe4046df'; abathurdata='757008e78542e0e291977695711a724b5811caba2a3328d66068f432dad2a9ea'}
foreach($id in $inputs.Keys){
    $xml=Join-Path $StockMembers "mods/heroesdata.stormmod/base.stormdata/gamedata/heroes/$id/$id.xml"
    if((Get-FileHash -LiteralPath $xml).Hash -ne $inputs[$id]){throw 'Wrong stock catalog'}
    $origin=[Heroes.XmlData.StormData.StormPath]::new()
    $origin.StormModName='stock'
    $origin.StormModPath='stock'
    $origin.Path="$id.xml"
    foreach($entry in [Xml.Linq.XElement]::Load((Get-Item -LiteralPath $xml).FullName).Elements()){
        if($types | Where-Object {$entry.Name.LocalName.StartsWith("C$_")}){
            $source.StormStorage.AddElement($normal,[Xml.Linq.XElement]::new($entry),$origin)
        }
    }
}
$sourceType=$assembly.GetType('Heroes.XmlData.Source.IFileHeroesSource',$true)
$ctor=$assembly.GetType('Heroes.XmlData.StormMods.FileMpqStormMod',$true).GetConstructor($flags,$null,[type[]]@($sourceType,[string],[string],$mt),$null)
$mod=$ctor.Invoke([object[]]@($source,'fixture',$file.Name,[Enum]::Parse($mt,'Map')))
$null=$mod.LoadStormData()
$source.StormStorage.AddModStorage($mod.StormModStorage)
function Record($kind,$id){$loader.HeroesData.GetStormElement($kind,$id).ToXElement()}
function Attr($e,$field){$e.Element($field).Attribute('value').Value}
$fixed='TEN41810GreymaneHeroicDisengageCooldown'
$calls=@{GreymaneGoForTheThroatCastSet=0; GreymaneGoForTheThroatFreeCastCastSet=1}
foreach($name in $calls.Keys){
    $effects=@((Record 'Effect' $name).Elements('EffectArray'))
    if($effects[$calls[$name]].Attribute('value').Value -cne $fixed){throw "Wrong active call $name"}
}
$entry=Record 'Effect' $fixed
$cost=$entry.Element('Cost')
if((Attr $entry 'ValidatorArray') -cne 'GreymaneNotInWorgenForm' -or (Attr $entry 'ImpactUnit') -cne 'Caster' -or
   (Attr $cost 'CooldownOperation') -cne 'Set' -or (Attr $cost 'CooldownTimeUse') -ne '5' -or
   (Attr $cost 'Abil') -cne 'GreymaneDisengage,Execute' -or $null -ne $cost.Element('Fraction')) {throw 'Cooldown path differs'}
$nest=@((Record 'Effect' 'ToxicNestSearchSet').Elements('EffectArray') | ForEach-Object {$_.Attribute('value').Value})
$expected=@('ToxicNestDamage','ToxicNestApplySlowBehavior','AbathurToxicNestApplyEnvenomedNestDamage','ToxicNestApplyVisionBehavior')
if (($nest -join '|') -cne ($expected -join '|')){throw "Unexpected nest impact list $nest"}
$tree=@((Record 'Hero' 'Abathur').Elements('TalentTreeArray'))
if((Attr $tree[1] 'Talent') -cne 'AbathurMasteryEnvenomedNestsToxicNest' -or (Attr $tree[1] 'Column') -ne '2'){throw 'Wrong opening choice'}
$dot=Record 'Behavior' 'AbathurToxicNestEnvenomedNest'
if((Attr $dot 'PeriodCount') -ne '3' -or (Attr $dot 'Duration') -ne '3' -or (Attr $dot 'Period') -ne '1' -or
   (Attr (Record 'Effect' 'ToxicNestDamage') 'Amount') -ne '153' -or
   (Attr (Record 'Effect' (Attr $dot 'PeriodicEffect')) 'Amount') -ne '38.25'){throw 'Wrong damage schedule'}
[ordered]@{candidate_sha256=$digest; reader_sha256=$pins['Heroes.XmlData']; verified_heroic_calls=2; cooldown_seconds=5;
    source_talent_index=3; target_talent_index=1; nest_impact_effects=$nest; base_poison_ticks=3;
    base_damage_per_tick=38.25; engine_verified=$false} | ConvertTo-Json -Depth 4
