"""Merge source-ordinal streams and account for every original TEN game event."""
import argparse
from collections import Counter
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from first_sync_game import game
from literal_inputs_98785 import SOURCE, SOURCE_GAME_SHA256, check, digest, native_row, named_encode, native_encode, pinned
from native_game_events import iter_game_events
from opening_birth_wire import target_protocol
from well_resources_98785 import WELLS

BUILD = 98858
ROOT = "38e51a5494abb1b49d61d36343cf9ec3"
BRANCHES = {
    "mobile_clicks": ((5791, "f8acef2ee1fd8f6e470d8d6581b34b998f6eb33cd9e89a9691f790af12702275"),
                       (13457, "5f415d99399e08a90d32e7818b340cf07516388785540b7389eeeb9ac25b3f1a")),
    "floor_orders": ((3997, "7daa57071f5aa014db9c68e0be0647c72567b482b5ca2ca2ebac258b69497489"),
                     (2023, "163ee7690d7c2fb04d3992e09ae1c01d8a62194da2b215804332b4e93c42cf0b")),
    "lane_orders": ((6453, "c35c794fa3ac2b729d2b4eac842d72750d3eb29be823bc1db1df9b5244cb3a4a"),
                    (3325, "b88e7879c997b0f1e4de382b8e627a068a4638f3e2d2102a6d4ddc5009be0348")),
    "defender_orders": ((6331, "0410e68d8c6a2496a9da4a21a0f85de625e9a19b344ceb4e5a47dd5fbaee6aac"),
                        (3288, "b6b0951f2bb38fe9005907e3ee79106ec7502984007b08d50fd6155c495218ba")),
    "talent_extension": ((103, "92c19dbbac270bd7b56524c0fdb90635989b3eba66ced7ea15cab3db55ffeaa7"),
                         (226, "73dd385f65de2b982e93d7ec1c42895d5776652511a8cd575b31dedc5495bd96")),
    "tyrande_heal": ((680, "9523d6735e44e1994b42ed50df940f3da5b9538f42080c38ccdd09ac3755b124"),
                     (326, "7aa0a575e7288d41023773bf0e9f709ac45727ef6cf71038db16b31099733930")),
    "activation_bounds": ((1529, "e722c6ea6805e66f2d487f437b5dd806c04e5776ad69c225aebcb7bd0f6b10a6"),
                          (3019, "14207d84376557a1785b8c8513a280686437360fd8615f4b0be989aad7652f02")),
    "unit_closures": ((586, "0f0a8ea6cd9de14af2b73416da770ee0de4d4315439a906c40799bebdbe73429"),
                      (1337, "bce8f3e386c56235434afec711d2e71be0978368487eac3824ee5b615762eb5a")),
    "moving_snapshot_orders": ((649, "63bd9ae544e6e2e117269571a468058ae902f0b340f9c2af6671248f0f66e235"),
                               (343, "575f04f653664d94e9a17b81951b58e8ee70a7399aa25e75244c2bd388460728")),
    "stop_orders": ((190, "dfd9ccf572d091a82d6adef23c35c3b96e7047a46fb988e3a4e89329c10cbcb4"),
                    (216, "a1af2cd3cabe83539be130b6ec112c4aa64546c364002ede1d014be7452be620")),
    "held_ability_closes": ((278, "e8bc46ccbbe1b51a1dc7e1762fd2076642a3a7664085ed8bf48b252877124a07"),
                            (602, "ee3538960733847d3bf09044071b0e3c0febe18cbf31719d776b864e4346f067")),
    "dragon_attacks": ((530, "c51b0b425613e40327a4370532523b1ef43045986635c4dadf03d7bb567eb903"),
                       (283, "c73e8057df2a73bc0cefd54f09db8600362be221700c3bdd9805a056a1883e8a")),
    "successive_aim": ((691, "fccd753e83c7a08a3bcdf948a46ff1e85619d34af01ed3501943ef224c712209"),
                       (1023, "484c0e87b553a57b3116d14b1a30aba44fbd00eef4df60ebcea22f5237666dfe")),
    "fixed_attacks": ((371, "c4dee34a4799142d8c095cce878410414cd702c116064ecba686c624dd20acad"),
                      (175, "4868eb00fb42df83fb1f0effec813b10d77d125494edbe5d1f4ec29526e46d06")),
    "interrupted_aim": ((1557, "fc99876e1ca468bbbc4270e6a6d5a588aadb28c794574742a3549a9e16532cbc"),
                        (1911, "016e00ec48f8d08c9d8918544e9a64d51d74204f739b4a7ecdb8d53d485adebb")),
    "abathur_attach": ((850, "f3eda77fae34f760b13b865571e0fac58e39206255d24f86786c9318e04a4bbc"),
                       (410, "8f9eb3de8c806d6fec0f1b8cd4ef78bbbf82ff8fec86b25fd5320a21fd93c024")),
    "tower_dead_clicks": ((172, "9ff25bf748336de839ba4c45d7b15fdd314d28804a032933b1d0b3f97983607e"),
                          (386, "c2adc0ef158112ec5fe02c2f717495f5e4f3572bd22b62de37e4f2c5395f9f46")),
    "click_extension": ((358, "2f28be27507096d7d5a5119ed4f461a9f93560bf2e4b5b246da9c2141492199f"),
                        (816, "60064bb5ac6fc8a92a6a64f134ff32021ac466339b6b70e62259496d003f512e")),
    "two_loop_aim": ((669, "08044061fe9e6f2a15b198dff3ac23663811412cef90763b3ff7aa6aa47b09cc"),
                     (933, "c55b1fa8267f40ac84fba74b34b5b534cdd9818d310c8cacc3c15ee5852f5831")),
    "unit_point_runs": ((493, "8fb4306ad6954f30e49f3c68b585b55e98b86b88215476d7c1ad6d252f0d6917"),
                        (663, "1a69703c82cc0a70e98b96ec13ccc6965522665a21f4f0258faddfbea09bd144")),
    "bounded_aim": ((2428, "9c44dba4839bd2edafba847db8c404c97cecf65bb192ee539e7d2fa157805557"),
                    (2892, "0d8658bb92f3d1d1dd9c80c89745d31d46f48f811e0b0a52e8ed2e7b06c06384")),
    "tyrande_mark": ((374, "1cc449feb0aedd8fcfb0ec7d4a3771c39fdd155b6e2aa321dd5d85787645f2ae"),
                     (181, "3daf15de119d81e4c187af0f1fe6ee2aa10d9b74c4db70a9808103ce57b19800")),
    "nova_orders": ((799, "3e7cd84ac40c5b02165f5ed6c1687751bd4248060678ab84b246badaf5120cd7"),
                    (407, "2658191c5db4dbc0813bbe22ea332754810863e4ea839fc696608d725ecdf713")),
    "hero_closures": ((47, "8f1afe7b6c222de0852074ac0ec60db411d33f7f854c5f79a7746fce534481fc"),
                      (106, "d13e03e4ffa0d183f6a42d348d58eaf6f02f0edcc19c6e26121abbdc9e4e07c3")),
    "nova_selection": ((50, "6b82288a69eded6f15637167502dd73f13cdb487c3209834948a9b4b59d557ee"),
                       (30, "578abd58169a8cf68c6221b39884dab5fab12056d0c707e846943d9c11646b2a")),
    "slam_altitude": ((471, "25f84c64558bc04a1c0964e0857c3e5fd102173d34def149adab6e771b05578f"),
                      (231, "89c3b1be3645da7cb444c00be53cd7bc48268a83905691a6c470565f118073f6")),
    "darkflight_targets": ((136, "1592c630a1355c43d803579b90062c4b5e4cdf27c53d418be0724883456e384f"),
                           (65, "6191235fb4e4b5608308a1bee499485bd9cee41d54b22aa682919869886aef44")),
    "brightwing_attack_orders": ((404, "00e1be9a24a39c3b1c8a3b928f103e84db58dc820fcc611e84b320997b36bfae"),
                                 (194, "59e90e4dd72d9a24561586abdd1be66238c57a5645eec6d5d89d17ce748f131e")),
    "brightwing_altitude": ((916, "9c73b5c31e5f391954809b6f2b68f7e5d899d1a023fb6efcd56c74b03fd99da8"),
                            (494, "e03f80eadd690e83ed0c52a8e1f814450318cbb6c3d30fee5ae50187b8a0bf75")),
    "hero_snapshot_orders": ((4584, "44e44f894cff268f7e1844d399b7436122c8104823edab06c862295efe41635c"),
                              (2470, "ac151ab3093949ab2edcab3567e6caf25ea4900a01b39d3f085dbdf965334b12")),
    "interposed_closes": ((40, "4c2e626fc44a587e535607cd2498f868e51c284be84447c1c6216ebf2cef9cbb"),
                           (84, "d5a60a62223889187229b7d08b2c477c048d95dce559b48e288f6e9dbc0c5335")),
    "spaced_points": ((1256, "804c27d5305710021f551106153bfe0c9f1d777e3f6bdeba093a5fb86d779fbb"),
                       (1441, "1df52af349433ebc4a48e41447a25e40409a82c98ed3bb3f01322e4f524b3a24")),
    "ordinary_closures": ((3764, "3509026000595daec41ff754231556bf84e1c912b83ceb2bfce2dfbe64c55023"),
                           (9186, "e6b38148667074ad947818656077cf9333b39eef96a580ac9d34e337877a2d0f")),
    "bracket_orders": ((92, "3b8bb49c48942be8055c1711158caacb1aa767d02a568cab6c295de37ce58f1d"),
                       (51, "7aef639f9eb115f11b7e8523a55b6926e0ac33ee145626b02cf743005ff16cdb")),
    "dragon_orders": ((827, "15c03937e24a2aa34a196377f38553e59a38a42ac7111874907f49e5cfcdbfd6"),
                      (515, "8e185c9f9cd84e7c53394e0ce365d469adde7efc1acdccab08c0444f484f2c21")),
    "common_attack_orders": ((3916, "a9fe704b86ed39d3434be3e9291a8ce49e8b492a104645d01fb6d99d809102ee"),
                             (2486, "54368a425041a61dfa593f35840512c6dad56fd6f5a369e32f8978c25c27971a")),
    "isolated_recheck": ((141, "479776a0675aa3d72856d0d9eed92f76dcb77b77df2edbdc2043db89e1241b72"),
                          (315, "29e3439d74f327936120b6be979626cda7ef24f5f80b818c39f304947397904f")),
    "fractional_spell_orders": ((1451, "8454f5d2273a7fa480b5db9c0b83c0a5e682b7cf2fae0847db0f448efec7b715"),
                               (694, "325b62a99e825b6256a02eab84a32bc1c02a71e54cdaff42297b0b635e9dcfcf")),
    "fractional_unit_orders": ((185, "270c36956ccb946869ab671035496e826804637c979b85190b4db0132f534084"),
                               (100, "5c39e38dbf750050cab28279e352acd9313923fd24b9fb0086ea4decaa3cbb5e")),
    "mount_issues": ((2848, "b28c29389b8af1da03d9aa9d97fb36a8ba7fdedaebb2666211156db9777f8d5a"),
                      (3243, "4900d3876b4f5a6997f4f116d91cb7c7703845225bde16921933b9dff0d24494")),
    "symbiote_boundary": ((15, "863050981ababf416124f89e9097be2c77a64b0f48c4b3e1514d802649632b49"),
                           (16, "9ca58f8ae70cba95cd4a188ccc1fbdc6c3007c21e71daf8452da84803e8e7b69")),
    "gap_orders": ((7541, "a61a032ecaf8fe9b868d246cd22d84fdfb94d16dbcfddc8bc88124056a261810"),
                    (9761, "354740a5e2737466a0b16644da28fedfd984df27a0af255733df33d1554ad6d3")),
    "first_unit_switch": ((28, "09b83afbafed2cf68d63469f1bb0c789d358b5855976b81a3f8a45b3a826263a"),
                           (20, "ae913f8299cd36021217411f580bd5351a123a2a4b70cd5370458e7aae8c3973")),
    "single_prefix": ((1737, "9f77ec7ce26777a8eba8fab2b9c01566f579ea48b0209594f6981c6d1d051538"),
                       (2820, "24a9aba62794a3a427fe3ca6cb2837c7cc4db719f96887ac0024c12def232947")),
    "fractional_slam": ((668, "9dd7af8cf0bd40dfb3bab26ffdcae3d1bac56b55dc7594321ec44e8f8a46358f"),
                         (333, "8fdfdc0921210270ec03a860921347beea0c8da4984549954a58acf1c13829ea")),
    "tyrande_orders": ((1904, "6862b92ca0f34b2daad426a2b59e92509a1d1233b86a363c841d85cbe2180d2e"),
                        (1308, "0f9cc14362d25e72d4f25280a57edad5fab547e83de65c4098f2dcd0dd16db66")),
    "isolated_orders": ((4075, "bd30da1a4c3bf9ac2faae7c7fe37b7c630a876272de02dfdf8469617598ef2d4"),
                         (5072, "5cefcf3c32be23c8f6be717439020198c48e8887886c1eedcc729b807212d87f")),
    "corrected_manager_closes": ((127, "7202068d7529bd1b6e2f9f268ea8a5b2f8184d60a25843625ea84d2f88383afb"),
                                  (275, "ef4b41c7f1dbe866ff1565512c210b58c0e6373836af2aa7b0ce8ae2b8318079")),
    "closed_point_runs": ((11728, "0ea91ac36465266b910d1b3b24f0b09238e5999738e70d09a4bd18b82a787950"),
                           (12530, "0dc8811cfd10572785bb57d843756d16fcc4bea2f5203eb5ea246ef00fba330a")),
    "standalone_tower": ((63, "1c3e7b5db9e8dab67ec4be784e7a2e6e890f32c5a1a19c42fc45ec131c6e8d95"),
                          (35, "25c203a86c5dc8459961cba2f8358f56198813eeb0d76732d5337b725c7bbec0")),
    "deep_tunnel": ((264, "792aca3eb503e2249bc1e2d53f0725f43cb217392cd6035dbe1ef1df8f953520"),
                     (184, "3d00d9371f668b077d3842f60c6441516ffe10f89038fe3c326db04e8f6279a5")),
    "symbiote_closes": ((328, "9f86fcddf034da0b530e4df50ee1f382f82cc2f63ea56a4822b5bb0078271099"),
                        (705, "8b7e04cbb64ab02beea55a62979f83fc2721d3a7b3d0cafcdaf1aa2ca8a088e9")),
    "tower_attachments": ((68, "ee3b1f4cf0dbcdcf8578fa6cec9d8703fe6b76a81592a370547bc5b97f96842a"),
                          (35, "b36ee3c17786cc5ffdbec7fc6e395d6fc8358378ccc7e0b2447f6ca2b6401a06")),
    "abathur": ((7130, "c5494f6612405f303f5fa33aa60faad1334598823d5e5773ea26315d705e7881"),
                 (6306, "4ede0fdb46218d1bcefc534dfc7b8d295ee6865e9f79606c4c44659a19ad6a92")),
    "direct_manager_closes": ((485, "a8acfce3f19ac5b99b0b61bdefe7eaa8fd086d64c5718277a7fb708f7298b3af"),
                              (1077, "6ba6db54d629e374bcf3a7c27c92c51a6c891c2096b330c16b05140e6d47e5f0")),
    "delayed_points": ((1985, "4cdc0b128129b71f2684ce93179346166d0fd7889b7d9501ac5acee52a8feaff"),
                       (2233, "1217fbd71351cd4a7c441613128fe84165bfb910849d55544c77d332ad46103f")),
    "gate_wall_clicks": ((278, "e9a26f47c70b8532dbc919713eecba334b69ddc7e6f5f0b4f8db3af194af5950"),
                         (666, "00eb602211c8e6676caa0b874b7a88651315e24af22d022704317459791b683a")),
    "greymane_units": ((876, "3ef90aa4dd43f7e8b52f9ee1fed0a7b06c708f72ae1afb5c33dab08951b3cba8"),
                       (431, "8662bb53801c7fdec6eea55ed469981a7eeced61af03740d5ab86f519f54c764")),
    "point": ((167150, "9999d38bc814c30cae907b2782eda0747e083f9300ecc75e46040c14acc5ec31"),
              (311544, "67a9874dfbe6a410020f7ee74b8e22a8175450a43c95c24dc84b823672bfe8ab")),
    "phoenix": ((192, "e158d356c6d273d2bd47f3869c2ef2e4b16aad3588ab3b0777c7f5eb4add3f6a"),
                (134, "fcd6737e172dc6375ddc0119a6a670efc003bcc58931f2391ff8b0658a39f549")),
    "talents": ((213, "aa9e7d9e4b2abf421c956522b535387e7cf72934aa4552771e442299dc140b1b"),
                (455, "732bdb2c513421c77a69e3c5e395d9f07fbfa2144369ce2f28db7d0c6058b3d5")),
    "clicks": ((10529, "24b7611fa725dba2ea66e3416b25dc4f88ed49e2cc37f7d836d3a611f377afb1"),
               (24451, "bb87275aa957e93c7448ca30063980552185e803b0287b2b98541bb0b019bd89")),
    "attempt": ((25, "ccd84487f21cc3426a84c7e72e945264f14fd3fc7cb8652f1aaa193906589e23"),
                (19, "4fc039ddd826935e78808931906cfa8f4ca0d04579a9c41093771cd5347afe66")),
    "tyrande": ((506, "6894cbd7b8ca580f54173251dd98544d74bd015d79df9422cd36a96af300f81a"),
                (1162, "2032da6e960924f7ffb71ba2ba593db9ec1266a9c8d0a88e9439e58333ef561e")),
    "pending_point": ((771, "f142027c243335c65cdc0a1b9944087ee5d7b9f2563144cd56dcf208d87dbd68"),
                      (932, "92b98d6d8018316c280f7cb4cfd1e88f08a3577849b81d08bbd4f601543cc19e")),
    "pings": ((1409, "508fe29ab13ab7857790a571f897d1530f1147e5bddc570c26eb8a38adee01d3"),
              (1200, "0b953fb6b47f4fe2e2680605a249876372295e917e2d6402b9b12ec415bf45d1")),
    "sonya": ((2223, "2ffa510bd0dd8365c37757253113865d54df9f2579ec3eaef39a58f2556a4c56"),
              (1936, "89fe8bebae76488cb7c461fe3b2314126839209ba35513a4313115ef45b6cdaf")),
    "flare": ((1343, "d04c77eeab81cfac3676b7910538c0cd310fa0b6bda4915ff7141448092f47b7"),
              (928, "9e97f66b5265945a531871a5a301266ea1651ff1b84f5cc63d9ac31e2b1b88d4")),
    "intervals": ((6314, "ab75676db263a3671644498831dd9e7084549cce62a8e7c8968738515dbd189a"),
                  (6701, "169f94696fc6cd9986c51776ffb6667df38a5faea4b1ded47e0b972e91317421")),
    "unit_issues": ((1976, "526999c54f5dedce70a3f55014aede4b68da2ef869ed8d6002d2b8cafcb01c88"),
                    (1085, "67223fb691f8c23fc366a4f8525a65e90fac0acb7c4f373ab2d8b2f278bab914")),
    "slam_anchored": ((235, "5cbacfdd2f4ae684ccec06cd249ac3e1c51d52b591ce27e3367028164281656d"),
                      (120, "6c122b94b7706e3d03c44d102cce83626a27d36c2c4be67727c64c66ac681794")),
    "slam_recorded": ((834, "bb7042f2db65203004635b1fa0a4ac39262f0817b348759e8b503583c05254a1"),
                      (407, "15a4684d7a78c2a507680d71c5e287bf79cc60b5b583e6a975ced8c15e1b27f0")),
    "forts": ((306, "f0b447d5ee3ff8e6407fce621ba50d2ac774e8bf201bbfb771f684604902442c"),
              (168, "a5ba19d9fc555a3782409df8b10c3a09542a7164fdf7fb24abbc65c39568927a")),
    "greymane": ((6974, "16ade6d48e1516f5714b2bae942149c9ab34a84ce49d6bcb58c16bfd1015e257"),
                 (5252, "c7c46482b3788ff6a294df6b55b729ba74805e3478fe3762e837c1a86e8fde8f")),
    "unit_updates": ((696, "6c0164cac7601f2e894d5695c32b4e95d2121a786044e171e95d3ef18a0a173a"),
                     (467, "5d7ffe94f9dbce53b5afc11f565e28cb8aa7c37998a2312f47da54feaf3ca8bd")),
    "soundtrack": ((324, "3aa4e545385e14b8facc11d204ddb731bb653a7a50a935b485abeaabeb9a9d6c"),
                   (679, "034491236b74912119f0f9b62d1e0923c4156428f1cec0ef0a4679a97bb18235")),
    "anchored_closes": ((118, "50902e36b242a1e212f6cddd742de1a7b3b02120b3b693d0fe403232730dd09e"),
                        (263, "001acbb753847b9afbf7fdec69b76ca05c58f14d8cb6dc82f8af36494e801fc4")),
    "more_points": ((3059, "a090d4c0643e0f43a0381475945215b728f6f0955debb6f4be73daee2ec3b228"),
                    (3232, "b7d96f0a41fa2a324d60574ff3cb1c6e12f9a235583290bb40b5f73ecec63fd9")),
    "point_runs": ((402, "b2daccbcda38fc987614e1239fdc078355d19d3a324b8c2ffd16cab84e2afedc"),
                   (451, "1ce18fedca7086f0dfa8a74b61c26018ffb8ba53d80f6f0a822bbda1cdfaf1a5")),
    "kael_orders": ((1821, "dcc692b56f6036eb9159681f4a2ce2972a904d4e0112cac6583aba27a47c6575"),
                    (1279, "d7347db1f3a1d2fba2b7f4159ee52c2465020b167b79dc36ee9954d2deb46f15")),
    "kael_bomb_fixed": ((876, "e050b36adf5437c967789d4d56316e584b9c2a73e1dc155093fda815ac05f515"),
                         (429, "de696112330bd4ad534de210e85706fd95466aafcadedb3c7b172a7d43f55725")),
    "kael_bomb_recorded": ((776, "70742f2984bad840d89c9b9f7257b4bc35a4847fac4ab51dfd9c6d06b6020c5f"),
                            (384, "f3a7d467f1ed5f6b0f7144671a0a57c9be1ef91778c52fadf4c8424cf15da53c")),
    "selections": ((141, "bcb02a3f6a1e34755104e973834b62ac205b3390cb438f3c42e28c0bf04c8891"),
                   (130, "e821c16111c55eb7fa33844600e0878ea5b24e33f3329d0898dfbc5c0398ec3b")),
    "anub_orders": ((2761, "5aac5e0eae7990ca1ffd406df64d5c265f1715347beb4858436da4ea43ee2983"),
                    (2383, "0146824e904d51103c9eda556c3480f7d6adb1263370de202c4743c51254598e")),
    "manager_closes": ((675, "1203338de45c6de5c4a3b7131a8808ad17fe3cc98bea11a1bf0f4f1fbe269026"),
                       (1509, "4269180f419d365dfe1ec823d7bece2020b3048f62a13982d14b34acb94385a4")),
    "brightwing_support": ((1253, "525f3b4ac87ea0ec3518bccdd1e135c61d3c168c1eb50b72168fe8a9212e671a"),
                          (698, "c0353fffc27eea7eb826e9d1182ded6a80049e518c7915de5968a5389c170521")),
}


