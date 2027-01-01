# 浦东机场 · 从航站楼到客舱

**PVG Atlas · WalkBoard**　[完整发布页](https://github.com/tsny1xxee/PVG-Atlas/releases/tag/walkboard-1.0.0)　·　[操作说明](PVG_Real/使用说明.txt)　·　[核验记录](PVG_Real/核验记录.md)

[![玻璃廊桥连接登机口和客机](preview/jetway.png)](https://github.com/tsny1xxee/PVG-Atlas/releases/download/walkboard-1.0.0/PVG_WalkBoard_Boarding.mp4)

## 从浦东机场出发

在出发大厅按 **Ctrl + F4**，从 T1 三层 7 号门进来，下扶梯到 B1，乘西线捷运至 S1，再上楼到 H105。检票后穿过玻璃廊桥，进入 C919，坐到第 6 排靠窗的 6A。

只体验登机时，第一次按 **F10** 从 T1 的 10 号登机口进入 A350。想自己走，先按 **Shift + F10**，在闸机前按 **E**，然后用 **WASD** 前进。

| 文件 | 内容 | 大小 |
|---|---|---:|
| [Windows 运行包](https://github.com/tsny1xxee/PVG-Atlas/releases/download/walkboard-1.0.0/PVG_WalkBoard_Win64.zip) | 完整解压后打开 PVG_WalkBoard 内的 PVGAtlas.exe | 1.35 GB |
| [可编辑工程](https://github.com/tsny1xxee/PVG-Atlas/releases/download/walkboard-1.0.0/PVG_WalkBoard_Source.zip) | Unreal Engine 5.9、Blender 4.5 LTS、C++ 源码、几何和贴图 | 1.94 GB |
| [10 号口登机与选座](https://github.com/tsny1xxee/PVG-Atlas/releases/download/walkboard-1.0.0/PVG_WalkBoard_Boarding.mp4) | 00:52，迎宾、落座和从 6A 换到 6K | 64.8 MB |
| [从 T1 乘捷运到 S1 登机](https://github.com/tsny1xxee/PVG-Atlas/releases/download/walkboard-1.0.0/PVG_WalkBoard_Transfer.mp4) | 02:17，从出发大厅到 C919 的靠窗座位 | 265.3 MB |

两段录像均为 1080p 实机画面，部分行走及行车路段加快，无音轨。支持章节的播放器可以直接跳到乘车、迎宾和换座等片段。游戏保留原有的场景环境音与航站楼广播。乘务员在你靠近时转头、点头，问候通过字幕显示。原有 17 个声音文件与上一版一致。

**选择完整工程时请下载 PVG_WalkBoard_Source.zip。** GitHub 页面自动列出的 Source code 压缩包只包含仓库中的代码、清单和预览，完整的关卡和模型另收在上表的可编辑工程内。


## 在机场里走一趟

| 进入主楼 | 乘车 | 登机口 | 机型 | 快捷键 |
|---|---|---|---|---|
| T1 | 国内西线 · S1 | H105 | C919 | Ctrl + F4 |
| T2 | 国内东线 · S2 | H183 | A320neo | Ctrl + F5 |
| T1 | 国际及地区西线 · S1 | G119 | C919 | Ctrl + F6 |
| T2 | 国际及地区东线 · S2 | G171 | 737-800 | Ctrl + F7 |

| T1 国内捷运入口 | 西线车厢 |
|---|---|
| ![扶梯下行至 B1](preview/transfer.png) | ![乘坐旅客捷运](preview/train.png) |

**看录像找路线**　[完整行程](https://github.com/tsny1xxee/PVG-Atlas/releases/download/walkboard-1.0.0/PVG_WalkBoard_Transfer.mp4) 中，00:28 到达 T1 地下站厅，00:51 到达 S1 地下站，01:29 在 H105 开始登机，02:04 可看到舱门迎宾。

打开运行包里的 **漫游指南.html**，可以离线查看 1,261 个地点、18 组楼层图及 143 条登机路线。搜索 BOARD、MU1010 或 H105 试试。点地图上的座位图，可以在进游戏前比较两侧舷窗和过道。预览与游戏选座独立。

## 客舱与人物

候机区里有看手机、读书和戴耳机的旅客。近看能看到发际线、眼睑、手指和衣物的细节。登机时两位旅客会先过闸，沿廊桥走进机舱并各自落座。

| 舱门迎宾 | 候机旅客 |
|---|---|
| ![制服、发型和面部细节](preview/crew.png) | ![手机、眼镜和手部姿态](preview/lounge.png) |
| 机舱、行李架与排号 | 夜间舷窗 |
| ![沿机舱过道行走](preview/cabins.png) | ![机坪夜景](preview/apron.png) |

103 架停靠客机使用 7 种模拟客舱布局。部分登机口共用机位，每次启用当前航班的廊桥。在每架飞机上，同行的两位旅客使用 5D 和 8C。灰色叉号表示已有乘客或被其他座位挡住的空位。

![A350 的选座图](preview/chart.png)

| 操作 | 按键 |
|---|---|
| 找登机口、航班、机型或旅客设施 | F3 搜索，回车直达，空格开始引导 |
| 自动行走与手动接管 | T 切换，按住 Shift 加快，WASD 接管 |
| 检票、入座或起身 | E |
| 选择座位 | C 打开座位图，单击空位或用方向键和回车 |
| 沿廊桥返回候机区 | X |
| 查看地图和帮助 | M 和 H |
| 切换飞行与原地落地 | V。步行时用空格跳跃，飞行可穿墙 |

## 从跑道走到机坪

按 **Shift + B** 可依次站上五条跑道。沿道肩走到草地或滑行道，按空格跳跃。按 **V** 开启穿墙飞行，E 上升，Q 下降。在机坪、航站楼屋顶或高架上方松开方向键，再按一次 **V**，角色会在当前位置下落并恢复步行。

| 跑道视角 | 从 T1 屋顶看机坪 |
|---|---|
| ![跑道与道肩](preview/runway.png) | ![航站楼屋顶与廊桥](preview/roof.png) |

## 源码与验证

- [登机和捷运](PVG_Real/PVGAtlas/Source/PVGAtlas) 包含检票、廊桥行走、选座、旅客动画和场地碰撞。
- [建模脚本](PVG_Real/BuildTools) 及 [模型清单](PVG_Real/Model) 与交付工程中的版本一致。改造关卡和模型请参考 [工程说明](PVG_Real/工程说明.md)。
- [解压复测](checks/Verification.json) 和 [校验文件](checks/SHA256SUMS.txt) 记录交付版本。Windows 版通过 143 条登机路线、4 条全程接驳、8 趟捷运和 399,150 个室外采样点的检查。
- [空间依据](PVG_Real/空间依据.md) 和 [场地资料](PVG_Real/场地资料.md) 记录数据来源与建模取舍。场地含 © OpenStreetMap contributors 的 ODbL 1.0 数据及经修改的 Copernicus Sentinel 数据。

本项目是可漫游的机场模拟场景。航班、旅客、时刻及机舱布局用于演示。远机位供观察，接桥客机保持停靠。不可用于真实出行导航、机场运行或施工。
