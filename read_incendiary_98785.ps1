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
    @{file=$ParentMap;sha='d01ac4fa183303b9b91481b7cff0849d26c5051db589476e3d9622346261bdc2';patched=$false},
    @{file=$CandidateMap;sha='0c1f0de76f321c0b810531558c9b09bfe6d29f12b939e4e6bcb3254662f339ea';patched=$true}
)
$results=foreach($case in $cases){
    $file=Get-Item -LiteralPath $case.file
    if((Get-FileHash -LiteralPath $file.FullName).Hash -ne $case.sha){throw 'Unexpected map'}
    $loader=$loaderCtor.Invoke([object[]]@($file.DirectoryName))
    $source=$lt.GetField('_heroesSource',$flags).GetValue($loader)
    foreach($kind in @('Hero','Effect','Abil','Talent','Validator','Behavior')){$source.StormStorage.AddBaseElementTypes($normal,$kind,"C$kind")}
    $origin=[Heroes.XmlData.StormData.StormPath]::new()
    $origin.StormModName='stock'
    $origin.StormModPath='stock'
    $origin.Path='genndata.xml'
    foreach($entry in $stock.Elements()){
        if($entry.Name.LocalName -cmatch '^C(Hero|Effect|Abil|Talent|Validator|Behavior)'){
            $source.StormStorage.AddElement($normal,[Xml.Linq.XElement]::new($entry),$origin)
        }
    }
    $mod=$mapCtor.Invoke([object[]]@($source,'fixture',$file.Name,[Enum]::Parse($mt,'Map')))
    $null=$mod.LoadStormData()
    $source.StormStorage.AddModStorage($mod.StormModStorage)
    $tal=$q+'IncendiaryElixir'
    $talent=Record 'Talent' $tal
    $rank=$talent.Element('RankArray')
    $quest=$talent.Element('QuestData')
    $count=[int](Attr $quest 'TargetCount')
    $token=Attr $quest 'StackBehavior'
    $behavior=@($rank.Elements('BehaviorArray'))
    $mods=@($talent.Elements('AbilityModificationArray'))
    $gate=Record 'Validator' ($tal+'HasTalent')
    $direct=Record 'Effect' ($q+'Damage')
    $spread=Record 'Effect' ($q+'SpreadDamage')
    $bonus=@($direct.Elements('MultiplicativeModifierArray'))
    $primary=[int](Attr $direct 'Amount')
    $secondary=[int](Attr $spread 'Amount')
    $tree=@((Record 'Hero' 'Greymane').Elements('TalentTreeArray') | Where-Object {(Attr $_ 'Talent') -ceq $tal})
    if ($tree.Count -ne 1 -or $tree[0].Attribute('index').Value -ne '7' -or
        (Attr $tree[0] 'Tier') -ne '3' -or (Attr $tree[0] 'Column') -ne '2' -or
        (Attr $talent 'Face') -cne ($tal+'Talent') -or (Attr $talent 'Abil') -cne $q -or
        $null -eq $rank -or $primary -ne 59 -or $secondary -ne 177 -or
        @($spread.Elements('MultiplicativeModifierArray')).Count -ne 0 -or
        (Attr $gate 'WhichPlayer') -cne 'Caster' -or (Attr $gate 'Find') -ne '1' -or
        (Attr $gate 'Value') -cne $tal) {throw 'Wrong acquisition, caster validator or damage declarations'}
    $noHit=Record 'Effect' ($q+'ImpactDummy')
    $onMiss=@($noHit.Elements('EffectArray'))
    $projectile=Record 'Effect' ($q+'LaunchMissile')
    $tick=Record 'Effect' ($tal+'QuestIncrement')
    $cost=(Record 'Abil' $q).Element('Cost')
    if ((Attr $tick 'Chance') -ne '0' -or (Attr $tick 'ValidatorArray') -cne 'TargetIsHero' -or
        (Attr $cost.Element('Cooldown') 'TimeUse') -ne '8' -or
        (Attr $projectile 'ImpactEffect') -cne ($q+'ImpactDummy') -or $onMiss.Count -ne 1 -or
        $onMiss[0].Attribute('value').Value -cne 'StormSuicide') {throw 'Wrong quest gate, cost or miss endpoint'}
    if ($case.patched) {
        if ($count -ne 0 -or $token -cne '' -or $behavior.Count -ne 0 -or $mods.Count -ne 0 -or
            $bonus.Count -ne 1 -or $bonus[0].Attribute('index').Value -cne 'IncendiaryElixir' -or
            (Attr $bonus[0] 'Validator') -cne ($tal+'HasTalent') -or (Attr $bonus[0] 'Modifier') -ne '2') {
            throw 'Unexpected patched talent or multiplier'
        }
    } else {
        if ($count -ne 15 -or $token -cne ($tal+'QuestToken') -or $behavior.Count -ne 1 -or
            $behavior[0].Attribute('value').Value -cne $token -or $mods.Count -ne 1 -or
            @($mods[0].Elements('Modifications')).Count -ne 3 -or $bonus.Count -ne 0) {throw 'Unexpected original quest'}
    }
    [ordered]@{map_sha256=$case.sha;selector=7;tier=3;column=2;primary_base=$primary;spread_base=$secondary;
        direct_hit_caster_bonus_fraction=$(if($case.patched){2}else{0});quest_behavior=$token;quest_target_count=$count;
        rank_behaviors=$behavior.Count;purchase_modification_groups=$mods.Count;default_quest_increment_chance=0;
        base_cooldown=8;projectile_arrival_effect='StormSuicide'}
}
[ordered]@{reader_sha256=$pins['Heroes.XmlData'];stock_catalog_sha256=$stockHash;maps=@($results);
    verified_game_damage=$false;verified_miss_explosion=$false} | ConvertTo-Json -Depth 4
