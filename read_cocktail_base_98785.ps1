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
    @{file=$ParentMap;sha='0aecf5c80bce7b34581e0ba4665cd5cbfb76910d9f7bd3f546ef253efa1e4d35';hit=55;spread=220;mana=55},
    @{file=$CandidateMap;sha='d01ac4fa183303b9b91481b7cff0849d26c5051db589476e3d9622346261bdc2';hit=59;spread=177;mana=70}
)
$results=foreach($case in $cases){
    $file=Get-Item -LiteralPath $case.file
    if((Get-FileHash -LiteralPath $file.FullName).Hash -ne $case.sha){throw 'Unexpected map'}
    $loader=$loaderCtor.Invoke([object[]]@($file.DirectoryName))
    $source=$lt.GetField('_heroesSource',$flags).GetValue($loader)
    foreach($kind in @('Hero','Effect','Abil')){$source.StormStorage.AddBaseElementTypes($normal,$kind,"C$kind")}
    $origin=[Heroes.XmlData.StormData.StormPath]::new()
    $origin.StormModName='stock'
    $origin.StormModPath='stock'
    $origin.Path='genndata.xml'
    foreach($entry in $stock.Elements()){
        if($entry.Name.LocalName -cmatch '^C(Hero|Effect|Abil)'){
            $source.StormStorage.AddElement($normal,[Xml.Linq.XElement]::new($entry),$origin)
        }
    }
    $mod=$mapCtor.Invoke([object[]]@($source,'fixture',$file.Name,[Enum]::Parse($mt,'Map')))
    $null=$mod.LoadStormData()
    $source.StormStorage.AddModStorage($mod.StormModStorage)
    $hit=Record 'Effect' ($q+'Damage')
    $spread=Record 'Effect' ($q+'SpreadDamage')
    $cost=(Record 'Abil' $q).Element('Cost')
    $vital=@($cost.Elements('Vital') | Where-Object {$_.Attribute('index').Value -ceq 'Energy'})
    if ($vital.Count -ne 1 -or $vital[0].Attribute('value').Value -ne [string]$case.mana -or
        (Attr $cost.Element('Cooldown') 'TimeUse') -ne '8' -or
        (Attr $hit 'Amount') -ne [string]$case.hit -or (Attr $spread 'Amount') -ne [string]$case.spread -or
        (Attr $spread 'ValidatorArray') -cne 'noMarkers') {throw 'Wrong resolved base damage, cost, cooldown or spread validator'}
    $scales=@((Record 'Hero' 'Greymane').Elements('LevelScalingArray') | Where-Object {
        $null -ne $_.Element('Ability') -and (Attr $_ 'Ability') -ceq $q
    })
    if($scales.Count -ne 1){throw 'Missing unique Cocktail scaling'}
    $mods=@($scales[0].Elements('Modifications'))
    $effectNames=@($q+'Damage';$q+'SpreadDamage')
    if($mods.Count -ne 2){throw 'Unexpected scaling modifiers'}
    for($i=0;$i -lt 2;$i++){
        if((Attr $mods[$i] 'Entry') -cne $effectNames[$i] -or (Attr $mods[$i] 'Field') -cne 'Amount' -or
           (Attr $mods[$i] 'Catalog') -cne 'Effect' -or [decimal](Attr $mods[$i] 'Value') -ne [decimal]0.04){throw 'Scaling differs'}
    }
    $refund=Record 'Effect' ($q+'PerfectAimModifyUnit')
    if((Attr $refund 'RechargeVitalRate') -ne '50'){throw 'Perfect Aim refund changed'}
    [ordered]@{map_sha256=$case.sha;primary=$case.hit;spread=$case.spread;base_mana=$case.mana;cooldown_seconds=8;
        effect_scaling=@('0.04','0.04');conditional_perfect_aim_refund=50}
}
[ordered]@{reader_sha256=$pins['Heroes.XmlData'];stock_catalog_sha256=$stockHash;maps=@($results);
    engine_verified=$false} | ConvertTo-Json -Depth 4