def fields(row):
    return {k:v for k,v in row.items() if not k.startswith("_")}


def field_delta(a, b, path=""):
    if isinstance(a, dict) and isinstance(b, dict):
        for key in sorted(a.keys() | b.keys()):
            where = path+"."+key if path else key
            if key not in a:
                yield [where, "added", b[key]]
            elif key not in b:
                yield [where, "removed", a[key]]
            else:
                yield from field_delta(a[key], b[key], where)
    elif isinstance(a, list) and isinstance(b, list) and len(a) == len(b):
        for index, (left,right) in enumerate(zip(a,b)):
            yield from field_delta(left,right,f"{path}[{index}]")
    elif a != b:
        yield [path, "changed", a, b]


def encode_bytes(value):
    if isinstance(value, bytes):
        return {"hex":value.hex()}
    raise TypeError(type(value).__name__)


def read_branch(name, directory, protocol):
    wire_pin, ledger_pin = BRANCHES[name]
    raw = pinned(directory/"game-inputs.private.bin", *wire_pin)
    ledger = json.loads(pinned(directory/"ordinals.private.json", *ledger_pin))
    rows = {}
    previous = 0
    for (ordinal, tick, kind), row, frame in zip(ledger, protocol.decode_replay_game_events(raw),
                                               iter_game_events(raw), strict=True):
        check(ordinal not in rows and (tick,kind) == (row["_gameloop"],row["_eventid"]) and
              frame.event == native_row(row, previous, protocol), "Branch data and ledger differ")
        previous = tick
        rows[ordinal] = {k:v for k,v in row.items() if k != "_bits"}
    check(list(rows) == sorted(rows), "Disordered branch")
    return rows


