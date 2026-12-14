# 水木之间 · 清华园之秋

本片是一部独立制作的清华园三维动画，按米制地理坐标重建。片头和片尾的 “GPT 6.3 astra” 是本片的艺术署名，涵盖建模、摄影、作曲和声音设计。1∶1 表示场景按真实米制尺度建模，建筑细节、陈设、校园人物与自然光照包含艺术推演。

[剪辑表](film/paperedit.csv)

机械工程馆一镜依据委托人提供的两张正门照片和校园地图重建。清华路的树种参照[清华大学介绍](https://www.tsinghua.edu.cn/info/1360/1400.htm)。镜头将模拟的 85 分钟秋日下午压缩到 3 秒，骑行和树叶动态按画面节奏编排。

## 摄影与后期

片头与片尾的《水木之间》、水木清华的竖题采用本机华文行楷字形，逐字设计运笔、飞白与渗墨动画，配朱色秋印。匾额保留模型中的原题字。

逐帧摄影与光追采用 Blender Cycles，画面由三维模型在移动摄影机下产生。1080p 版开篇四秒半由 3840 × 2160 缩制，余下镜头按 1920 × 1080 逐帧渲染。全片使用 [Visual Enhancer](https://github.com/Merserk/dlss5-visual-enhancer) 便携版离线进行等尺寸神经渲染，预设 B，强度 0.32。1080p 版未使用超分，字卡在调色之后加印。影片没有通过插帧延长镜头。

## 音乐

本版配乐根据 45 个镜头的节奏重新编排，独奏与合奏采用乐器采样。混音为立体声 48 kHz。


**建议署名**　《水木之间》原创室内乐配乐，按影片分镜编写与采样演奏。器乐采样来自 Versilian Studios 的 VCSL 和 VSCO 2 Community Edition。VSCO 录音由 Sam Gossner、Simon Dalzell 完成，采样剪辑由 Elan Hickler / Soundemote 完成。

两库单音和打击乐录音采用 [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/)。这项许可适用于录音原件，未对本片与新作乐谱另行指定授权。全曲未引用现成音乐、伴奏或节奏循环。

- [VCSL 固定版本](https://github.com/sgossner/VCSL/tree/c1ea7bcc3c7309650ab0da9d15c9cd1fbc4a4c7e) 提供 50 条 Kawai 三角钢琴、Knight 立式钢琴、琴键释放与玻璃杯泛音录音。[原许可](https://github.com/sgossner/VCSL/blob/c1ea7bcc3c7309650ab0da9d15c9cd1fbc4a4c7e/LICENSE)。
- [VSCO 2 CE 固定版本](https://github.com/sgossner/VSCO-2-CE/tree/440300901dfe9275fd84e0b7763af1f8443ae62e) 提供 180 条分部弦乐、低音提琴、长笛、单簧管、圆号、竖琴、钟琴及打击乐录音。[原许可](https://github.com/sgossner/VSCO-2-CE/blob/440300901dfe9275fd84e0b7763af1f8443ae62e/LICENSE)。
---

# 《水木之间》环境声与拟音

149 秒版使用 39 段来源录音，编排为 120 条声音事件。下表列出原始素材库及典型用途。[CC0 1.0 公共领域贡献声明](https://creativecommons.org/publicdomain/zero/1.0/deed.zh-hans)适用于这些原录音。下表逐项保留作者及原页链接，方便片尾或制作记录署名。

公园、广场、街巷、景山人群及道路等环境层选用北京现场录音。树叶、河岸、水禽、单车、踏步等由不同地点的实录按画面重新编排。全部音响均为后期声音设计，不代表清华园同期收音。声音未使用旁白、歌曲或鼓点。载入的是 Freesound 公开提供的 HQ Ogg Vorbis 试听文件，源文件名保留上传者标题，表内 48 kHz 等参数指本地使用的编码。所有交付分轨均为双声道 48 kHz 浮点 WAV。

建议注明实录贡献者 Ambientsoundapp、AngryAdam、bunting、cabled_mess、dawidwmika、fattirewhitey、Fedor_Ogon、felix.blume、Garuda1982、Joao_Janz、johanwestling、kalhan、kvgarlic、kyles、lakewoodsound、lastraindrop、Lenguaverde、longshot、OwlStorm、pillonoise、ReflektWave、Ryding、SamuelGremaud、simgo、SiriusParsec、submergent、TRP、unfa、xkeril、ZackSoundLab。素材来自 [Freesound](https://freesound.org/)，部分授权记录由 [Openverse](https://openverse.org/) 查得。

|录音与作者|用途|来源格式|
|---|---|---|
|[forest light wind through bare trees winter GREAT FOR FALLING SNOW.flac](https://freesound.org/people/kyles/sounds/637566/) · kyles|晨雾 · 远处风声、片尾 · 谷风|48000 Hz 双声道|
|[Ambient. Autumn forest. Park. Growing wind. Bird.](https://freesound.org/people/ReflektWave/sounds/843073/) · ReflektWave|西山 · 林冠底层、林间 · 风过树冠、堂前树荫 · 微风、田径场 · 风吹看台、工字厅 · 树荫摇动、余晖 · 远树叶响|44100 Hz 双声道|
|[street quiet square light nearby activity, birds and distant heavy traffic Beijing, China.flac](https://freesound.org/people/kyles/sounds/452411/) · kyles|远景 · 城市低频车流、清晨 · 广场树丛、二校门 · 广场空气、学堂 · 庭院风声、高窗 · 隔窗城市声、李文正馆 · 迎风的广场、六教 · 背阴廊道、紫荆公寓 · 屋顶的风、工字厅 · 院落深处、人文楼 · 廊外城市、百年广场 · 吹过石阶的风、主楼 · 城市回声|48000 Hz 双声道|
|[park city day wind trees nearby light traffic and children Beijing, China.flac](https://freesound.org/people/kyles/sounds/452407/) · kyles|第一声 · 北京公园树梢、匾额 · 近处树叶、科学馆 · 草地上的风、教学区 · 林梢小雀、艺博 · 金色挑檐下|48000 Hz 双声道|
|[leipzig city park autumn atmo with birds wind and cars](https://freesound.org/people/Garuda1982/sounds/608854/) · Garuda1982|校区 · 薄云下的风、教学区 · 林间的低风、西体育馆 · 熙春路|48000 Hz 双声道|
|[Beijing Highway.wav](https://freesound.org/people/longshot/sounds/104641/) · longshot|校区 · 城市地平线、老馆 · 远窗外的低频、科技园 · 车流的低鸣、片尾 · 低处车流|48000 Hz 双声道|
|[light crowd public space bank museum steps voices light walla and distant traffic outside Beijing, China.flac](https://freesound.org/people/kyles/sounds/452401/) · kyles|建筑外 · 北京人声远景、学堂 · 柱后轻语、图书馆 · 台阶外远语、三教 · 课间庭院、看台外 · 远语、紫荆园 · 门外同学、百年广场 · 台阶远语|48000 Hz 双声道|
|[forest_ambience_steady_breeze_summer_sweden_leaves_light_wind_distant_highway_loop_m10.wav](https://freesound.org/people/johanwestling/sounds/460178/) · johanwestling|二校门 · 梧桐树下、日晷 · 花境旁、老馆 · 近景黄叶、一教 · 掠过树梢、紫荆园 · 风从枝隙过、水木清华 · 白石台上、艺术博物馆 · 近处叶动|48000 Hz 双声道|
|[steps on the concrete road.wav](https://freesound.org/people/Fedor_Ogon/sounds/649267/) · Fedor_Ogon|二校门 · 青石步声、廊下 · 同行第1步、廊下 · 对面第1步、廊下 · 同行第2步、廊下 · 对面第2步、廊下 · 同行第3步、廊下 · 对面第3步、廊下 · 同行第4步、廊下 · 对面第4步、廊下 · 同行第5步、廊下 · 对面第5步、廊下 · 同行第6步、廊下 · 对面第6步、廊下 · 同行第7步、廊下 · 对面第7步、廊下 · 对面第8步、廊下 · 同行第8步、廊下 · 对面第9步、廊下 · 同行第9步|96000 Hz 双声道|
|[Bicycle1.wav](https://freesound.org/people/SiriusParsec/sounds/532082/) · SiriusParsec|树后 · 先行车尾、蓝车 · 轮胎渐近|44100 Hz 双声道|
|[Chinese speaking crowd](https://freesound.org/people/Lenguaverde/sounds/401906/) · Lenguaverde|二校门 · 景山人群远语、李文正馆 · 廊前人声、六教 · 走廊尽头|44100 Hz 双声道|
|[Bicycle ride and coast](https://freesound.org/people/AngryAdam/sounds/130367/) · AngryAdam|黄车 · 远处后毂|48000 Hz 双声道|
|[BIKE - 1](https://freesound.org/people/SamuelGremaud/sounds/458862/) · SamuelGremaud|黄车 · 轮胎过门|48000 Hz 双声道|
|[bicycle_rideby_stereo_02](https://freesound.org/people/submergent/sounds/826605/) · submergent|蓝车 · 飞轮掠过|48000 Hz 双声道|
|[Old school bicycle bell](https://freesound.org/people/cabled_mess/sounds/758067/) · cabled_mess|蓝车 · 铜铃轻拨|96000 Hz 双声道|
|[Fast bicycle ride 3](https://freesound.org/people/unfa/sounds/160158/) · unfa|跟拍 · 轮胎贴地、至善路 · 第二辆车的轮胎|96000 Hz 双声道|
|[bicycle forward movement](https://freesound.org/people/dawidwmika/sounds/380288/) · dawidwmika|跟拍 · 加力中的链条、清华路 · 右侧车队、至善路 · 后车链条|96000 Hz 双声道|
|[Rickety Fixie Bicycle Ride](https://freesound.org/people/kalhan/sounds/482723/) · kalhan|跟拍 · 前篮轻颤|48000 Hz 双声道|
|[LeavesSkitteringAsphaltOctober 17 2020.WAV](https://freesound.org/people/kvgarlic/sounds/540154/) · kvgarlic|林间 · 枯叶沿路掠过|96000 Hz 双声道|
|[side street alley drips wet after rain with birds, light nearby activity echo and distant boomy traffic +throaty motor middle Beijing, China.flac](https://freesound.org/people/kyles/sounds/452409/) · kyles|林间 · 远处一声、礼堂 · 晨鸟两三声、楼座 · 窗外鸟声的回音、科学馆 · 枝头清晨、工字厅 · 墙后枝头、罗姆馆 · 远处枝头|48000 Hz 双声道|
|[Soft City Park Ambience](https://freesound.org/people/simgo/sounds/380687/) · simgo|学堂 · 檐下树梢、礼堂 · 避风处、紫荆公寓 · 远树雀鸣、万泉河 · 起风、主楼 · 广场低风、片尾 · 枝头回应|48000 Hz 双声道|
|[Blanket Rustling Movement 2_1](https://freesound.org/people/Joao_Janz/sounds/493260/) · Joao_Janz|日晷 · 与大衣擦肩|48000 Hz 双声道|
|[Sparrows in shrubs around 10am in the morning.mp3](https://freesound.org/people/bunting/sounds/451301/) · bunting|草坪 · 树间雀群|44100 Hz 双声道|
|[Room Tone: McFarlin Auditorium](https://freesound.org/people/lakewoodsound/sounds/705421/) · lakewoodsound|大礼堂 · 空厅的长尾|88200 Hz 双声道|
|[Library ambience](https://freesound.org/people/xkeril/sounds/613781/) · xkeril|红绒 · 木作轻响、老馆 · 阅览室的椅子和脚步|48000 Hz 双声道|
|[Wind in the foliage of a tree, in California](https://freesound.org/people/felix.blume/sounds/187601/) · felix.blume|绒面窗影 · 林风透窗|48000 Hz 双声道|
|[Page Turn (2)](https://freesound.org/people/OwlStorm/sounds/151221/) · OwlStorm|绿灯 · 画外邻座翻页|44100 Hz 双声道|
|[Bicycles Passing.wav](https://freesound.org/people/Ambientsoundapp/sounds/536219/) · Ambientsoundapp|至善路 · 前车飞轮|44100 Hz 双声道|
|[Bus passing by.wav](https://freesound.org/people/Ryding/sounds/110130/) · Ryding|熙春路 · 紫色校巴|48000 Hz 双声道|
|[Outdoor Basketball Shot.wav](https://freesound.org/people/fattirewhitey/sounds/381410/) · fattirewhitey|操场 · 远处球场|44100 Hz 双声道|
|[Busy cafeteria environment in university - Ambient](https://freesound.org/people/lastraindrop/sounds/717748/) · lastraindrop|紫荆园 · 门内餐厅|48000 Hz 双声道|
|[air tone by lake gentle water laps and birds.flac](https://freesound.org/people/kyles/sounds/637146/) · kyles|临水 · 栏外池岸、岸边 · 河湾底声、镜池 · 浅波|48000 Hz 双声道|
|[Calm pond bright wind in reeds geese water TTP 190401.flac](https://freesound.org/people/TRP/sounds/573823/) · TRP|临漪榭 · 风过长廊、残荷 · 细苇水动、万泉河 · 岸柳轻拂|48000 Hz 双声道|
|[200906 Water waves lapping, lake, gentle, close, PEC 9am.flac](https://freesound.org/people/TRP/sounds/568819/) · TRP|临漪榭 · 水纹由远及近|48000 Hz 双声道|
|[Waves, gentle lapping, river, water, close, PEI, 2011.wav](https://freesound.org/people/TRP/sounds/577323/) · TRP|残荷 · 贴岸碎波|48000 Hz 双声道|
|[Gentle lapping lake water waves cottage 24 96 180721.wav](https://freesound.org/people/TRP/sounds/573163/) · TRP|鸳鸯 · 细小尾波、万泉河 · 桥下水回|96000 Hz 双声道|
|[mallard and mandarin ducks (with take off)](https://freesound.org/people/pillonoise/sounds/263104/) · pillonoise|鸳鸯 · 左后方水纹、鸳鸯 · 一声短哨|44100 Hz 双声道|
|[Nov neighborhood breezes 48HZ autumn Leaves NOVEMBER 6 2023](https://freesound.org/people/kvgarlic/sounds/709410/) · kvgarlic|人文楼 · 窗旁树叶|48000 Hz 双声道|
|[Three People Walking on Concrete – Group Footsteps](https://freesound.org/people/ZackSoundLab/sounds/789609/) · ZackSoundLab|百年广场 · 两三人走远|48000 Hz 双声道|

## 编辑方法

从每个立体声录音中截取独立时间段，保留动态和原有空间变化。背景声跨镜交叠。近景声按拍摄方位调整左右声像，按远近控制清晰度，并用短反射表现树丛、砖石及水面。单车铃保留金属余音，踏板加载基于曲柄相位和周期做微小增益变化。来源、片内时码与完整增益记录见同目录的技术表。

---

# 水木之间 · 字幕取材

| 画面 | 字幕依据 |
| --- | --- |
| 大礼堂 | 清华大学的[大礼堂介绍](https://www.tsinghua.edu.cn/info/1360/1406.htm)和[红色风物](https://www.redweb.tsinghua.edu.cn/hsfw1.htm?type=18)将其列为早期四大建筑之一，1921 年建成。 |
| 二校门 | 据清华大学校史馆[清华的第一个校门](https://xsg.tsinghua.edu.cn/info/1005/3984.htm)及[清华大学的主校门及题写的校名](https://xsg.tsinghua.edu.cn/info/1003/2288.htm)，建校之初这里是正门，后来改称二校门。今天的建筑于 1991 年重建落成。 |
| 万泉河 | 清华大学[校园水系介绍](https://www.tsinghua.edu.cn/info/1660/32718.htm)记载，万泉河由西门入园后分为两支。 |
| 主楼 | 清华大学[主楼](https://www.tsinghua.edu.cn/info/1360/1408.htm)和[《清华风物》之主楼](https://www.tsinghua.edu.cn/info/2060/61191.htm)记述，多专业师生共同设计了主楼群。中央主楼建成于 1966 年 5 月。 |
| 清华学堂 | 清华大学档案馆[《清华的第一个楼》](https://dag.tsinghua.edu.cn/info/1062/2582.htm)考证，门上校名由那桐于 1911 年题写。 |
| 老图书馆 | 清华大学图书馆[《百年书香，溢满清华》](https://lib.tsinghua.edu.cn/newstudents/aishangtushuguan185x260-dinggao-wangzhanyong.pdf#page=12)记载，一期建筑即今老馆东翼，1919 年竣工。 |
| 西体育馆 | 据学校[西体育馆简介](https://www.tsinghua.edu.cn/info/1360/1404.htm)，前馆于 1916 至 1919 年建造，后馆建成于 1932 年。 |
| 工字厅 | 档案馆[《清华第一个办公场所》](https://dag.tsinghua.edu.cn/info/1062/2580.htm)记载了工字厅在建校初期的用途。 |
| 艺术博物馆 | 见清华大学艺术博物馆[开馆记录](https://www.artmuseum.tsinghua.edu.cn/news/mtbd/201610/t20161031_1694.shtml)，2016 年 9 月 10 日举行开馆仪式。 |

---

# 清华园场景｜数据和素材署名

本工程是清华园的独立三维可视化。校园名称、建筑名称只用于标识建模对象。活动海报、课件、车辆号牌和人物情节为场景设计。建筑内部存在推定，请勿用作测绘、施工、实际通行或服务查询依据。

## 地理数据与衍生成果

- 地图底图、建筑平面、路网、水系、操场、地名等来自 [© OpenStreetMap contributors](https://www.openstreetmap.org/copyright)。使用 [Geofabrik 北京市摘录](https://download.geofabrik.de/asia/china/beijing.html)，快照为 2026-12-11。随工程提供的 OSM 派生数据库部分按 [Open Database License 1.0](https://opendatacommons.org/licenses/odbl/1-0/) 提供。处理包括范围裁剪、要素筛选、本地投影、分类、个别几何修整和道路缓冲。见 data/campus.geojson。分发地图成品时请保留地图署名及上述链接。
- 楼高参考来自 Yangzi Che, Xuecao Li, Xiaoping Liu, Yuhao Wang, Weilin Liao, Xianwei Zheng 等，*3D-GloBFP, 2020*。[总条目及 CC BY 4.0 说明](https://zenodo.org/records/15487006)，[分区 IX](https://doi.org/10.6084/m9.figshare.28904453.v4)、[分区 X](https://doi.org/10.6084/m9.figshare.28906499.v3)。本工程在校园采用分区 2292 和 2350 的局部高程估计，在城市轮廓层补入 2291 和 2349，经配准、空间相交和层高约束后参与部分体量生成。未将估算值当成实测标高。
- Version 2 High Resolution Canopy Height Maps by WRI and Meta was accessed on 12 December 2026 from https://registry.opendata.aws/dataforgood-fb-forestsv2. Meta and World Resources Institute (WRI) - 2026. Version 2 High Resolution Canopy Height Maps (CHMv2). Source imagery for CHM © 2016 Vantor. Accessed 12 December 2026. [数据目录](https://registry.opendata.aws/dataforgood-fb-forestsv2/) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)。截取、重投影并估计树冠中心与高度，在校园道路、建筑与景观范围调整种植和品种。树木、草花为程序化几何。
- 冠层测高的 1321001032 瓦片还用于西山景观。CHM v2 与 30 米高程模型共同控制山脊线的估算起伏和树群。业已建模的树群经过视觉调整，不能据此定位单株树木。
- Contains modified Copernicus Sentinel data (2025). 使用 [Sentinel-2 Level 2A COG](https://registry.opendata.aws/sentinel-2-l2a-cogs/)，通过 [Earth Search](https://earth-search.aws.element84.com/v1/) 取得 S2C_50TMK_20251013_0_L2A，采用 B02、B03、B04、B08 计算归一化植被、相对反射率与水体指标。分辨率和各通道的校准见 data/district/index.json、src/reflectance.py、src/ridgefield.py 和 src/montane.py。
- 当前山体使用 [Copernicus DEM GLO-30](https://registry.opendata.aws/copernicus-dem/)，修正基准面和地球曲率，按视角选点并用树冠及局部坡度推算亚格网细节。[数据说明与署名](https://dataspace.copernicus.eu/explore-data/data-collections/copernicus-contributing-missions/collections-description/COP-DEM)  
  produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA; all rights reserved.
- 较早版本远山使用 [Copernicus DEM GLO-90](https://registry.opendata.aws/copernicus-dem/) 的北京周边数据，经过抽样、相对高度处理和三角化。[数据说明](https://dataspace.copernicus.eu/explore-data/data-collections/copernicus-contributing-missions/collections-description/COP-DEM)  
  produced using Copernicus WorldDEM-90 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA; all rights reserved

## 美术素材和动作数据

- 树皮采用 [Poly Haven 的 CC0 素材](https://polyhaven.com/license)。Charlotte Baglioni 制作 [Bark Willow 02](https://polyhaven.com/a/bark_willow_02)，Rob Tuytel 制作 [Bark Brown 01](https://polyhaven.com/a/bark_brown_01) 和 [Bark Brown 02](https://polyhaven.com/a/bark_brown_02)，Dimitrios Savva 拍摄、Dario Barresi 处理 [Bark Willow](https://polyhaven.com/a/bark_willow)。四套各含四个通道，下载地址、作者、尺寸和 MD5 见[树皮登记表](assets/silva/sources.json)。叶片图集、树木、灌木和花钵的几何由项目生成，参考照片仅作观察。
- 扫描材质和环境光素材来自 [Poly Haven](https://polyhaven.com/license)，CC0。各材质作者、资源页面、文件校验值和物理尺寸见 assets/pbr/sources.json。天空混合使用 Greg Zaal 和 Jarod Guest 的 [Rustig Koppie Pure Sky](https://polyhaven.com/a/rustig_koppie_puresky) 与 [Kloofendal 38d Partly Cloudy Pure Sky](https://polyhaven.com/a/kloofendal_38d_partly_cloudy_puresky)。两者是布光素材。摄影机视野内的天空经旋转、亮度和色调匹配，不能代表北京某日实测天气。
- 部分行人源自 Digital Reality Lab 的 [HSRD-100: 100 High-Quality 3D Human Scans Dataset](https://huggingface.co/datasets/digitalrealitylab/HSRD-100)，2025，[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)。导入、补网、降低面数、重定位、材质调整和姿势改编详见 [资产清单](assets/figures/captures/credit.json)。这些人物均为场景安排。
- 另一批人物静态源模型来自 [Mint · Everyday People](https://mint.gg/free-3d-models/collection/everyday-people)，CC0 1.0。逐项资源页、许可和 SHA-256 见 assets/figures/sources.json。模型按米制调整，部分经拓扑分离、接缝补面、蒙皮、逆运动学和衣色变化处理。人物为虚构场景演员。背包、头盔、手机、书籍、教学器材、交通工具均在项目中以几何方式生成。
- The data used in this project was obtained from mocap.cs.cmu.edu. The database was created with funding from NSF EIA-0196217. [Carnegie Mellon University Motion Capture Database](https://mocap.cs.cmu.edu/) · [使用说明](https://mocap.cs.cmu.edu/faqs.php) · [Subject 07](https://mocap.cs.cmu.edu/search.php?subjectnumber=7)。使用 07_01、07_05 步行采样提取步态节奏和肢体角度，重定向并调整足底接触。骑行、静坐、举机和动物动作另由本项目建立。

## 参考资料

校方公开图文、图库、学术与设计资料用于尺度和造型核对，版权归原作者或机构。二校门匾额主字由校方风景照片轮廓提炼，题款另排。参考图缓存、公开图纸和原始资料没有在本说明中另行授予分发许可。
