param(
    [Parameter(Mandatory)][string]$ParentMap,
    [Parameter(Mandatory)][string]$CandidateMap,
    [Parameter(Mandatory)][string]$Manifest,
    [Parameter(Mandatory)][string]$HistoricalCatalog,
    [Parameter(Mandatory)][string]$SharedUnitCatalog,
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
foreach($kind in @('Hero','Talent','Effect','Unit','Actor','Abil')){$source.StormStorage.AddBaseElementTypes($normal,$kind,"C$kind")}
$origin=[Heroes.XmlData.StormData.StormPath]::new()
$origin.StormModName='stock'
$origin.StormModPath='stock'
$original=Get-Content -LiteralPath $Manifest -Raw | ConvertFrom-Json -AsHashtable
$origin.Path='commonunitdata.xml'
$common=[Xml.Linq.XElement]::Load((Get-Item -LiteralPath $SharedUnitCatalog).FullName)
foreach($n in $common.Elements('CUnit') | Where-Object {$_.Attribute('id').Value -ceq 'StormBasicHeroicUnit'}){
    $source.StormStorage.AddElement($normal,[Xml.Linq.XElement]::new($n),$origin)
}
$names=foreach($key in $original.Keys | Where-Object {$_ -like '*/gamedata/heroes/*'}){
    $path=Join-Path $CatalogDirectory $key
    if((Get-FileHash -LiteralPath $path).Hash -ne $original[$key]['98785']['sha256']){throw "Wrong catalog $key"}
    $origin.Path=$key
    $xml=[Xml.Linq.XElement]::Load((Get-Item -LiteralPath $path).FullName)
    if($key -like '*/novadata.xml'){
        $novaDoc=$xml
        foreach($extra in $xml.Elements() | Where-Object {$_.Name.LocalName -cmatch '^C(Talent|Effect|Unit|Actor|Abil)'}){
            $source.StormStorage.AddElement($normal,[Xml.Linq.XElement]::new($extra),$origin)
        }
    }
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
function Record($kind,$id){$loader.HeroesData.GetStormElement($kind,$id).ToXElement()}
function V($n,$k){$n.Element($k).Attribute('value').Value}
$remote=Record 'Talent' 'NovaNewRemoteDelivery'
$mod=@($remote.Elements('AbilityModificationArray'))
$modrows=@($mod[0].Elements('Modifications'))
if($mod.Length -ne 1 -or $modrows.Length -ne 3 -or (V $mod[0] 'ModifyAbil') -cne 'NovaHoloDecoy'){throw 'Remote Delivery modifier shape'}
$meta=foreach($node in $modrows){
    @((V $node 'Type'),(V $node 'Entry'),(V $node 'Field')) -join '/'
}
if(($meta -join '|') -cne 'FlatModification/NovaHoloDecoy/Range[0]|FlatModification/NovaHoloDecoyRangeSplat/Scale|FlatModification/NovaHoloClone/Sight' -or
    (V $modrows[1] 'Catalog') -cne 'Actor' -or (V $modrows[2] 'Catalog') -cne 'Unit'){throw 'Different modifier targets'}
$rangeNode=(Record 'Abil' 'NovaHoloDecoy').Element('Range')
$splat=(Record 'Actor' 'NovaHoloDecoyRangeSplat').Element('Scale')
$baseRange=@($novaDoc.Elements('const') | Where-Object {$_.Attribute('id').Value -ceq '$NovaHoloDecoyRange'})
$clone=Record 'Unit' 'NovaHoloClone'
$cloneDecl=@($novaDoc.Elements('CUnit') | Where-Object {$_.Attribute('id').Value -ceq 'NovaHoloClone'})
$parentUnit=Record 'Unit' 'StormBasicHeroicUnit'
if($baseRange.Length -ne 1 -or [decimal]$baseRange[0].Attribute('value').Value -ne 8.5 -or
   $rangeNode.Attribute('value').Value -cnotin @('$NovaHoloDecoyRange','8.5') -or
   $splat.Attribute('value').Value -cnotin @('$NovaHoloDecoyRange','8.5') -or
   $cloneDecl.Count -ne 1 -or $cloneDecl[0].Attribute('parent').Value -cne 'StormBasicHeroicUnit' -or [decimal](V $parentUnit 'Sight') -ne 12 -or
   ($null -ne $clone.Element('Sight') -and [decimal](V $clone 'Sight') -ne 12)){throw 'Different base range or sight'}
$shot=Record 'Talent' 'NovaMasteryExplosiveShot'
$adjust=@($shot.Element('AbilityModificationArray').Elements('Modifications'))[0]
$search=Record 'Effect' 'SnipeExplosiveShotSearch'
$sw=Record 'Effect' 'NovaSnipeExplosiveShotDamageSwitch'
$swCase=$sw.Element('CaseArray')
$impact=Record 'Effect' 'NovaSnipeExplosiveShotImpactSet'
$directSet=Record 'Effect' 'NovaSnipeImpactSetTalentsSet'
if((V $adjust 'Type') -cne 'FlatModification' -or (V $adjust 'Catalog') -cne 'Effect' -or
   (V $adjust 'Entry') -cne 'SnipeExplosiveShotSearch' -or (V $adjust 'Field') -cne 'Chance' -or [decimal](V $adjust 'Value') -ne 1 -or
   [decimal](V $search 'Chance') -ne 0 -or (V $search.Element('AreaArray') 'Effect') -cne 'NovaSnipeExplosiveShotImpactSet' -or
   $search.Element('ExcludeArray').Attribute('value').Value -ine 'Target' -or
   (V $sw 'CaseDefault') -cne 'SnipeExplosiveDamage' -or (V $swCase 'Validator') -cne 'CasterIsNovaHoloDecoy' -or
   (V $swCase 'Effect') -cne 'NovaHoloDecoySnipeExplosiveShotDamage' -or
   @($directSet.Elements('EffectArray') | Where-Object {$_.Attribute('value').Value -ceq 'SnipeExplosiveShotSearch'}).Length -ne 1 -or
   @($impact.Elements('EffectArray') | Where-Object {$_.Attribute('value').Value -ceq 'NovaSnipeExplosiveShotDamageSwitch'}).Length -ne 1){
    throw 'Different splash effect dispatch'
}
$mods=@($modrows | ForEach-Object {[decimal](V $_ 'Value')})
$spell=@()
foreach($names in @(@('StormSnipeDamage','SnipeExplosiveDamage'),@('NovaHoloDecoySnipeDamage','NovaHoloDecoySnipeExplosiveShotDamage'))){
    $main=Record 'Effect' $names[0]
    $area=Record 'Effect' $names[1]
    $primaryMods=@($main.Elements('MultiplicativeModifierArray') | ForEach-Object {$_.ToString()})
    $comparableMods=@($area.Elements('MultiplicativeModifierArray') | Where-Object {$_.Attribute('index').Value -cne 'ExplosiveSnipe'} | ForEach-Object {$_.ToString()})
    if(($primaryMods -join '|') -cne ($comparableMods -join '|') -or (V $main 'DamageModifierSource') -cne (V $area 'DamageModifierSource')){throw 'Different direct and splash modifiers'}
    $penalty=@($area.Elements('MultiplicativeModifierArray') | Where-Object {$_.Attribute('index').Value -ceq 'ExplosiveSnipe'})
    $separate=if($penalty.Count){[decimal](V $penalty[0] 'Modifier')}else{0}
    $spell+=@{direct=[decimal](V $main 'Amount');splash=[decimal](V $area 'Amount');separate_modifier=$separate}
}
return @{tree=$all;modifications=$mods;spell=$spell}

}

if((Get-FileHash -LiteralPath $HistoricalCatalog).Hash -ne 'aaf264de6c3e31ce4bee1b1a5d658d695036393e4077e539630dd553698e9bbb' -or
   (Get-FileHash -LiteralPath $SharedUnitCatalog).Hash -ne 'e313828c13bf3b053abd3d58e5d78da72b111202977f0873617eefbfadc61bd5'){throw 'Historical or shared unit catalog differs'}
$old=@(Get-Content -LiteralPath $HistoricalCatalog -Raw | ConvertFrom-Json -AsHashtable | ForEach-Object {$_} | Where-Object {$_['id'] -ceq 'Nova'})
if($old.Count -ne 1){throw 'Missing source Nova'}
$a=Read-EffectiveTree $ParentMap 2213147 'c35918857033c4746352e4b499d4595f5f4c5bba4f51b0c5f26dd91a857cd850'
$b=Read-EffectiveTree $CandidateMap 2215779 'd40d0de0d6ba816e2d0cedb5ca04e5afe93ca2dd9759aa7f711273f284ebe519'
$desired=@{}
foreach($triple in @(@('4',2,4),@('7',3,7),@('13',5,12),@('16',6,15))){
    $level,$tier,$first=$triple
    $cells=$old[0]['talents'][$level]
    if($cells.Count -ne 3){throw 'Historical tier size'}
    for($i=0;$i -lt 3;$i++){
        $idx=$first+$i
        $desired["Nova/$idx"]=@('HeroNova',$idx,$tier,($i+1),$cells[$i].id,'') -join '|'
    }
}
$desired['Nova/22']='HeroNova|22|2|4|NovaCovertMission|'
$desired['Nova/23']='HeroNova|23|5|4|NovaIonicForceField|'
$observed=@('NovaMasteryCovertOpsPinningShot','NovaNewRemoteDelivery','NovaCombatStyleAntiArmorShells',
    'NovaHeroicAbilityTripleTap','NovaMasteryExplosiveShot','NovaMasteryCripplingShot','NovaMasteryFastReload')
$sourceIndices=@(3,4,8,10,14,16,18)
$acquired=@()
for($p=0;$p -lt $observed.Length;$p++){
    $live=$b.tree["Nova/$($sourceIndices[$p])"].line.Split('|')
    if($live[4] -cne $observed[$p] -or [int]$live[2] -ne $p+1 -or
       ($live[5] -and $live[5] -cnotin $acquired)){throw 'TEN Nova source path differs'}
    $acquired+=$live[4]
}
$identical=0
foreach($key in $b.tree.Keys){
    $cell=$b.tree[$key]
    if($desired.ContainsKey($key)){
        if($cell.line -cne $desired[$key]){throw "Incorrect historic tier row $key"}
    }elseif($cell.serialized -cne $a.tree[$key].serialized){throw "Unrelated effective row changed $key"}
    if($cell.serialized -ceq $a.tree[$key].serialized){$identical++}
}
if($b.tree.Count -ne $a.tree.Count+2 -or @($a.tree.Keys | Where-Object {!$b.tree.Contains($_)}).Length -ne 0 -or
   $a.modifications[0] -ne 8 -or $a.modifications[1] -ne 8 -or $a.modifications[2] -ne 3 -or
   ($b.modifications[0] -ne 8.5) -or ($b.modifications[1] -ne 8.5) -or ($b.modifications[2] -ne 6) -or
   $a.spell[0].direct -ne 230 -or $a.spell[0].splash -ne 230 -or $a.spell[0].separate_modifier -ne -0.1 -or
   $a.spell[1].direct -ne 23 -or $a.spell[1].splash -ne 20.7){throw 'Unexpected baseline or remote result'}
foreach($pair in $b.spell){if($pair.separate_modifier -ne 0 -or $pair.splash*2 -ne $pair.direct){throw 'Incorrect final ratio'}}
$lines=foreach($row in $b.tree.Values){$row.line}
$bytes=[Text.Encoding]::ASCII.GetBytes(($lines -join "`n")+"`n")
$digest=[Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($bytes)).ToLowerInvariant()
[ordered]@{heroes=8;parent_cells=$a.tree.Count;cells=$b.tree.Count;identical_complete_rows=$identical;resolved_tree_sha256=$digest;
    reader_sha256=$pins['Heroes.XmlData'];base_range=8.5;equipped_range=17;base_sight=12;equipped_sight=18;
    player_snipe=$b.spell[0].direct;player_splash=$b.spell[0].splash;clone_snipe=$b.spell[1].direct;clone_splash=$b.spell[1].splash;
    ten_path_selectors=$sourceIndices;ten_path_names=$acquired} | ConvertTo-Json
