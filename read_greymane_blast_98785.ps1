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
    @{file=$ParentMap;sha='377ea28789362dc80c1a03023927321cc72934909170a1992a1d7c02111674d1';count=22},
    @{file=$CandidateMap;sha='7c9765847c1bbeacf6e2a4ec5591edfb4e064edb7c7b70c93191bbde48a64e79';count=23}
)
$talent=$q+'ConcentratedBlast'
$face=$talent+'Talent'
$owner='TEN41810GreymaneOwnsConcentratedBlast'
$active='GreymaneInnerBeastCasterHasBuff'
$combine='TEN41810GreymaneConcentratedBlastActive'
$results=foreach($case in $cases){
    $file=Get-Item -LiteralPath $case.file
    if((Get-FileHash -LiteralPath $file.FullName).Hash -ne $case.sha){throw 'Unexpected map'}
    $loader=$loaderCtor.Invoke([object[]]@($file.DirectoryName))
    $source=$lt.GetField('_heroesSource',$flags).GetValue($loader)
    foreach($kind in @('Hero','Effect','Abil','Behavior','Talent','Validator','Button')){$source.StormStorage.AddBaseElementTypes($normal,$kind,"C$kind")}
    $origin=[Heroes.XmlData.StormData.StormPath]::new()
    $origin.StormModName='stock'
    $origin.StormModPath='stock'
    $origin.Path='genndata.xml'
    foreach($entry in $stock.Elements()){
        if($entry.Name.LocalName -cmatch '^C(Hero|Effect|Abil|Behavior|Talent|Validator|Button)'){
            $source.StormStorage.AddElement($normal,[Xml.Linq.XElement]::new($entry),$origin)
        }
    }
    $mod=$mapCtor.Invoke([object[]]@($source,'fixture',$file.Name,[Enum]::Parse($mt,'Map')))
    $null=$mod.LoadStormData()
    $source.StormStorage.AddModStorage($mod.StormModStorage)
    $tree=@((Record 'Hero' 'Greymane').Elements('TalentTreeArray'))
    if($tree.Count -ne $case.count){throw 'Wrong choice count'}
    $last=0
    $stable=for($i=0;$i -lt $tree.Count;$i++){
        $e=[Xml.Linq.XElement]::new($tree[$i])
        $tier=[int](Attr $e 'Tier')
        $col=[int](Attr $e 'Column')
        $coord=$tier*10+$col
        if($coord -le $last){throw 'Out of order'}
        $last=$coord
        if((Attr $e 'Talent') -ceq $talent){
            if($i -ne 15 -or $tier -ne 6 -or $col -ne 1 -or $case.count -ne 23 -or @($e.Elements('PrerequisiteTalentArray')).Count){throw 'Wrong new row'}
            continue
        }
        if($tier -eq 6 -and $case.count -eq 22){$e.Element('Column').Attribute('value').Value=[string]($col+1)}
        $e.Attribute('index').Remove()
        $e.ToString([Xml.Linq.SaveOptions]::DisableFormatting)
    }
    if($stable.Count -ne 22){throw 'Missing parent option'}
    if($case.count -eq 22){$prior=$stable}
    elseif(($prior -join "`n") -cne ($stable -join "`n")){throw 'An unrelated option, tree field or prerequisite changed'}
    $inn=Record 'Validator' $active
    $use=Record 'Abil' 'GreymaneInnerBeast'
    $apply=Record 'Effect' 'GreymaneInnerBeastApplyBehavior'
    $cast=Record 'Effect' (Attr $use 'Effect')
    $caster=@($cast.Elements('EffectArray') | Where-Object {$_.Attribute('value').Value -ceq 'GreymaneInnerBeastApplyBehavior'})
    if((Attr $inn 'WhichUnit') -cne 'Caster' -or (Attr $inn 'Behavior') -cne 'GreymaneInnerBeast' -or
       (Attr $inn 'Value') -ne '1' -or (Attr $apply 'Behavior') -cne 'GreymaneInnerBeast' -or $caster.Count -ne 1 -or
       (Attr $apply 'WhichUnit') -cne 'Caster'){throw 'Different caster active-buff route'}
    if($case.count -eq 23){
        $added=Record 'Talent' $talent
        $view=Record 'Button' $face
        $owns=Record 'Validator' $owner
        $both=Record 'Validator' $combine
        $gates=@($both.Elements('CombineArray') | ForEach-Object {$_.Attribute('value').Value})
        if((Attr $added 'Face') -cne $face -or (Attr $added 'Abil') -cne $q -or (Attr $view 'Icon') -cne 'Assets\Textures\storm_ui_icon_Greymane_QAttack.dds' -or
           (Attr $view 'Name') -cne ("Button/Name/"+$face) -or (Attr $view 'Tooltip') -cne ("Button/Tooltip/"+$face) -or
           (Attr $owns 'WhichPlayer') -cne 'Caster' -or (Attr $owns 'Find') -ne '1' -or
           (Attr $owns 'Value') -cne $talent -or (Attr $both 'Type') -cne 'And' -or ($gates -join '|') -cne ($owner+'|'+$active)){
             throw 'Incorrect visible talent identity or damage conditions'
        }
    }
    $counts=@()
    foreach($suffix in @('Damage','SpreadDamage')){
        $effect=Record 'Effect' ($q+$suffix)
        $base=if($suffix -ceq 'Damage'){59}else{177}
        if((Attr $effect 'Amount') -ne $base){throw 'Different initial base damage'}
        $mods=@($effect.Elements('MultiplicativeModifierArray'))
        $inc=@($mods|Where-Object {$_.Attribute('index').Value -ceq 'IncendiaryElixir'})
        $blast=@($mods|Where-Object {$_.Attribute('index').Value -ceq 'ConcentratedBlast'})
        if($suffix -ceq 'Damage'){
            if($inc.Count -ne 1 -or (Attr $inc[0] 'Validator') -cne ($q+'IncendiaryElixirHasTalent') -or (Attr $inc[0] 'Modifier') -ne '2'){throw 'Changed Incendiary Elixir'}
        }elseif($inc.Count -ne 0 -or (Attr $effect 'ValidatorArray') -cne 'noMarkers'){throw 'Changed spread validation'}
        if($case.count -eq 23){
            if($blast.Count -ne 1 -or (Attr $blast[0] 'Validator') -cne $combine -or [decimal](Attr $blast[0] 'Modifier') -ne [decimal]0.8){throw 'Incorrect qualified 80 percent damage modifier'}
        }elseif($blast.Count){throw 'Unexpected modifier in parent'}
        if($mods.Count -ne $blast.Count+$inc.Count){throw 'Unassessed existing damage modifier'}
        $counts+=$blast.Count
    }
    [ordered]@{map_sha256=$case.sha;tree_length=$tree.Count;prior_choices=22;blast_modifiers_per_damage_effect=$counts;
        base_direct=59;base_spread=177;incendiary_direct_bonus_fraction=2}
}
[ordered]@{reader_sha256=$pins['Heroes.XmlData'];stock_catalog_sha256=$stockHash;maps=@($results);
    modifier_conditions=@('caster owns historical talent','caster has active Inner Beast');
    historical_damage_timing_and_modifier_order_verified=$false;target_simulation_verified=$false} | ConvertTo-Json -Depth 4
