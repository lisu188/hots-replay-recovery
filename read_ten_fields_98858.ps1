param(
    [Parameter(Mandatory)][string]$Map,
    [Parameter(Mandatory)][string]$Manifest,
    [Parameter(Mandatory)][string]$CatalogDirectory,
    [Parameter(Mandatory)][string]$LibraryDirectory,
    [Parameter(Mandatory)][string]$MpqToolDll,
    [Parameter(Mandatory)][string]$CascLibDll,
    [Parameter(Mandatory)][string]$MapReceipt,
    [Parameter(Mandatory)][string]$Request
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
$receipt=Get-Content -LiteralPath $MapReceipt -Raw | ConvertFrom-Json
if($mapHash -cne $receipt.candidate_sha256 -or $file.Length -ne $receipt.candidate_bytes -or
   $receipt.build -ne 98858 -or $receipt.root -cne '38e51a5494abb1b49d61d36343cf9ec3'){throw 'Map identity differs'}
if((Get-FileHash -LiteralPath $Manifest).Hash -ne '94882d2566c3339031bd04f4928a4eef160142ed78c16fa6c7defcc3c6165f7d'){throw 'Unexpected manifest'}
$flags=[Reflection.BindingFlags]'Public,NonPublic,Instance'
$lt=$assembly.GetType('Heroes.XmlData.HeroesXmlLoader',$true)
$mt=$assembly.GetType('Heroes.XmlData.StormMods.StormModType',$true)
$normal=[Enum]::Parse($mt,'Normal')
$sourceType=$assembly.GetType('Heroes.XmlData.Source.IFileHeroesSource',$true)
$loader=$lt.GetConstructor($flags,$null,[type[]]@([string]),$null).Invoke([object[]]@($file.DirectoryName))
$source=$lt.GetField('_heroesSource',$flags).GetValue($loader)
$kinds=@('Hero','Effect','Talent','Behavior','Abil','Button','Validator','Requirement','Unit','Accumulator')
foreach($kind in $kinds){$source.StormStorage.AddBaseElementTypes($normal,$kind,"C$kind")}
$origin=[Heroes.XmlData.StormData.StormPath]::new()
$origin.StormModName='stock'
$origin.StormModPath='stock'
$original=Get-Content -LiteralPath $Manifest -Raw | ConvertFrom-Json -AsHashtable
$requests=Get-Content -LiteralPath $Request -Raw | ConvertFrom-Json -AsHashtable
if($requests.Count -lt 1 -or $requests.Count -gt $kinds.Count){throw 'Empty or unexpected list'}
$heroes=0
foreach($key in $original.Keys | Where-Object {$_ -like '*/gamedata/heroes/*' -or $_ -like '*/gamedata/talentdata.xml'}){
    $path=Get-Item -LiteralPath (Join-Path $CatalogDirectory $key)
    if((Get-FileHash -LiteralPath $path.FullName).Hash -ne $original[$key]['98785']['sha256'] -or
       $path.Length -ne $original[$key]['98785']['bytes']){throw "Wrong catalog $key"}
    $origin.Path=$key
    $xml=[Xml.Linq.XElement]::Load($path.FullName)
    foreach($entry in $xml.Elements()){
        if($entry.Name.LocalName -cmatch '^C(Hero|Effect|Talent|Behavior|Abil|Button|Validator|Requirement|Unit|Accumulator)'){
            if($entry.Name.LocalName -ceq 'CHero' -and $null -ne $entry.Element('TalentTreeArray')){$heroes++}
            $source.StormStorage.AddElement($normal,[Xml.Linq.XElement]::new($entry),$origin)
        }
    }
}
if($heroes -ne 8){throw 'Missing hero'}
$ctor=$assembly.GetType('Heroes.XmlData.StormMods.FileMpqStormMod',$true).GetConstructor($flags,$null,[type[]]@($sourceType,[string],[string],$mt),$null)
$mod=$ctor.Invoke([object[]]@($source,'fixture',$file.Name,[Enum]::Parse($mt,'Map')))
$null=$mod.LoadStormData()
$source.StormStorage.AddModStorage($mod.StormModStorage)
$resolved=[ordered]@{}
foreach($kind in $requests.Keys){
    if($kinds -cnotcontains $kind){throw 'Unexpected catalog type'}
    foreach($name in $requests[$kind]){
        $label="$kind/$name"
        if($name -cnotmatch '^[A-Za-z0-9_]+$' -or $resolved.Contains($label)){throw 'Invalid or duplicate identifier'}
        $entry=$loader.HeroesData.GetStormElement($kind,$name).ToXElement()
        if($null -eq $entry -or $entry.Attribute('id').Value -cne $name){throw "Missing $label"}
        $resolved[$label]=$entry.ToString([Xml.Linq.SaveOptions]::DisableFormatting)
    }
}
# The XML contains local data. Keep the output private and publish only the tested field changes.
[ordered]@{map_sha256=$mapHash;map_bytes=$file.Length;reader_sha256=$pins['Heroes.XmlData']
    stock_heroes=$heroes;resolved=$resolved} | ConvertTo-Json -Depth 4