def generate(source, branches, output):
    check(not output.exists() and {"point","phoenix"} <= branches.keys() <= BRANCHES.keys(),
          "Fresh output and recognized branches required")
    check("more_points" not in branches or {"intervals", "pending_point"} <= branches.keys(),
          "The additional point updates require their interval and pending-point anchors")
    check("point_runs" not in branches or "more_points" in branches,
          "The point runs require their initial additional point updates")
    check("manager_closes" not in branches or "more_points" in branches,
          "The manager closes require the verified point updates and their interval anchors")
    check("symbiote_closes" not in branches or "abathur" in branches,
          "Symbiote closures require the corresponding Cancel orders")
    check("closed_point_runs" not in branches or "point" in branches,
          "Missing ordinary point issues")
    if branches.keys() & {"isolated_orders", "corrected_manager_closes", "tyrande_orders", "fractional_slam"}:
        check("manager_closes" not in branches, "Superseded close predictions in new checkpoint")
    if branches.keys() & {"isolated_orders", "corrected_manager_closes"}:
        check({"corrected_manager_closes", "more_points", "closed_point_runs"} <= branches.keys(),
              "Missing requalified closes or supporting updates")
    if branches.keys() & {"single_prefix", "first_unit_switch"}:
        check({"corrected_manager_closes", "isolated_orders", "tyrande_orders", "fractional_slam"} <= branches.keys(),
              "New branches require the corrected 24,111-input baseline")
    if branches.keys() & {"gap_orders", "symbiote_boundary"}:
        check({"single_prefix", "first_unit_switch"} <= branches.keys(),
              "New branches require the corrected 24,278-input baseline")
    if "mount_issues" in branches:
        check({"gap_orders", "symbiote_boundary"} <= branches.keys(),
              "Mount and Hearthstone inputs require the 24,841-event baseline")
    if "fractional_unit_orders" in branches:
        check("mount_issues" in branches,
              "Implicit unit orders on sloped terrain require the 25,038-event baseline")
    if "fractional_spell_orders" in branches:
        check("fractional_unit_orders" in branches,
              "Explicit ability orders on sloped terrain require the 25,044-event baseline")
    if "isolated_recheck" in branches:
        check("fractional_spell_orders" in branches,
              "Rechecked manager closes require the 25,087-event baseline")
    if "common_attack_orders" in branches:
        check("isolated_recheck" in branches,
              "Greymane shared Attack orders require the 25,105-event baseline")
    if branches.keys() & {"dragon_orders", "bracket_orders"}:
        check("common_attack_orders" in branches,
              "Dragon Knight and bracketed orders require the 25,259-event baseline")
    if "ordinary_closures" in branches:
        check({"bracket_orders", "dragon_orders"} <= branches.keys(),
              "State-zero closes before fresh ordinary activations require the 25,293-event baseline")
    if "spaced_points" in branches:
        check("ordinary_closures" in branches,
              "Separated ordinary point updates and their closes require the 25,819-event baseline")
    if "interposed_closes" in branches:
        check("spaced_points" in branches,
              "Closes before a single projected ability order require the 25,901-event baseline")
    if "hero_snapshot_orders" in branches:
        check("interposed_closes" in branches,
              "Original orders targeting primary heroes require the 25,906-event baseline")
    if "brightwing_attack_orders" in branches:
        check("hero_snapshot_orders" in branches,
              "Attacks on Brightwing require the 26,057-event baseline")
    if "brightwing_altitude" in branches:
        check("hero_snapshot_orders" in branches,
              "Brightwing flight orders require the 26,057-event baseline")
    if {"darkflight_targets", "slam_altitude", "nova_selection", "hero_closures"} & branches.keys():
        check({"brightwing_attack_orders", "brightwing_altitude"} <= branches.keys(),
              "New hero orders and manager closures require the 26,099-event baseline")
    if {"nova_orders", "tyrande_mark", "bounded_aim", "unit_point_runs"} & branches.keys():
        check({"darkflight_targets", "slam_altitude", "nova_selection", "hero_closures"} <= branches.keys(),
              "Additional orders and point runs require the 26,125-event baseline")
    if {"two_loop_aim", "click_extension", "tower_dead_clicks", "abathur_attach"} & branches.keys():
        check({"nova_orders", "tyrande_mark", "bounded_aim", "unit_point_runs"} <= branches.keys(),
              "New click, attachment and aim branches require the 26,365-event baseline")
    if {"interrupted_aim", "fixed_attacks"} & branches.keys():
        check({"two_loop_aim", "click_extension", "tower_dead_clicks", "abathur_attach"} <= branches.keys(),
              "New structure attacks and aim branches require the 26,517-event baseline")
    if {"successive_aim", "dragon_attacks"} & branches.keys():
        check({"interrupted_aim", "fixed_attacks"} <= branches.keys(),
              "New Dragon Knight attacks and aim branches require the 26,639-event baseline")
    if {"held_ability_closes", "stop_orders"} & branches.keys():
        check({"successive_aim", "dragon_attacks"} <= branches.keys(),
              "New stop orders and held ability closes require the 26,715-event baseline")
    if "moving_snapshot_orders" in branches:
        check({"held_ability_closes", "stop_orders"} <= branches.keys(),
              "Moving hero orders require the 26,763-event baseline")
    if "unit_closures" in branches:
        check("moving_snapshot_orders" in branches,
              "Ordinary unit closures require the 26,784-event baseline")
    if "activation_bounds" in branches:
        check("unit_closures" in branches,
              "Activation bounds require the 26,861-event baseline")
    if "mobile_clicks" in branches:
        check("floor_orders" in branches, "Mobile clicks require the verified 27,595-event parent")
    if "floor_orders" in branches:
        check("lane_orders" in branches, "Terrain orders require the verified 27,470-event parent")
    if "lane_orders" in branches:
        check("defender_orders" in branches, "Lane orders require the verified 27,268-event parent")
    if "defender_orders" in branches:
        check({"tyrande_heal","talent_extension"} <= branches.keys(),
              "Defender orders require the verified 27,067-event parent")
    if "tyrande_heal" in branches:
        check("activation_bounds" in branches and "tyrande_mark" in branches,
              "Healing orders require the verified 27,034-event parent")
    if "talent_extension" in branches:
        check("talents" in branches, "Extended selectors require their earlier 28 purchases")
    source_codec, raw = game(source, SOURCE, 41810)
    check(digest(raw) == SOURCE_GAME_SHA256, "Different TEN game member")
    target = target_protocol()
    rows, proven = {}, {}
    for name, directory in branches.items():
        for ordinal, row in read_branch(name, directory, target).items():
            check(rows.setdefault(ordinal, row) == row, "Sources disagree on an overlapping input")
            proven.setdefault(ordinal, []).append(name)
    order = sorted(rows)
    wire = named_encode([rows[i] for i in order], target)
    target_rows = target.decode_replay_game_events(wire)
    target_frames = iter_game_events(wire)
    native_rows = []
    ledger = []
    emitted, missing, changes = Counter(), Counter(), Counter()
    first_gap = None
    source_count = previous = offset = original_end = 0
    with TemporaryDirectory(dir=output.parent) as tmp:
        stage = Path(tmp)/"checkpoint"
        stage.mkdir()
        with (stage/"source-accounting.private.jsonl").open("wb") as stream:
            for ordinal, old in enumerate(source_codec.decode_replay_game_events(raw)):
                source_count += 1
                size, tail = divmod(old["_bits"], 8)
                check(size and not tail, "Invalid source frame")
                original_end += size
                tick, uid, kind = old["_gameloop"], old["_userid"]["m_userId"], old["_eventid"]
                entry = [ordinal, tick, uid, kind]
                if ordinal in rows:
                    row, frame = next(target_rows), next(target_frames)
                    check(rows[ordinal] == {k:v for k,v in row.items() if k != "_bits"} and
                          (row["_gameloop"],row["_userid"]["m_userId"],row["_eventid"],row["_event"]) ==
                          (tick,uid,kind,old["_event"]), "Source or target identity differs")
                    native = native_row(row, previous, target)
                    size, tail = divmod(row["_bits"], 8)
                    check(not tail and native == frame.event and frame.start_bit == offset*8 and
                          frame.aligned_end_bit == (offset+size)*8, "Different physical target frame")
                    native_rows.append(native)
                    delta = list(field_delta(fields(old), fields(row)))
                    for diff in delta:
                        changes[f"{kind} {diff[0]} {diff[1]}"] += 1
                    entry.extend([proven[ordinal], delta])
                    emitted[kind] += 1
                    previous, offset = tick, offset+size
                    ledger.append([ordinal,tick,kind])
                else:
                    if first_gap is None:
                        first_gap = dict(ordinal=ordinal, loop=tick, kind=kind, prefix_bytes=offset)
                    missing[kind] += 1
                    entry.append(None)
                stream.write((json.dumps(entry, separators=(",", ":"), default=encode_bytes)+"\n").encode())
        check(source_count == 104257 and original_end == len(raw) and len(ledger) == len(rows) and
              offset == len(wire) and next(target_rows,None) is None and next(target_frames,None) is None,
              "Incomplete accounting")
        # The native writer aligns each frame. Check the combined bytes after validating every boundary.
        check(native_encode(native_rows) == wire, "Different physical target encoding")
        ledger_raw = json.dumps(ledger, separators=(",", ":")).encode()
        (stage/"ordinals.private.json").write_bytes(ledger_raw)
        (stage/"game-inputs.private.bin").write_bytes(wire)
        audit = (stage/"source-accounting.private.jsonl").read_bytes()
        summary = dict(build=BUILD, root=ROOT, source_sha256=SOURCE, source_game_sha256=digest(raw),
                       map_sha256=WELLS, branches={k:BRANCHES[k] for k in sorted(branches)},
                       source_inputs=source_count, projected=len(ledger), missing=sum(missing.values()),
                       emitted_by_kind=dict(sorted(emitted.items())), missing_by_kind=dict(sorted(missing.items())),
                       field_changes=dict(sorted(changes.items())), first_gap=first_gap,
                       wire_bytes=len(wire), wire_sha256=digest(wire), ledger_sha256=digest(ledger_raw),
                       accounting_bytes=len(audit), accounting_sha256=digest(audit),
                       native_playback_verified=False, target_sync_records_verified=0)
        (stage/"receipt.json").write_text(json.dumps(summary, indent=2)+"\n", encoding="utf-8")
        stage.rename(output)
    return summary


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("source", type=Path)
    for name in ("point", "phoenix"):
        cli.add_argument(name, type=Path)
    cli.add_argument("output", type=Path)
    cli.add_argument("--talents", type=Path)
    cli.add_argument("--clicks", type=Path)
    cli.add_argument("--attempt", type=Path, help="Ninth Phoenix command with no observed subsequent summon")
    cli.add_argument("--tyrande", type=Path, help="Additional clicks corroborated by the 98858 Tyrande control")
    cli.add_argument("--pending-point", type=Path, help="Point updates and closes validated on independent recordings")
    cli.add_argument("--pings", type=Path, help="Complete game-event pings with resolved unit references")
    cli.add_argument("--sonya", type=Path, help="Ancient Spear, Whirlwind and Whirlwind cancellation")
    cli.add_argument("--flare", type=Path, help="Brightwing Arcane Flare point orders")
    cli.add_argument("--intervals", type=Path, help="Additional point updates from tested command intervals")
    cli.add_argument("--unit-issues", type=Path, help="Implicit commands targeting map objects and primary heroes")
    cli.add_argument("--slam-anchored", type=Path, help="Seismic Slam inputs with separately corroborated coordinates")
    cli.add_argument("--slam-recorded", type=Path, help="Seismic Slam inputs retaining recorded target coordinates")
    cli.add_argument("--forts", type=Path, help="Unit orders on the four identified level-two town halls")
    cli.add_argument("--greymane", type=Path, help="Recorded point and untargeted orders from both Greymanes")
    cli.add_argument("--unit-updates", type=Path, help="Unit-target changes with a corroborated issuing sequence")
    cli.add_argument("--soundtrack", type=Path, help="Dragon Shire intro completion reports at their source loops")
    cli.add_argument("--anchored-closes", type=Path, help="Command closures linked to recovered orders and target updates")
    cli.add_argument("--more-points", type=Path, help="Point updates linked to verified earlier target updates")
    cli.add_argument("--point-runs", type=Path, help="Three uninterrupted runs after those verified point updates")
    cli.add_argument("--kael-orders", type=Path, help="Kael'thas Flamestrike and Gravity Lapse point orders")
    cli.add_argument("--kael-bomb-fixed", type=Path, help="Living Bomb orders with independently matched fixed target positions")
    cli.add_argument("--kael-bomb-recorded", type=Path, help="Living Bomb orders retaining recorded hero target positions")
    cli.add_argument("--selections", type=Path, help="Primary-hero and first Dragon Knight selection deltas")
    cli.add_argument("--anub-orders", type=Path, help="Anub'arak Impale, Harden Carapace and Burrow Charge orders")
    cli.add_argument("--manager-closes", type=Path, help="Historical only: 72 of 88 unsupported after new controls")
    cli.add_argument("--brightwing-support", type=Path, help="Brightwing's recorded Pixie Dust, Polymorph and Phase Shift attempts")
    cli.add_argument("--gate-wall-clicks", type=Path, help="Recorded clicks on four Dragon Shire gate and wall types")
    cli.add_argument("--greymane-units", type=Path, help="Darkflight and Go for the Throat attempts with unit snapshots")
    cli.add_argument("--direct-manager-closes", type=Path, help="Direct state-zero closures of verified point orders")
    cli.add_argument("--delayed-points", type=Path, help="Delayed target-point updates between consecutive orders")
    cli.add_argument("--abathur", type=Path, help="Abathur selection, nests, attachments and Symbiote commands")
    cli.add_argument("--symbiote-closes", type=Path, help="Manager closures after selected Symbiote cancellations")
    cli.add_argument("--tower-attachments", type=Path, help="Abathur attachments to two opening level-three towers")
    cli.add_argument("--deep-tunnel", type=Path, help="Eleven Deep Tunnel attempts")
    cli.add_argument("--standalone-tower", type=Path, help="Orders on a free-standing level-three tower")
    cli.add_argument("--closed-point-runs", type=Path, help="Closed intervals after recorded point orders")
    cli.add_argument("--corrected-manager-closes", type=Path, help="Retained closes backed by isolated updates")
    cli.add_argument("--isolated-orders", type=Path, help="Isolated point updates and closes")
    cli.add_argument("--tyrande-orders", type=Path, help="Ordinary Tyrande point orders")
    cli.add_argument("--fractional-slam", type=Path, help="Seismic Slams with verified fractional heights")
    cli.add_argument("--single-prefix", type=Path, help="Point runs before any ambiguous command activity")
    cli.add_argument("--first-unit-switch", type=Path, help="First verified change of unit target")
    cli.add_argument("--gap-orders", type=Path, help="Point updates and closes after an observed gap")
    cli.add_argument("--symbiote-boundary", type=Path, help="One Spike Burst order on the last Symbiote loop")
    cli.add_argument("--mount-issues", type=Path, help="Mount, Dismount and Hearthstone attempts")
    cli.add_argument("--fractional-unit-orders", type=Path, help="Recorded implicit unit orders on sloped terrain")
    cli.add_argument("--fractional-spell-orders", type=Path, help="Recorded explicit ability orders on sloped terrain")
    cli.add_argument("--isolated-recheck", type=Path, help="Manager closes with complete reconstructed point updates")
    cli.add_argument("--common-attack-orders", type=Path, help="Greymane shared Attack orders")
    cli.add_argument("--dragon-orders", type=Path, help="Dragon Knight ability orders")
    cli.add_argument("--bracket-orders", type=Path, help="Implicit orders with matching earlier and later snapshots")
    cli.add_argument("--ordinary-closures", type=Path, help="State-zero closes before fresh ordinary activations")
    cli.add_argument("--spaced-points", type=Path, help="Separated ordinary point updates and their closes")
    cli.add_argument("--interposed-closes", type=Path, help="Closes before a single projected ability order")
    cli.add_argument("--hero-snapshot-orders", type=Path, help="Original orders targeting primary heroes")
    cli.add_argument("--brightwing-attack-orders", type=Path, help="Recorded attacks on Brightwing at flight height")
    cli.add_argument("--brightwing-altitude", type=Path, help="Implicit orders targeting Brightwing at flight height")
    cli.add_argument("--darkflight-targets", type=Path, help="Greymane Darkflight attempts targeting Brightwing")
    cli.add_argument("--slam-altitude", type=Path, help="Slam, Living Bomb and Dragon Knight attempts on Brightwing or Tyrande")
    cli.add_argument("--nova-selection", type=Path, help="Nova selection and a Darkflight attempt")
    cli.add_argument("--hero-closures", type=Path, help="Six state-zero manager records after ordinary unit orders")
    cli.add_argument("--nova-orders", type=Path, help="Ordinary and explicit orders on the original Nova")
    cli.add_argument("--tyrande-mark", type=Path, help="Hunter mark attempts by the selected Tyrande")
    cli.add_argument("--bounded-aim", type=Path, help="Point updates and a close after a separated point order")
    cli.add_argument("--unit-point-runs", type=Path, help="Point updates and a close after an ordinary unit order")
    cli.add_argument("--two-loop-aim", type=Path, help="Two-loop point runs after explicit orders")
    cli.add_argument("--click-extension", type=Path, help="Clicks on the tracked primary Nova")
    cli.add_argument("--tower-dead-clicks", type=Path, help="Clicks on transformed towers before retirement")
    cli.add_argument("--abathur-attach", type=Path, help="Attachments followed by owned Symbiote births")
    cli.add_argument("--interrupted-aim", type=Path, help="Point sequences after a non-hold prefix")
    cli.add_argument("--fixed-attacks", type=Path, help="Fixed gate, wall or tower attack attempts")
    cli.add_argument("--successive-aim", type=Path, help="Point updates and closes after an explicit ability")
    cli.add_argument("--dragon-attacks", type=Path, help="Physical Dragon Knight attack attempts")
    cli.add_argument("--held-ability-closes", type=Path, help="Isolated held ability closes with matching modes")
    cli.add_argument("--stop-orders", type=Path, help="Greymane primary stop orders")
    cli.add_argument("--moving-snapshot-orders", type=Path, help="Hero orders before a same-loop position change")
    cli.add_argument("--unit-closures", type=Path, help="Closures after recorded unit observations")
    cli.add_argument("--activation-bounds", type=Path, help="Keys before a higher command activation")
    cli.add_argument("--tyrande-heal", type=Path, help="Light of Elune hero orders in ordinary unit mode")
    cli.add_argument("--mobile-clicks", type=Path, help="Witnessed clicks on soldiers, captured mercenaries and camp defenders")
    cli.add_argument("--floor-orders", type=Path, help="Historical orders matching the bounded terrain grid")
    cli.add_argument("--lane-orders", type=Path, help="Recorded attempts targeting soldiers and captured mercenaries")
    cli.add_argument("--defender-orders", type=Path, help="Recorded attempts targeting neutral camp defenders")
    cli.add_argument("--talent-extension", type=Path, help="Tier two column four and subsequent purchases")
    args = cli.parse_args()
    report = generate(args.source, {k:getattr(args,k) for k in BRANCHES if getattr(args,k) is not None}, args.output)
    print(json.dumps({k:report[k] for k in ("projected","missing","first_gap","wire_sha256","accounting_sha256")}))
